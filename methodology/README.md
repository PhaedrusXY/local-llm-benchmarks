# Generation and grading

The experiment uses one fresh single-turn completion per task, in numeric task order, with the official EvalPlus chat format and final-answer sanitizer at revision 26d6d00bb1fd0fa37f39c99d5290da67891d1c5e. The models saw the released prompt, including any examples it contained. The grading harness, hidden test inputs, canonical answers and grade feedback were withheld. Only final output entered the sanitizer. All attempted IDs, including empty submissions, contribute to pass@1. The separately sampled 10-task IQ3 pilot scored 10/10 on expanded tests and is excluded from the full scores.

Both configurations use a 32,768-token context, high reasoning, a 16,384-token reasoning-plus-final budget, temperature 1.0, top-p 0.95, top-k 20, min-p 0, presence penalty 0, repetition penalty 1 and seed 424242. Both use DFlash2 BF16 with block size 8. Magnitude 0.3.25 applied its repetition-penalty default of 1.0. The local API did not echo every effective sampler value. The models warmed up separately. Timings sum serialized, nonstreaming request durations, excluding model loading and grading. The order was IQ3 then NVFP4. Exact task IDs and both compressed and uncompressed release hashes appear in [the frozen protocol](evalplus.json).

IQ3 used ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF at 97be0ad8caca2bdc547333da095d8551bc8019c2. The file is named IQ3_XXS and uses mixed tensor types under GSQ/RCO. Its GGUF reports the aggregate file type IQ3_S. NVFP4 uses magnitudedev/Qwen4-35B-A3B-GGUF at 6205f4e2717c518d64219e7e67013b1553b12290. Both reference the DFlash2 BF16 file in that revision. A common preconversion checkpoint was not verified. Local generation used a 12 GB RTX 4070, Core i7-13700F, 64 GB system RAM and Windows 11 build 26300. [Machine and IQ3 configuration](../configurations/qwen4-iq3-20261211.json)

## Reproduce the preliminary grading

In the Actions tab select **Grade frozen submissions** and **Run workflow**, enter the configuration directory name and choose all, humaneval or mbpp. Each invocation produces a distinct downloadable evidence artifact keyed by run ID and attempt. Linux with Docker and Python 3 can also run the following from a fresh checkout.

```bash
git clone https://github.com/evalplus/evalplus.git .grader/evalplus
git -C .grader/evalplus checkout --detach 26d6d00bb1fd0fa37f39c99d5290da67891d1c5e
python3 scripts/grade.py qwen4-iq3-20261211 all
```

The driver verifies data and submission hashes, pulls the pinned linux/amd64 image, and runs correct and incorrect controls for each selected suite before scoring. Scored subprocesses run under UID 65534 with dropped capabilities, no privilege escalation, a read-only root, offline networking and one writable results directory. CPU quota is 2, physical memory and memory-plus-swap limits are both 6 GiB, PID limit is 192 and the EvalPlus per-process ceiling is 4 GiB. One worker uses a four-second minimum and four times measured reference runtime. The job requests read-only repository access. The job token, checkout credentials, full repository and Docker socket are outside the candidate containers.

The GitHub-hosted Ubuntu 24.04 VM differs from the local Windows/WSL 2 Docker runner in processor, kernel, reference timing and competing workloads. Timeouts can differ. Each artifact records the runner image, CPU and kernel. The local paired run can independently score the same submissions after NVFP4 generation. [GitHub runner specifications](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)

## Add another local configuration

Run `python scripts/freeze_local.py /path/to/benchmark B qwen4-nvfp4-20261211` for the matching NVFP4 run. The exporter checks the saved hash of every candidate and emits solution JSONL, selected timing fields and provenance. It refuses to overwrite a different submission. Other harnesses can export the same schema. Use a new submission ID for each experiment. Results are stored by configuration, Actions run ID and attempt. The datasets and Docker images are fetched from their upstream sources.

## Upstream materials

EvalPlus code is licensed under Apache-2.0. Its package and official test datasets are fetched at grading time. HumanEval is from OpenAI (MIT). MBPP is from Google Research and distributed under CC BY 4.0. Review upstream terms for each component. Frozen solution files contain model-generated answers. The public export omits raw prompts, private machine paths and model reasoning text. [EvalPlus license](https://github.com/evalplus/evalplus/blob/26d6d00bb1fd0fa37f39c99d5290da67891d1c5e/LICENSE) · [HumanEval license](https://github.com/openai/human-eval/blob/master/LICENSE) · [MBPP attribution](https://github.com/google-research/google-research/tree/master/mbpp) · [MBPP dataset license](https://huggingface.co/datasets/google-research-datasets/mbpp) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [HumanEval+ release](https://github.com/evalplus/humanevalplus_release) · [MBPP+ release](https://github.com/evalplus/mbppplus_release)
