# Reproduce the Basalt-Ada and Freefall pilot analysis

From the repository root, Python 3.10+ can regenerate the summary and the exact rational-probability solution without network access, model weights or inference.

```sh
python scripts/basalt-freefall/analyze.py --output reproduced-summary.json
python scripts/basalt-freefall/factory_oracle.py > reproduced-oracle.json
```

The expected outputs are `results/basalt-freefall-20261219/summary.json` and `factory-oracle.json`. The analysis uses the 52 numerical request receipts, 10 coding outcomes, 25 desktop receipts (including supplemental attempts and guards), and relative-index hardware samples in that directory. `export_measurements.py` recreates those allowlisted tables from a compatible private experiment archive, supplied as an argument. It excludes model text, prompts, recorded application state, absolute timing stamps and error messages. Raw source receipts are held privately. No external service is needed to analyze the public tables.

## Repeat experiments

Use the [pinned Basalt-Ada release](https://github.com/KurrynDev13/Basalt-Ada/releases/tag/v0.9.0-ada.1) and the [pinned official pack](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt/tree/e986e975935d96b01f491dd9f9bf4ca9dce112d5). Verify the release and pack checksums in the [report](../../reports/basalt-freefall-20261219.md). On a comparable RTX 4070, with the matching CUDA runtime available, check the GPU plan and start the server on loopback. The model file below is an example relative path on the operator's machine.

```powershell
basalt --model Qwen4-35B-A3B-NVFP4.basalt --serve --gpu 0 --max-context 32768 --kv int8 --spec 8 --drafter dflash2 --ple-io ram --vram-reserve-mib 768 --gpu-plan
basalt serve Qwen4-35B-A3B-NVFP4.basalt --alias qwen4 --host 127.0.0.1 --port 18082 --gpu 0 --max-context 32768 --kv int8 --spec 8 --drafter dflash2 --ple-io ram --vram-reserve-mib 768 --vision dynamic
```

Use `--spec 0` to disable speculation, `--drafter mtp` for the integrated MTP comparison and `--ple-io direct` for SSD PLE placement. Unload other large models before starting the trial. Use the native API catalog, record the actual pack, requested flags, runtime version, server health and allocation plan. Keep one request active at a time. Post fresh streaming Chat Completions requests to the intended server, recording separate client first-delta and total request times, native prompt/decode counters, usage, finish cause and GPU/host samples. Pooled decode uses total native predicted tokens divided by total native decode seconds. Capture hardware data at two-second intervals. The published report describes the timing scope and accuracy checks.

The original seven-task panel used existing public EvalPlus task IDs HumanEval/0, HumanEval/124, Mbpp/2 and Mbpp/448, two structured factual/inventory checks and the independent Bayesian oracle problem. Reconstruct coding task statements from the pinned datasets described in [EvalPlus methodology](../../methodology/evalplus.json). Preserve sampling and caps from the report. The archive used an earlier private prompt harness, so a regenerated public prompt is a new experiment. Keep reference and deliberate-failure controls and run candidate code only in the official isolated evaluator. The published [grading workflow](../../scripts/grade.py) is the existing repository's grader entry point.

For controlled short probes use two prompts respectively requesting a long JSON inventory and extended neutral prose, with no thinking, temperature 0 and 192 output tokens. For context retrieval construct fictional sorted rows with seven-digit randomly generated tickets, unit counts and a deterministic seed (`29100 + row_count`). Generate 155, 320, 650 and 1,300 rows using Python's `random.Random`; select rows at indices 6, `row_count // 2 - 1` and `row_count - 5`. Request the three tickets and sum of units using exact JSON and a 384-token cap. Compare to independently computed values. Repeat identical long input separately to test caching. For vision, generate two counterfactual images with two rectangles on a white background and reverse their red/blue order. Score semantic correctness and strict JSON separately.

For the repaired GGUF arm, first build a generic one-file pack from the pinned Basalt converter and a complete NVFP4 GGUF source. Set `PYTHONPATH` to the matching Basalt checkout's `tools` directory and install its required Python dependencies (including NumPy). Then run `repack_nvfp4.py SOURCE_GGUF CONVERTED_PACK NEW_PACK VERIFICATION_JSON`. This produces a new pack and checks all original expert bytes and weight-scale tails. It was written for the tested 40-layer, 256-expert layout and does not generalize to other model families. The resulting pack requires `--spec 0`. Activation scales and auxiliary representation differ across runtimes.

To repeat the desktop comparison, use [Freefall v0.3.0](https://github.com/walidboulanouar/freefall/releases/tag/v0.3.0) on Windows with a single explicitly isolated synthetic target app and loopback provider. Recreate the eight categories in the report with disposable data. Obtain independent assertions of the saved note, moved file, final spreadsheet cells, form submission, correction, calculator display and voice-derived text. Measure native client times separately from fixture startup. Preserve guard refusals and supplemental retries as separate cases. The synthetic tasks and exact private automation receipts are unavailable here, so a live rerun measures a newly specified panel. The supplied public data is sufficient to reproduce the published measured aggregates without rerunning the desktop tasks.
