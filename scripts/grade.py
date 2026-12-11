"""Run official EvalPlus from a pinned checkout in a restricted, offline Linux container."""
import argparse
import gzip
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
PROTOCOL = json.loads(Path("methodology/evalplus.json").read_text())
IMAGE = PROTOCOL["image"]

def digest(data):
    return hashlib.sha256(data).hexdigest()

def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")

def read_rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf8").splitlines() if line]

def write_rows(path, rows):
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf8")

def mount(path, target, writable=False):
    return f"type=bind,source={path.resolve()},target={target}" + ("" if writable else ",readonly")

def verify_order(rows, ids):
    if [r["task_id"] for r in rows] != ids:
        raise ValueError("Missing, extra, reordered or repeated tasks")

def command(args):
    return subprocess.check_output(args, text=True).strip()

def stage_dataset(suite, ds, work):
    with urlopen(ds["url"], timeout=120) as response:
        compressed = response.read()
    if digest(compressed) != ds["gzip_sha256"]:
        raise ValueError(f"Compressed dataset hash mismatch for {suite}")
    data = gzip.decompress(compressed)
    if digest(data) != ds["jsonl_sha256"]:
        raise ValueError(f"Expanded dataset hash mismatch for {suite}")
    path = work / (suite + ".jsonl")
    path.write_bytes(data)
    tasks = {r["task_id"]:r for r in read_rows(path)}
    if len(tasks) != ds["count"] or set(tasks)!=set(ds["task_ids"]):
        raise ValueError("Official dataset task set differs")
    return path, tasks

def evaluate(suite, dataset, samples, work, artifacts, expected, controls):
    out = work / "output"
    out.mkdir()
    out.chmod(0o777)
    data_env = {"humaneval":"HUMANEVAL_OVERRIDE_PATH","mbpp":"MBPP_OVERRIDE_PATH"}[suite]
    args = ["docker","run","--rm","--pull=never","--platform=linux/amd64","--network=none","--read-only",
            "--user=65534:65534","--cap-drop=ALL","--security-opt=no-new-privileges","--pids-limit=192",
            "--cpus=2","--memory=6g","--memory-swap=6g","--tmpfs","/tmp:rw,nosuid,nodev,size=1g,mode=1777",
            "-e","HOME=/tmp","-e","XDG_CACHE_HOME=/tmp/cache","-e","PYTHONDONTWRITEBYTECODE=1",
            "-e","PYTHONPATH=/pinned","-e","HF_HUB_OFFLINE=1","-e","OPENBLAS_NUM_THREADS=1",
            "-e","OMP_NUM_THREADS=1","-e","EVALPLUS_MAX_MEMORY_BYTES=4294967296","-e",data_env+"=/dataset.jsonl",
            "--mount",mount(Path(".grader/evalplus/evalplus"),"/pinned/evalplus"),
            "--mount",mount(dataset,"/dataset.jsonl"),"--mount",mount(samples,"/samples.jsonl"),
            "--mount",mount(out,"/output",True),"--entrypoint","python",IMAGE,"-m","evalplus.evaluate",
            "--dataset",suite,"--samples","/samples.jsonl","--output-file","/output/results.json",
            "--parallel","1","--min-time-limit","4","--gt-time-limit-factor","4"]
    artifacts.mkdir(parents=True)
    write_json(artifacts/"invocation.json", {"argv":[v.replace(str(ROOT),"$CHECKOUT") for v in args],
        "dataset_sha256":digest(dataset.read_bytes()), "samples_sha256":digest(samples.read_bytes())})
    with (artifacts/"container.log").open("w") as log:
        subprocess.run(args,check=True,stdout=log,stderr=subprocess.STDOUT)
    path = out/"results.json"
    if path.is_symlink() or not path.is_file() or path.stat().st_size>128_000_000:
        raise ValueError("Missing or invalid evaluator output")
    result = json.loads(path.read_bytes())["eval"]
    if set(result)!=set(expected):
        raise ValueError("Unexpected official result task set")
    if controls:
        entries = result[expected[0]]
        if [(r["base_status"],r["plus_status"]) for r in entries] != [("pass","pass"),("fail","fail")]:
            raise ValueError("Official control outcome mismatch")
    else:
        for entry in read_rows(samples):
            group = result[entry["task_id"]]
            if len(group)!=1 or group[0]["solution"]!=entry["solution"]:
                raise ValueError("Official grader returned a different submission")
    shutil.copyfile(path, artifacts/"results.json")

