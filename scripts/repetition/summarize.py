"""Rebuild public summary tables from the text-free, paired EvalPlus metrics."""
import argparse
from collections import defaultdict
from math import comb, sqrt
from pathlib import Path
import random

from analyze import CONDITIONS, CUT_FIELDS, FLAGS, STRATEGIES, partition, read_csv, write_csv
from detectors import CFG


def yes(x):
    return x is True or x in ("True","1")


def known(x):
    return x in ("True","False",True,False)


def value(row, key):
    raw=row.get(key)
    return float(raw) if raw not in (None,"") else None


def wilson(k,n):
    if not n:
        return None,None
    p=k/n
    z=1.95996398454
    mid=(p+z*z/(2*n))/(1+z*z/n)
    radius=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    return max(0.,mid-radius), min(1.,mid+radius)


def mcnemar(a,b):
    if not a+b:
        return 1.
    return min(1.,2*sum(comb(a+b,i) for i in range(min(a,b)+1))/2**(a+b))


def fisher(a,b,c,d):
    n=a+b+c+d
    den=comb(n,a+b)
    if not den:
        return None
    prob=lambda k: comb(a+c,k)*comb(b+d,a+b-k)
    obs=prob(a)
    return min(1.,sum(prob(k) for k in range(max(0,a-d),min(a+c,a+b)+1) if prob(k)<=obs)/den)


def bootstrap_cluster(groups,metric):
    keys=sorted(groups)
    if not keys:
        return None,None
    rng=random.Random(CFG["bootstrap_seed"])
    work=[groups[k] for k in keys]
    res=[]
    for _ in range(CFG["bootstrap_draws"]):
        sampled=rng.choices(work,k=len(work))
        m=metric(sampled)
        if m is not None:
            res.append(m)
    res.sort()
    if not res:
        return None,None
    return res[int(len(res)*.025)],res[min(len(res)-1,int(len(res)*.975))]


def paired(a,b,metric,scope):
    common=sorted(a.keys() & b.keys())
    others=lambda dic,k: yes(dic[k].get(metric))
    diff=[int(others(b,k))-int(others(a,k)) for k in common]
    n=len(diff)
    if not n:
        return None
    b_only=diff.count(1)
    a_only=diff.count(-1)
    # Sparse discordance is handled by projecting simultaneous Wilson score intervals.
    # Bonferroni 97.5% marginal intervals give an approximate >=95% joint interval.
    def bounds(k):
        p=k/n
        z=2.2414027276
        den=1+z*z/n
        mid=(p+z*z/(2*n))/den
        rad=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/den
        return max(0.,mid-rad),min(1.,mid+rad)
    blo,bhi=bounds(b_only)
    alo,ahi=bounds(a_only)
    return dict(scope=scope,n=n,metric=metric,a_positive=sum(others(a,k) for k in common),
                b_positive=sum(others(b,k) for k in common),a_only=a_only,b_only=b_only,
                paired_risk_difference=(b_only-a_only)/n,ci_lo=blo-ahi,ci_hi=bhi-alo,
                exact_p=mcnemar(a_only,b_only))


def adjust(rows):
    greatest=0
    ordered=sorted(rows,key=lambda r:r["exact_p"])
    for i,r in enumerate(ordered):
        greatest=max(greatest,min(1.,r["exact_p"]*(len(ordered)-i)))
        r["holm_p"]=greatest


def table_diff(sampled):
    a,b,c,d=(sum(row[i] for row in sampled) for i in range(4))
    return a/(a+b)-c/(c+d) if a+b and c+d else None


def outcome_groups(main):
    conditions=defaultdict(list)
    for r in main:
        conditions[r["condition"]].append(r)
    conditions["all eight (cluster by task)"]=main
    for name,rows in conditions.items():
        for metric in ("strong_raw","reason_p_rep","guarded_warning"):
            for outcome in ("base_pass","expanded_pass"):
                groups=defaultdict(lambda:[0,0,0,0])
                for r in rows:
                    if not known(r[outcome]):
                        continue
                    groups[r["task"]][2*int(not yes(r[metric]))+int(yes(r[outcome]))]+=1
                totals=[sum(g[i] for g in groups.values()) for i in range(4)]
                a,b,c,d=totals
                flagged_n,clean_n=a+b,c+d
                if flagged_n and clean_n:
                    if name=="all eight (cluster by task)":
                        lo,hi=bootstrap_cluster(groups,table_diff)
                    else:
                        numerator_low,numerator_high=wilson(a,flagged_n)
                        unflagged_low,unflagged_high=wilson(c,clean_n)
                        flagged_risk, unflagged_risk=a/flagged_n,c/clean_n
                        difference=flagged_risk-unflagged_risk
                        lo=difference-sqrt((flagged_risk-numerator_low)**2+(unflagged_high-unflagged_risk)**2)
                        hi=difference+sqrt((numerator_high-flagged_risk)**2+(unflagged_risk-unflagged_low)**2)
                else:
                    lo=hi=None
                yield dict(condition=name,metric=metric,outcome=outcome,flagged_n=flagged_n,flagged_fail=a,
                           unflagged_n=clean_n,unflagged_fail=c,risk_difference=table_diff([totals]),rd_lo=lo,rd_hi=hi,
                           descriptive_fisher_p=fisher(a,b,c,d) if flagged_n and clean_n and name!="all eight (cluster by task)" else None)



