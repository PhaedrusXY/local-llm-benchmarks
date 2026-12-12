"""Analyze same-host EvalPlus outcomes paired by frozen task ID; never import candidate code."""

import argparse
import collections
import csv
import io
import json
import math
import statistics
from pathlib import Path

from analyze import BUDGETS, ROOT, classify, digest, json_bytes, read, save, summarize
from retrospective_budget import estimate


MODELS = {"iq3": "qwen4-iq3-20261211", "nvfp4": "qwen4-nvfp4-20261211"}
TESTS = ("base", "expanded")
GROUPS = ("humaneval", "mbpp", "all")
STATUSES = {"pass", "fail", "timeout"}


def wilson(successes, n):
    z = statistics.NormalDist().inv_cdf(0.975)
    p = successes / n
    denom = 1 + z*z/n
    center = (p + z*z/(2*n))/denom
    radius = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n))/denom
    return [max(0, center - radius), min(1, center + radius)]


def cp_upper(k, n, coverage=0.975):
    """Equal-tailed Clopper–Pearson upper bound, binomial CDF inverted by bisection."""
    if k == n:
        return 1.0
    low, high = 0.0, 1.0
    log_combinations = [math.log(math.comb(n, i)) for i in range(k+1)]
    for _ in range(54):
        p = (low+high)/2
        if p == low or p == high:
            break
        log_p, log_q = math.log(p), math.log1p(-p)
        cdf = math.fsum(math.exp(lc + i*log_p + (n-i)*log_q)
                        for i, lc in enumerate(log_combinations))
        if cdf > (1-coverage)/2:
            low = p
        else:
            high = p
    return (low+high)/2


def paired_statistics(pairs, test):
    field = test + "_pass"
    cells = collections.Counter((a[field], b[field]) for a, b in pairs)
    n = len(pairs)
    both, a_only = cells[True, True], cells[True, False]
    b_only, neither = cells[False, True], cells[False, False]
    d = a_only + b_only
    tail = sum(math.comb(d, i) for i in range(min(a_only, b_only)+1))
    p = min(1, 2*tail / (2**d)) if d else 1.0
    # Bonferroni simultaneous 97.5% CP intervals on the discordant-cell probabilities.
    a_low, a_high = 1 - cp_upper(n-a_only, n), cp_upper(a_only, n)
    b_low, b_high = 1 - cp_upper(n-b_only, n), cp_upper(b_only, n)
    union = both + d
    return {"n": n, "both_pass": both, "iq3_only": a_only, "nvfp4_only": b_only,
            "neither_pass": neither, "discordant": d, "mcnemar_exact_two_sided_p": p,
            "nvfp4_minus_iq3": (b_only-a_only)/n,
            "paired_difference_conservative_ci95": [b_low-a_high, b_high-a_low],
            "either_pass": union, "either_pass_rate": union/n, "either_pass_wilson_ci95": wilson(union,n),
            "iq3_recovers_nvfp4_failures": a_only/(a_only+neither) if a_only+neither else None,
            "nvfp4_recovers_iq3_failures": b_only/(b_only+neither) if b_only+neither else None}


