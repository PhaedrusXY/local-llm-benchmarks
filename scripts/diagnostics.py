"""Run an optional diagnostic replay on official nonpasses, within the same offline sandbox."""
import json
import multiprocessing as mp
import os
import sys
from pathlib import Path

def inspect_case(record, channel):
    from evalplus.eval.utils import reliability_guard, swallow_io, time_limit
    from evalplus.data.mbpp import mbpp_deserialize_inputs
    import tempfile
    from contextlib import nullcontext
    os.chdir(tempfile.mkdtemp())
    with nullcontext():
        reliability_guard(maximum_memory_bytes=4*1024**3)
        stage="definition"
        try:
            with swallow_io(), time_limit(12):
                space={}
                exec(compile(record["solution"],"<candidate>","exec"),space)
                fn=space[record["entry_point"]]
                if not callable(fn):
                    raise TypeError()
                if not record["inputs"]:
                    channel.send("executable_no_failed_input")
                    return
                args=record["inputs"]
                if record["suite"]=="mbpp":
                    args=mbpp_deserialize_inputs(record["task_id"],args)
                stage="call"
                fn(*args[0])
            channel.send("returned_on_failed_input")
        except BaseException as exc:
            if type(exc).__name__ in ("TimeoutException","TimeoutError"):
                channel.send("diagnostic_timeout")
            else:
                channel.send(stage+"_error/"+type(exc).__name__)

def inside():
    observations={}
    for case in json.loads(Path("/cases.json").read_bytes()):
        parent,child=mp.Pipe(duplex=False)
        proc=mp.Process(target=inspect_case,args=(case,child))
        proc.start()
        child.close()
        proc.join(16)
        if proc.is_alive():
            proc.kill()
            proc.join()
            outcome="diagnostic_timeout"
        else:
            try:
                outcome=parent.recv() if parent.poll() else "diagnostic_child_error"
            except EOFError:
                outcome="diagnostic_child_error"
        parent.close()
        observations[case["task_id"]]=outcome
    Path("/output/details.json").write_text(json.dumps(observations,indent=2)+"\n")

def outside():
    from grade import IMAGE, PROTOCOL, mount
    import subprocess
    import shutil
    for suite,ds in PROTOCOL["datasets"].items():
        result=Path("artifacts/scored")/suite/"results.json"
        if not result.exists():
            continue
        entries=json.loads(result.read_bytes())["eval"]
        data={r["task_id"]:r for r in map(json.loads,(Path(".scratch")/(suite+".jsonl")).read_text().splitlines())}
        cases=[]
        for tid,group in entries.items():
            r=group[0]
            stage="base" if r["base_status"]!="pass" else "plus"
            if not r["solution"].strip() or r[stage+"_status"]!="fail":
                continue
            cases.append({"task_id":tid,"suite":suite,"entry_point":data[tid]["entry_point"],"solution":r["solution"],
                          "inputs":r[stage+"_fail_tests"][:1]})
        work=Path(".scratch")/(suite+"-diagnostic")
        work.mkdir()
        out=work/"output"
        out.mkdir()
        out.chmod(0o777)
        payload=work/"cases.json"
        payload.write_text(json.dumps(cases))
        args=["docker","run","--rm","--pull=never","--platform=linux/amd64","--network=none","--read-only",
              "--user=65534:65534","--cap-drop=ALL","--security-opt=no-new-privileges","--pids-limit=192",
              "--cpus=2","--memory=6g","--memory-swap=6g","--tmpfs","/tmp:rw,nosuid,nodev,size=1g,mode=1777",
              "-e","HOME=/tmp","-e","PYTHONDONTWRITEBYTECODE=1","-e","PYTHONPATH=/pinned",
              "-e","OPENBLAS_NUM_THREADS=1","-e","OMP_NUM_THREADS=1","-e","HF_HUB_OFFLINE=1",
              "--mount",mount(Path(".grader/evalplus/evalplus"),"/pinned/evalplus"),
              "--mount",mount(Path(__file__),"/diagnostics.py"),"--mount",mount(payload,"/cases.json"),
              "--mount",mount(out,"/output",True),"--entrypoint","python",IMAGE,"/diagnostics.py","inside"]
        with (work/"log.txt").open("w") as log:
            subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,check=True)
        dest=Path("artifacts/diagnostics")/suite
        dest.mkdir(parents=True)
        details=out/"details.json"
        if details.is_symlink() or details.stat().st_size>100000 or set(json.loads(details.read_bytes()))!={c["task_id"] for c in cases}:
            raise ValueError("Diagnostic output mismatch")
        shutil.copyfile(details,dest/"details.json")

if __name__=="__main__":
    if sys.argv[1:] == ["inside"]:
        inside()
    else:
        outside()