def read_metrics(path):
    converted = []
    for row in read_csv(path):
        result = {key: yes(row[key]) for key in FLAGS}
        for key in ("input_tokens", "generated_tokens", "decode_ms", *CUT_FIELDS[::2]):
            result[key] = value(row, key)
        result.update({key: yes(row[key]) for key in CUT_FIELDS[1::2]})
        result.update(task=row["task_id"], condition=row["condition"], partition=partition(row["task_id"]))
        result["strong_raw"] = result["v_ref"] or result["reason_p_rep"] or result["final_strong"]
        result["guarded_warning"] = result["E_at_token"] is not None
        result["persistent"] = result["F_at_token"] is not None
        converted.append(result)
    seen = {r["task"] for r in converted}
    if len(seen) != 542 or {(r["task"],r["condition"]) for r in converted} != {
            (t,c) for t in seen for c in CONDITIONS} or len(converted) != len(seen)*len(CONDITIONS):
        raise ValueError("Expected the 542 tasks with one row per condition in the eight-arm panel")
    return converted


def rates(groups):
    for cond, members in groups.items():
        n = len(members)
        caps = [r for r in members if r["cap"]]
        cap_hits = sum(r["strong_raw"] for r in caps)
        cap_lo, cap_hi = wilson(cap_hits, len(caps))
        counts = dict(condition=cond, n=n, caps=len(caps), caps_raw_flag=cap_hits,
                      caps_raw_lo=cap_lo, caps_raw_hi=cap_hi, caps_guarded=sum(r["guarded_warning"] for r in caps))
        for key in (*FLAGS, "strong_raw", "guarded_warning", "persistent"):
            count = sum(r[key] for r in members)
            lo, hi = wilson(count, n)
            counts.update({key: count, key + "_lo": lo, key + "_hi": hi})
        yield counts


def matched_comparisons(groups):
    c = {cond: {row["task"]: row for row in rows} for cond, rows in groups.items()}
    comparisons = []
    for metric in ("strong_raw", "reason_p_rep", "guarded_warning"):
        high_off = [
            paired(c[model + "-high"], c[model + "-off"], metric, f"{model} high to off")
            for model in ("nvfp4", "iq3-xxs", "iq3-s")
        ]
        quantizations = [
            paired(c["nvfp4-" + effort], c[quant + "-" + effort], metric, f"nvfp4 to {quant} at {effort}")
            for quant in ("iq3-xxs", "iq3-s") for effort in ("high", "off")
        ]
        adjust(high_off)
        adjust(quantizations)
        comparisons.extend([*high_off, *quantizations,
                            paired(c["mellum-off"], c["mellum-thinking"], metric, "mellum instruct to thinking")])
    return comparisons


def gain_accounting(groups):
    for model in ("nvfp4", "iq3-xxs", "iq3-s"):
        off = {r["task"]: r for r in groups[model + "-off"]}
        for outcome in ("base_pass", "expanded_pass"):
            for metric in ("strong_raw", "guarded_warning"):
                for flagged in (False, True):
                    high = [r for r in groups[model + "-high"] if r[metric] == flagged]
                    gains = sum(not a[outcome] and off[a["task"]][outcome] for a in high)
                    losses = sum(a[outcome] and not off[a["task"]][outcome] for a in high)
                    yield dict(model=model, outcome=outcome, high_signal=metric, high_hit=int(flagged), n=len(high),
                               off_only_pass=gains, high_only_pass=losses, net=gains-losses)


def simulation(rows, groups):
    for cond, members in {"all": rows, **groups}.items():
        partitions = {"all": members}
        if cond == "all":
            for name in ("development", "held-out"):
                partitions[name] = [r for r in members if r["partition"] == name]
        for part, items in partitions.items():
            produced = sum(r["generated_tokens"] for r in items)
            for strategy in STRATEGIES:
                key = strategy + "_at_token"
                alerts = [r for r in items if r.get(key) is not None]
                cuts = [r for r in alerts if r[key] < r["generated_tokens"]]
                savings = [r["generated_tokens"] - r[key] for r in cuts]
                seconds = sum(r["decode_ms"] * n / r["generated_tokens"] / 1000
                              for r, n in zip(cuts, savings) if r["decode_ms"] is not None)
                passes = sum(r["expanded_pass"] for r in cuts)
                yield dict(condition=cond, partition=part, strategy=strategy, n=len(items),
                           generated_tokens=int(produced), detected=len(alerts), interrupted=len(cuts),
                           tokens_avoided=int(sum(savings)), saved_fraction=sum(savings)/produced,
                           seconds_avoided_measured_cases=seconds, eventual_pass=passes,
                           eventual_fail=len(cuts)-passes,
                           prefix_candidate=sum(r[strategy+"_prefix_candidate"] for r in cuts))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("metrics",type=Path)
    p.add_argument("--out",type=Path,required=True)
    args = p.parse_args()
    rows = read_metrics(args.metrics)
    groups = {cond: [r for r in rows if r["condition"] == cond] for cond in CONDITIONS}
    tables = {
        "comparison": list(rates(groups)),
        "paired_comparisons": matched_comparisons(groups),
        "outcome_associations": list(outcome_groups(rows)),
        "off_gain_accounting": list(gain_accounting(groups)),
        "simulation_summary": list(simulation(rows, groups)),
    }
    for name, table in tables.items():
        write_csv(args.out/(name+".csv"), table)


if __name__ == "__main__":
    main()