def read_configuration(model, protocol, grades, diagnostics, batch):
    directory = ROOT / "submissions" / MODELS[model]
    freeze = read(directory / "freeze.json")
    metric_path = directory / "generation-metrics.json"
    if freeze["configuration"] != MODELS[model] or digest(metric_path.read_bytes()) != freeze["generation_metrics_sha256"]:
        raise ValueError(f"{model}: generation metric freeze mismatch")
    metric_list = read(metric_path)
    metrics = {r["task_id"]: r for r in metric_list}
    all_ids = [tid for suite in protocol["datasets"].values() for tid in suite["task_ids"]]
    if len(metrics) != len(metric_list) or set(metrics) != set(all_ids):
        raise ValueError(f"{model}: missing, repeated or unexpected generation task")
    result, evidence = {}, {}
    for suite, ds in protocol["datasets"].items():
        ids = ds["task_ids"]
        submission = directory / (suite + ".jsonl")
        freeze_suite = freeze["suites"][suite]
        archived = batch["suites"][suite]
        submission_bytes = submission.read_bytes()
        if digest(submission_bytes) != freeze_suite["sha256"] or freeze_suite["count"] != len(ids):
            raise ValueError(f"{model}/{suite}: incorrect submission freeze")
        # The original Windows writer used CRLF JSONL separators; public exports use LF.
        original_encodings = {digest(submission_bytes), digest(submission_bytes.replace(b"\n", b"\r\n"))}
        if archived["original_samples_sha256"] not in original_encodings or archived["dataset_sha256"] != ds["jsonl_sha256"]:
            raise ValueError(f"{model}/{suite}: original grader inputs differ")
        samples = [json.loads(line) for line in submission.read_text(encoding="utf8").splitlines()]
        if [r["task_id"] for r in samples] != ids:
            raise ValueError("Frozen submission order differs from manifest")
        raw = grades / model / suite / "results.json"
        if digest(raw.read_bytes()) != archived["official_results_sha256"]:
            raise ValueError(f"{model}/{suite}: official grader output hash mismatch")
        judgments = read(raw)["eval"]
        if set(judgments) != set(ids):
            raise ValueError("Official graded task set differs from manifest")
        dfile = diagnostics / model / suite / "details.json" if diagnostics else None
        details = read(dfile) if dfile else {}
        if set(details) - set(ids):
            raise ValueError("Diagnostic replay contains unknown task")
        evidence[suite] = {"official_results_sha256":digest(raw.read_bytes()),
                           "diagnostic_sha256":digest(dfile.read_bytes()) if dfile else None,
                           "submissions_sha256":freeze_suite["sha256"]}
        for entry in samples:
            tid, solution = entry["task_id"], entry["solution"]
            r = metrics[tid]
            records = judgments[tid]
            if (len(records) != 1 or records[0]["solution"] != solution or r["suite"] != suite or
                    digest(solution.encode()) != r["submission_text_sha256"]):
                raise ValueError(f"{model}/{tid}: grade differs from frozen generation")
            a, b = records[0]["base_status"], records[0]["plus_status"]
            if a not in STATUSES or b not in STATUSES:
                raise ValueError(f"{model}/{tid}: unknown official grade")
            replay = details.get(tid, "")
            category = classify(r, a=="pass", b=="pass", replay)
            if category=="official_failure_unresolved" and (a=="timeout" or (a=="pass" and b=="timeout")):
                category = "execution_timeout"
            result[tid] = {**r, "base_status":a, "plus_status":b, "base_pass":a=="pass",
                           "expanded_pass":a==b=="pass", "category":category, "diagnostic":replay}
    return result, evidence


def select_backup(pairs, reject, cap=None):
    """Select backup only when the named primary gate fires; backup always gets its full trace."""
    calls = solved = rescued = lost = emitted = 0
    seconds = backup_seconds = 0.0
    for first, backup in pairs:
        primary_available = (cap is None or first["generated_tokens"] <= cap)
        use_backup = not primary_available or reject(first)
        chosen = backup if use_backup else first
        calls += use_backup
        solved += chosen["expanded_pass"]
        rescued += use_backup and chosen["expanded_pass"] and not (primary_available and first["expanded_pass"])
        lost += use_backup and primary_available and first["expanded_pass"] and not chosen["expanded_pass"]
        emitted += chosen["parse_status"] == "ok"
        seconds += first["elapsed_s"]
        if use_backup:
            backup_seconds += backup["elapsed_s"]
    # For capped experiments only the backup increment is a directly observed time; see budget_curve.
    return {"backup_calls":calls, "selected_final_code":emitted, "expanded_passes":solved,
            "expanded_pass_rate":solved/len(pairs), "rescued":rescued, "lost":lost,
            "additional_generation_seconds":backup_seconds,
            "total_recorded_generation_seconds":seconds+backup_seconds if cap is None else None}


