"""Export reviewed benchmark fields from a completed Magnitude run. Never execute candidates."""
import argparse
import ast
import hashlib
import json
import re
from pathlib import Path

def load(path):
    return json.loads(path.read_bytes())

def sha(data):
    return hashlib.sha256(data).hexdigest()

def save(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists() and path.read_bytes() != data:
        raise ValueError(f"Refusing to overwrite a different freeze: {path}")
    path.write_bytes(data)

def encode(obj):
    return (json.dumps(obj,indent=2,ensure_ascii=False)+"\n").encode()

def export(run, key, name):
    if not re.fullmatch("[a-z0-9][a-z0-9_-]{0,90}",name):
        raise ValueError("Invalid configuration ID")
    repo=Path(__file__).resolve().parents[1]
    m=load(run/"manifest.json")
    cfg=m["candidates"][key]
    model=cfg["model"]
    selected={k:m[k] for k in ["evalplus_git","datasets","requested","context","request_timeout_seconds",
                               "magnitude_version","network_concurrency","automatic_retries","scored_order"]}
    selected["image"]=load(run/"provenance/image.json")["image"]
    save(repo/"methodology/evalplus.json",encode(selected))
    installed=load(run/"provenance/host.json")
    conf={"configuration":name,"model":model,"weights":cfg["origin"],"drafter":cfg["drafter"]["reference"],
          "drafter_method":"DFlash2 BF16","block_size":8,"magnitude_version":m["magnitude_version"],
          "context":m["context"],"request":m["requested"],"cpu":installed["cpu"],"gpu":installed["gpu"],
          "os":installed["os"],"host_python":m["operator_python"],"source_manifest_sha256":sha((run/"manifest.json").read_bytes())}
    save(repo/"configurations"/(name+".json"),encode(conf))
    base=repo/"submissions"/name
    suites={}
    metrics=[]
    for suite,ds in m["datasets"].items():
        entries=[]
        for tid in ds["task_ids"]:
            task=run/"runs"/key/"scored"/tid.replace("/","_")
            r=load(task/"result.json")
            cand=(task/"candidate.py").read_bytes()
            if (r["model"]!=model or r["phase"]!="scored" or r["task_id"]!=tid or r["infra_error"] or
                    r["candidate_sha256"]!=sha(cand)):
                raise ValueError("Failed frozen candidate check: "+tid)
            solution=(task/"candidate.py").read_text(encoding="utf8")
            entries.append({"task_id":tid,"solution":solution})
            try:
                ast.parse(solution)
                syntax="ok" if solution.strip() else "empty"
            except SyntaxError:
                syntax="invalid"
            tm=r.get("server_timings") or {}
            metrics.append(dict(task_id=tid,suite=suite,elapsed_s=r["elapsed_s"],generated_tokens=r["usage"]["completion_tokens"],
                prompt_tokens=r["usage"]["prompt_tokens"],predicted_n=tm.get("predicted_n"),predicted_ms=tm.get("predicted_ms"),
                decode_tps=tm.get("predicted_per_second"),ttft_ms=tm.get("time_to_first_token_ms"),
                finish_reason=r["finish_reason"],parse_status=r["parse_status"],syntax=syntax,
                candidate_sha256=sha(cand),submission_text_sha256=sha(solution.encode())))
        payload="".join(json.dumps(e,ensure_ascii=False)+"\n" for e in entries).encode()
        suites[suite]={"count":len(entries),"sha256":sha(payload),"empty":sum(not e["solution"].strip() for e in entries)}
        save(base/(suite+".jsonl"),payload)
    data=encode(metrics)
    save(base/"generation-metrics.json",data)
    save(base/"freeze.json",encode({"configuration":name,"suites":suites,"generation_metrics_sha256":sha(data)}))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("run",type=Path)
    p.add_argument("key",choices=["A","B"])
    p.add_argument("name")
    args=p.parse_args()
    export(args.run,args.key,args.name)