def main(model, selection):
    if not re.fullmatch("[a-z0-9][a-z0-9_-]{0,90}", model):
        raise ValueError("Invalid submission ID")
    folder = Path("submissions")/model
    freeze = json.loads((folder/"freeze.json").read_text())
    if freeze["configuration"]!=model:
        raise ValueError("Bad freeze identity")
    rev = command(["git","-C",".grader/evalplus","rev-parse","HEAD"])
    if rev != PROTOCOL["evalplus_git"]:
        raise ValueError("Wrong EvalPlus revision")
    work = Path(".scratch")
    work.mkdir()
    artifacts = Path("artifacts")
    artifacts.mkdir()
    subprocess.run(["docker","pull","--platform=linux/amd64",IMAGE],check=True)
    image = json.loads(command(["docker","image","inspect",IMAGE]))[0]
    if IMAGE not in image["RepoDigests"] or (image["Os"],image["Architecture"])!=("linux","amd64"):
        raise ValueError("Wrong grader image")
    write_json(artifacts/"environment.json", {"configuration":model,"suite":selection,"image":IMAGE,
        "image_id":image["Id"],"evalplus_git":rev,"kernel":platform.release(),
        "cpu":next((x.split(":",1)[1].strip() for x in Path("/proc/cpuinfo").read_text().splitlines() if x.startswith("model name")),None),
        "memory":Path("/proc/meminfo").read_text().splitlines()[0],"docker":command(["docker","version","--format","{{.Server.Version}}"]),
        "runner":"ubuntu-24.04","runner_image_version":os.getenv("ImageVersion"),"run_id":os.getenv("GITHUB_RUN_ID"),
        "attempt":os.getenv("GITHUB_RUN_ATTEMPT"),"commit":os.getenv("GITHUB_SHA")})
    chosen = list(PROTOCOL["datasets"]) if selection=="all" else [selection]
    prepared = {}
    for suite in chosen:
        ds = PROTOCOL["datasets"][suite]
        dataset, tasks = stage_dataset(suite,ds,work)
        samples = folder/(suite+".jsonl")
        if digest(samples.read_bytes()) != freeze["suites"][suite]["sha256"]:
            raise ValueError("Submission hash mismatch")
        verify_order(read_rows(samples),ds["task_ids"])
        prepared[suite]=(dataset,samples)
        fixture = work/(suite+"-controls")
        fixture.mkdir()
        tid = ds["task_ids"][0]
        task = tasks[tid]
        data_path, sample_path = fixture/"dataset.jsonl", fixture/"samples.jsonl"
        write_rows(data_path,[task])
        write_rows(sample_path,[{"task_id":tid,"solution":task["prompt"]+task["canonical_solution"]},
                                {"task_id":tid,"solution":"def "+task["entry_point"]+"(*args, **kwargs):\n    raise AssertionError()\n"}])
        evaluate(suite,data_path,sample_path,fixture,artifacts/"controls"/suite,[tid],True)
        print(suite,"controls passed",flush=True)
    for suite in chosen:
        dataset,samples=prepared[suite]
        dest=work/(suite+"-scored")
        dest.mkdir()
        evaluate(suite,dataset,samples,dest,artifacts/"scored"/suite,PROTOCOL["datasets"][suite]["task_ids"],False)
        print(suite,"official grading complete",flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model")
    parser.add_argument("suite",choices=["all","humaneval","mbpp"])
    args=parser.parse_args()
    main(args.model,args.suite)
