"""Combine official cloud output and frozen local metrics without executing any model code."""
import argparse
import collections
import csv
import hashlib
import io
import json
import re
import statistics as stat
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUDGETS = [256,512,1024,2048,4096,8192,16384]
EDGES = [0,512,1024,2048,4096,8192,16385]
LABELS = {"humaneval":"HumanEval","mbpp":"MBPP","all":"Combined"}

def read(path):
    return json.loads(path.read_bytes())

def digest(data):
    return hashlib.sha256(data).hexdigest()

def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists() and path.read_bytes()!=data:
        raise ValueError(f"Conflicting result at {path}")
    path.write_bytes(data)

def json_bytes(value):
    return (json.dumps(value,indent=2,ensure_ascii=False)+"\n").encode()

def table(header,body):
    return "\n".join("| "+" | ".join(map(str,line))+" |" for line in [header,["---"]*len(header),*body])

def dist(vals):
    ordered=sorted(vals)
    def at(p):
        pos=(len(vals)-1)*p
        lower=int(pos)
        return ordered[lower]+(pos-lower)*(ordered[min(lower+1,len(vals)-1)]-ordered[lower])
    return {"mean":stat.mean(vals),"median":stat.median(vals),"min":min(vals),"p10":at(.10),
            "p25":at(.25),"p75":at(.75),"p90":at(.90),"p95":at(.95),"p99":at(.99),"max":max(vals)}

def classify(r,base,plus,diagnostic):
    if base and plus:
        return "passed"
    if r["parse_status"]!="ok":
        return "output_budget" if r["finish_reason"]=="length" else "extraction_failure"
    if r["syntax"]=="invalid":
        return "invalid_syntax"
    if diagnostic.startswith("definition_error/"):
        return "non_executable_definition"
    if diagnostic.startswith("call_error/"):
        return "runtime_exception"
    if diagnostic=="returned_on_failed_input":
        return "incorrect_result"
    return "official_failure_unresolved"

def summarize(rows):
    n=len(rows)
    seconds=sum(r["elapsed_s"] for r in rows)
    tokens=sum(r["generated_tokens"] for r in rows)
    base=sum(r["base_pass"] for r in rows)
    expanded=sum(r["expanded_pass"] for r in rows)
    capped=[r for r in rows if r["finish_reason"]=="length"]
    bins=[]
    for lo,hi in zip(EDGES,EDGES[1:]):
        sub=[r for r in rows if lo<=r["generated_tokens"]<hi]
        k=sum(r["expanded_pass"] for r in sub)
        bins.append(dict(low=lo,high_exclusive=hi,count=len(sub),expanded_correct=k,accuracy=k/len(sub) if sub else None))
    budgets=[]
    for cap in BUDGETS:
        sub=[r for r in rows if r["generated_tokens"]<=cap]
        k=sum(r["expanded_pass"] for r in sub)
        budgets.append(dict(max_observed_tokens=cap,finished_at_or_below=len(sub),expanded_correct=k,full_denominator=n,rate=k/n))
    return dict(attempts=n,base_passes=base,base_failures=n-base,base_pass_at_1=base/n,expanded_passes=expanded,
                expanded_failures=n-expanded,expanded_pass_at_1=expanded/n,base_pass_expanded_fail=base-expanded,
                generation_seconds=seconds,generated_tokens=tokens,time_per_task_s=dist([r["elapsed_s"] for r in rows]),
                generated_tokens_per_task=dist([r["generated_tokens"] for r in rows]),end_to_end_tps=tokens/seconds,
                decode_tps_weighted=1000*sum(r["predicted_n"] for r in rows)/sum(r["predicted_ms"] for r in rows),
                median_server_decode_tps=stat.median(r["decode_tps"] for r in rows),
                base_correct_per_hour=3600*base/seconds,expanded_correct_per_hour=3600*expanded/seconds,
                tokens_per_base_correct=tokens/base if base else None,tokens_per_expanded_correct=tokens/expanded if expanded else None,
                failure_classes=dict(collections.Counter(r["category"] for r in rows)),
                official_timeout_tasks=sum("timeout" in (r["base_status"],r["plus_status"]) for r in rows),
                diagnostic_timeout_tasks=sum(r["diagnostic"]=="diagnostic_timeout" for r in rows),
                infra_failures=0,budget_exhaustions=len(capped),capped_tokens=sum(r["generated_tokens"] for r in capped),
                capped_seconds=sum(r["elapsed_s"] for r in capped),length_bins=bins,cumulative_budgets=budgets)