def budget_curve(suite, first_name, pairs, cap):
    n = len(pairs)
    lengths = [(r["generated_tokens"],r["elapsed_s"],r["decode_tps"],r["expanded_pass"]) for r,_ in pairs]
    passed, est_seconds = estimate(lengths, cap)
    eligible = [r for r,_ in pairs if r["generated_tokens"] <= cap]
    full_passes = sum(r["expanded_pass"] for r,_ in pairs)
    either = sum(any(r["expanded_pass"] and r["generated_tokens"]<=cap for r in pair) for pair in pairs)
    first_only = sum((a["expanded_pass"] and a["generated_tokens"]<=cap) and not
                     (b["expanded_pass"] and b["generated_tokens"]<=cap) for a,b in pairs)
    cell = {"suite":suite, "primary":first_name, "cap_per_model":cap, "n":n,
            "traces_at_or_below_cap":len(eligible), "final_code_within_cap":sum(r["parse_status"]=="ok" for r in eligible),
            "base_correct_within_cap":sum(r["base_pass"] for r in eligible), "expanded_correct_within_cap":passed,
            "expanded_coverage_all_tasks":passed/n, "expanded_pass_retention":passed/full_passes if full_passes else None,
            "within_cap_primary_only_expanded":first_only, "either_model_within_cap_expanded":either,
            "either_model_within_cap_expanded_rate":either/n, "backup_only_within_cap_expanded":either-passed,
            "estimated_primary_seconds":est_seconds, "estimated_primary_correct_per_hour":3600*passed/est_seconds}
    for gate, reject in (("no_final", lambda r:r["parse_status"]!="ok"),("failed_base",lambda r:not r["base_pass"])):
        fallback = select_backup(pairs,reject,cap=cap)
        cell[gate+"_backup_calls"] = fallback["backup_calls"]
        cell[gate+"_backup_rescues"] = fallback["rescued"]
        cell[gate+"_backup_expanded_passes"] = fallback["expanded_passes"]
        cell[gate+"_backup_final_code"] = fallback["selected_final_code"]
        cell[gate+"_estimated_total_seconds"] = est_seconds + fallback["additional_generation_seconds"]
    return cell