def analyze(artifact,expected_model):
    env=read(artifact/"environment.json")
    model=env["configuration"]
    if model!=expected_model or not re.fullmatch("[a-z0-9][a-z0-9_-]{0,90}",model):
        raise ValueError("Unexpected configuration")
    if not re.fullmatch("[0-9]+",str(env["run_id"])) or not re.fullmatch("[0-9]+",str(env["attempt"])):
        raise ValueError("Invalid run ID or attempt")
    run_url="https://github.com/PhaedrusXY/local-llm-benchmarks/actions/runs/"+str(env["run_id"])
    instance=f"{env['run_id']}-{env['attempt']}"
    out=ROOT/"results"/model/instance
    report=ROOT/"reports"/model/(instance+".md")
    figure=ROOT/"figures"/model/(instance+".vl.json")
    protocol=read(ROOT/"methodology/evalplus.json")
    if env["image"]!=protocol["image"] or env["evalplus_git"]!=protocol["evalplus_git"]:
        raise ValueError("Grader identity mismatch")
    configuration=read(ROOT/"configurations"/(model+".json"))
    folder=ROOT/"submissions"/model
    freeze=read(folder/"freeze.json")
    metrics_path=folder/"generation-metrics.json"
    if digest(metrics_path.read_bytes())!=freeze["generation_metrics_sha256"]:
        raise ValueError("Changed metrics")
    metrics={r["task_id"]:r for r in read(metrics_path)}
    suites=list(protocol["datasets"]) if env["suite"]=="all" else [env["suite"]]
    rows=[]
    summary={}
    for suite in suites:
        ds=protocol["datasets"][suite]
        scores_path=artifact/"scored"/suite/"results.json"
        scores=read(scores_path)["eval"]
        diagnostic=read(artifact/"diagnostics"/suite/"details.json")
        if set(scores)!=set(ds["task_ids"]):
            raise ValueError("Graded task set differs from freeze")
        original=folder/(suite+".jsonl")
        invocation=read(artifact/"scored"/suite/"invocation.json")
        if (digest(original.read_bytes())!=freeze["suites"][suite]["sha256"] or
                digest(original.read_bytes())!=invocation["samples_sha256"] or
                invocation["dataset_sha256"]!=ds["jsonl_sha256"]):
            raise ValueError("Grading inputs differ from freeze")
        controls=read(artifact/"controls"/suite/"results.json")["eval"]
        if len(controls)!=1 or [(x["base_status"],x["plus_status"]) for x in next(iter(controls.values()))]!=[("pass","pass"),("fail","fail")]:
            raise ValueError("Control outcome mismatch")
        samples={r["task_id"]:r["solution"] for r in map(json.loads,original.read_text(encoding="utf8").splitlines())}
        for tid in ds["task_ids"]:
            if len(scores[tid])!=1:raise ValueError("Not exactly one official grade")
            raw=scores[tid][0]
            if samples[tid]!=raw["solution"] or digest(samples[tid].encode())!=metrics[tid]["submission_text_sha256"]:
                raise ValueError("Scored text differs from generated submission")
            a,b=raw["base_status"],raw["plus_status"]
            if a not in ("pass","fail","timeout") or b not in ("pass","fail","timeout"):
                raise ValueError("Unknown official outcome")
            seen=diagnostic.get(tid,"")
            category=classify(metrics[tid],a=="pass",b=="pass",seen)
            if category=="official_failure_unresolved" and (a=="timeout" or (a=="pass" and b=="timeout")):
                category="execution_timeout"
            rows.append(dict(**metrics[tid],base_status=a,plus_status=b,base_pass=a=="pass",expanded_pass=a==b=="pass",
                             base_pass_expanded_fail=a=="pass" and b!="pass",category=category,diagnostic=seen))
        summary[suite]=summarize([r for r in rows if r["suite"]==suite])
        for section in ("controls","scored"):
            for name in ("results.json","invocation.json"):
                src=artifact/section/suite/name
                save(out/"raw"/section/suite/name,src.read_bytes())
        save(out/"raw"/"diagnostics"/suite/"details.json",(artifact/"diagnostics"/suite/"details.json").read_bytes())
    summary["all"]=summarize(rows)
    save(out/"environment.json",(artifact/"environment.json").read_bytes())
    save(out/"summary.json",json_bytes(summary))
    buf=io.StringIO(newline="")
    writer=csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    save(out/"task-results.csv",buf.getvalue().encode())
    records=[dict(suite=LABELS[s],**v) for s in suites for v in summary[s]["cumulative_budgets"]]
    plot={"$schema":"https://vega.github.io/schema/vega-lite/v5.json","title":"Expanded passes within the observed token budget",
          "description":"Retrospective fraction of all tasks solved at or below each generated length.","width":520,"height":265,
          "data":{"values":records},"mark":{"type":"line","point":True},"encoding":{
          "x":{"field":"max_observed_tokens","type":"quantitative","scale":{"type":"log","base":2},"title":"Observed maximum generated tokens"},
          "y":{"field":"rate","type":"quantitative","scale":{"domain":[0,1]},"axis":{"format":".0%"},"title":"Expanded passes / all tasks"},
          "color":{"field":"suite","type":"nominal","title":"Suite"}}}
    save(figure,json_bytes(plot))
    def percent(x):return f"{x:.1%}"
    def quality(s,d):
        return [LABELS[s],d["attempts"],d["base_passes"],d["base_failures"],percent(d["base_pass_at_1"]),
                d["expanded_passes"],d["expanded_failures"],percent(d["expanded_pass_at_1"]),d["base_pass_expanded_fail"]]
    def efficiency(s,d):
        return [LABELS[s],f"{d['generation_seconds']/60:.1f}",f"{d['generated_tokens']:,}",f"{d['end_to_end_tps']:.1f}",
                f"{d['decode_tps_weighted']:.1f}",f"{d['median_server_decode_tps']:.1f}",f"{d['base_correct_per_hour']:.1f}",
                f"{d['expanded_correct_per_hour']:.1f}",f"{d['tokens_per_expanded_correct']:,.0f}" if d["expanded_passes"] else "—"]
    lines=[f"# Preliminary cloud results for {model}",
           f"[GitHub Actions run {instance}]({run_url}/attempts/{env['attempt']}) · [Machine-readable summary](../../results/{model}/{instance}/summary.json) · [Task outcomes](../../results/{model}/{instance}/task-results.csv) · [Raw official results](../../results/{model}/{instance}/raw) · [Configuration](../../configurations/{model}.json)",
           "## Accuracy",table(["Suite","N","Base pass","Base fail","Base pass@1","Expanded pass","Expanded fail","Expanded pass@1","Base-only passes"],[quality(s,d) for s,d in summary.items()]),
           "## Efficiency",table(["Suite","Generation min","Generated tokens","End-to-end tok/s","Decode tok/s","Median decode tok/s","Base correct/h","Expanded correct/h","Tokens/expanded pass"],[efficiency(s,d) for s,d in summary.items()]),
           "Generation hours sum measured local request times. Decode tok/s divides all server-reported decoded tokens by all decode time. Tokens per correct solution charges the cost of every attempted task, including failures. Counts include reasoning and final text.",
           "### Generation distributions"]
    dd=[]
    for s,d in summary.items():
        for kind,field in [("tokens","generated_tokens_per_task"),("seconds","time_per_task_s")]:
            v=d[field]
            dd.append([LABELS[s],kind,*[f"{v[n]:,.1f}" for n in ("mean","min","p10","p25","median","p75","p90","p95","p99","max")]])
    lines.append(table(["Suite","Unit","Mean","Min","P10","P25","Median","P75","P90","P95","P99","Max"],dd))
    cats=["output_budget","invalid_syntax","non_executable_definition","runtime_exception","incorrect_result","execution_timeout",
          "extraction_failure","official_failure_unresolved"]
    lines.extend(["## Failures",table(["Category",*[LABELS[s] for s in summary]],[[c,*[d["failure_classes"].get(c,0) for d in summary.values()]] for c in cats]+
                 [["Any official timeout",*[d["official_timeout_tasks"] for d in summary.values()]],["Diagnostic replay timeout",*[d["diagnostic_timeout_tasks"] for d in summary.values()]],
                  ["Infrastructure/evaluator failures",*[d["infra_failures"] for d in summary.values()]]]),
                 "Each failed task has one primary category. The timeout rows count native evaluator labels and separate diagnostic timeouts. Official EvalPlus can represent individual test timeouts as a generic failure. The supplementary offline replay compiles and loads a failed candidate, then calls it on the first reported failing input, with a 12-second diagnostic limit. A return on that input supports a result mismatch. A replay exception records its type. A missing failing input or a replay timeout leaves some failure mechanisms unresolved. Diagnostic observations never change a grade."])
    a=summary["all"]
    lines.append(f"{a['budget_exhaustions']} capped responses used {a['capped_tokens']:,} tokens ({a['capped_tokens']/a['generated_tokens']:.1%}) and {a['capped_seconds']/60:.1f} generation minutes ({a['capped_seconds']/a['generation_seconds']:.1%}).")
    if model=="qwen4-iq3-20261211":
        lines.append("[Qualitative review of all seven capped tasks](../iq3-truncations.md)")
    lines.extend(["## Accuracy by observed output length",table(["Suite","Generated tokens","Expanded passes","Attempts","Conditional accuracy"],
        [[LABELS[s],f"{v['low']}–{v['high_exclusive']-1}",v["expanded_correct"],v["count"],percent(v["accuracy"]) if v["count"] else "—"] for s in suites for v in summary[s]["length_bins"]]),
        "## Retrospective budget coverage",table(["Observed cap",*[LABELS[s]+" expanded passes / all" for s in summary]],
        [[cap,*[f"{v['expanded_correct']}/{v['full_denominator']} ({v['rate']:.1%})" for d in summary.values() for v in d["cumulative_budgets"] if v["max_observed_tokens"]==cap]] for cap in BUDGETS]),
        "Each threshold counts answers that already finished within that many tokens and passed expanded tests. All tasks remain in the denominator. Smaller-cap trials could change model behavior and were not run. Harder tasks can also elicit longer answers.",
        f"[Portable Vega-Lite figure with its data](../../figures/{model}/{instance}.vl.json)",
        "## Scope and reproduction",
        f"Local generation used {configuration['gpu']['Name']} and {configuration['cpu']['Name']}. GitHub-hosted Ubuntu 24.04 used {env['cpu']} with kernel {env['kernel']} and Docker {env['docker']}. The reference control passed and the incorrect control failed both test sets on each selected suite. Both the cloud and local graders use the pinned linux/amd64 image, one evaluation worker and matching CPU, memory, PID, timeout and network limits. Host timing can still affect timeouts. The preliminary cloud grade can be compared to the subsequent local paired evaluation.",
        "Each task received one seeded sample. The datasets are public, so training exposure is possible. These Python function tests leave multi-file editing, Unreal builds, tool use and sustained agent performance unmeasured. See [methodology and reproduction](../../methodology/README.md)."])
    save(report,("\n\n".join(lines)+"\n").encode())
    print(report)
    return summary

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("artifact",type=Path)
    p.add_argument("configuration")
    args=p.parse_args()
    analyze(args.artifact.resolve(),args.configuration)