def analyze(grades, diagnostics=None):
    protocol = read(ROOT/"methodology/evalplus.json")
    provenance = read(grades.parent/"provenance.json")
    if provenance["image"] != protocol["image"] or provenance["evalplus_git"] != protocol["evalplus_git"]:
        raise ValueError("Grader image or evaluator source differs from the frozen protocol")
    for suite in protocol["datasets"]:
        control = grades/"controls"/suite/"results.json"
        receipt = provenance["batches"]["controls"]["suites"][suite]
        if digest(control.read_bytes()) != receipt["official_results_sha256"]:
            raise ValueError("Changed official control output")
        samples = list(read(control)["eval"].values())
        if len(samples) != 1 or [(v["base_status"],v["plus_status"]) for v in samples[0]] != [("pass","pass"),("fail","fail")]:
            raise ValueError("Known-correct and deliberately incorrect controls did not satisfy expectations")
    model_rows, sources = {}, {}
    for name in MODELS:
        model_rows[name],sources[name] = read_configuration(name,protocol,grades,diagnostics,provenance["batches"][name])
    ids = [tid for s in protocol["datasets"].values() for tid in s["task_ids"]]
    paired_csv, curves, suites = [], [], {}
    for tid in ids:
        a,b = (model_rows[m][tid] for m in MODELS)
        row = {"suite":a["suite"], "task_id":tid}
        labels = {(True,True):"both_pass", (True,False):"iq3_only", (False,True):"nvfp4_only", (False,False):"neither_pass"}
        for test in TESTS:
            row[test+"_outcome"] = labels[a[test+"_pass"],b[test+"_pass"]]
        for name, r in (("iq3",a),("nvfp4",b)):
            row.update({name+"_"+k:v for k,v in r.items() if k not in ("suite","task_id")})
        paired_csv.append(row)
    for suite in GROUPS:
        selected = ids if suite=="all" else protocol["datasets"][suite]["task_ids"]
        pairs = [(model_rows["iq3"][t],model_rows["nvfp4"][t]) for t in selected]
        paired = {test:paired_statistics(pairs,test) for test in TESTS}
        models, fallback = {}, {}
        for name, orient in (("iq3",pairs),("nvfp4",[(b,a) for a,b in pairs])):
            rows = [r for r,_ in orient]
            model = summarize(rows)
            for test in TESTS:
                model[test+"_pass_wilson_ci95"] = wilson(model[test+"_passes"],len(rows))
            model["prompt_tokens"] = sum(r["prompt_tokens"] for r in rows)
            model["final_code_count"] = sum(r["parse_status"]=="ok" for r in rows)
            model["final_code_rate"] = model["final_code_count"]/len(rows)
            model["tasks_per_hour"] = 3600*len(rows)/model["generation_seconds"]
            model["median_ttft_ms"] = statistics.median(r["ttft_ms"] for r in rows)
            models[name] = model
            fallback[name] = {gate:select_backup(orient,reject) for gate,reject in
                              (("no_final",lambda r:r["parse_status"]!="ok"),("failed_base",lambda r:not r["base_pass"]),
                               ("failed_expanded_oracle",lambda r:not r["expanded_pass"]))}
            for cap in BUDGETS:
                curves.append(budget_curve(suite,name,orient,cap))
        suites[suite] = {"models":models, "paired":paired, "fallback":fallback}
    primary=sorted((suites[s]["paired"]["expanded"]["mcnemar_exact_two_sided_p"],s) for s in GROUPS if s!="all")
    previous=0
    for rank,(p,s) in enumerate(primary):
        previous=max(previous,min(1.0,p*(len(primary)-rank)))
        suites[s]["paired"]["expanded"]["holm_p_two_expanded_suites"] = previous
    return {"suites":suites,"sources":sources,"configuration_ids":MODELS,
            "methods":{"unit":"One fresh single-turn answer per task and model; pilots excluded; all attempted tasks retained.",
            "test":"Two-sided exact McNemar on discordants with null p=0.5. Holm on the two expanded suites. Pooled and original-test comparisons are exploratory.",
            "intervals":"Wilson marginal and either-model 95% CIs; conservative 95% paired difference from simultaneous 97.5% Clopper-Pearson bounds on the two discordant probabilities (Bonferroni). Treat tasks as a sample; one seed gives no within-task run variance.",
            "expanded":"Passes every original and additional test.",
            "oracle":"Either-model coverage assumes correct selection when answers disagree; it does not measure a selector.",
            "replay":"Supplementary isolated diagnostic classifications never change an official grade. Diagnostic timeouts differ from native evaluator timeout labels.",
            "budget_curves":"Retrospective completed-answer coverage; lower caps were not run. Estimated capped seconds remove excess tokens at each task's observed decode rate. Backup curves assume a full-budget independent second response on the same prompt, no switching, queueing, user or test overhead.",
            "fallback":"no_final triggers on missing/unextractable output; failed_base uses the original-test outcome, and failed_expanded_oracle uses the hidden expanded outcome. Calls are hypothetical automated fallback calls, not measured human interventions."}}, paired_csv, curves


def csv_bytes(rows):
    out = io.StringIO(newline="")
    w = csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return out.getvalue().encode()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--grades",type=Path,required=True,help="MODEL/SUITE/results.json official output")
    p.add_argument("--diagnostics",type=Path,help="MODEL/SUITE/details.json supplementary diagnostic records")
    p.add_argument("--output",type=Path,required=True,help="Archive directory; different existing results are preserved")
    args = p.parse_args()
    summary,pairs,curves = analyze(args.grades,args.diagnostics)
    for name,data in (("summary.json",json_bytes(summary)),("paired-tasks.csv",csv_bytes(pairs)),("budget-curves.csv",csv_bytes(curves))):
        save(args.output/name,data)
    print(f"Verified and summarized {len(pairs)} paired tasks in {args.output}")


if __name__ == "__main__":
    main()
