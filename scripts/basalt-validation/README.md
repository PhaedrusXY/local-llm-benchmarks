# Reproduce the independent validation

The preliminary analysis is entirely offline. From this repository's root, run the following with Python 3.10+.

```sh
python scripts/basalt-validation/analyze_validation.py --data results/basalt-validation-20261219
```

The regenerated `analysis.json` aggregates the 85 delivered performance receipts and the 26 independently retokenized archived responses. The primary scope excludes the additional delivered Magnitude response after the first comparison round. The interrupted subsequent request has no complete scored receipt. Use Matplotlib to regenerate the figure.

```sh
python scripts/basalt-validation/plot_validation.py --analysis results/basalt-validation-20261219/analysis.json --output figures/basalt-validation-20261219
```

`export_validation.py` recreates the explicitly allowed numeric fields from the operator's compatible local run archive. `retokenize_archived_pilot.py` uses an existing pilot archive, a Qwen4 Magnitude GGUF and the official Basalt pack's own files. Both omit prompts, raw model text, absolute timestamps and private machine paths. The original raw SSE and model responses remain in the local archive.

## Run the benchmarks

Install or use the pinned [Basalt-Ada release](https://github.com/KurrynDev13/Basalt-Ada/releases/tag/v0.9.0-ada.1), the [official Qwen4 NVFP4 pack](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt/tree/e986e975935d96b01f491dd9f9bf4ca9dce112d5), and the matching Basalt source `tools` directory, with its Python dependencies and `psutil`. The Magnitude comparison uses the original NVFP4 GGUF revision `6205f4e2717c518d64219e7e67013b1553b12290` and pinned Magnitude 0.3.25. Verify that the direct loopback catalog returns the expected model and 32,768 context. The Basalt client expects `http://127.0.0.1:18082/v1` and alias `qwen4`, while the Magnitude client expects its usual local inference endpoint and exact model ID. Keep one model resident at a time and use a dedicated benchmark launch.

```powershell
basalt serve Qwen4-35B-A3B-NVFP4.basalt --alias qwen4 --host 127.0.0.1 --port 18082 --gpu 0 --max-context 32768 --kv int8 --spec 8 --drafter dflash2 --ple-io ram --vram-reserve-mib 768 --vision dynamic
```

Use `--spec 0` for the independent no-draft comparison. The portable client accepts `--root`, `--baseline`, `--pilot` and `--gguf` paths as arguments, so no local installation paths are embedded in the published code. The pilot directory is expected to contain the original `results/inference/basalt-official-dflash/{panel,probes,contexts}/plan.json` receipts, the `models/Qwen4-35B-A3B-NVFP4.basalt` file and `source/Basalt-Ada/tools`. The original pilot prompts remain in its private archive. The task contents, limits, categories and independent count in the report allow a related panel to be reconstructed. A changed prompt panel is a new experiment.

```sh
python scripts/basalt-validation/benchmark_client.py --root NEW_ARCHIVE --baseline FROZEN_INPUTS --pilot PILOT_ARCHIVE --gguf QWEN4_NVFP4_GGUF --phase performance --arm basalt-dflash --repeats 3 --timeout 600
python scripts/basalt-validation/benchmark_client.py --root NEW_ARCHIVE --baseline FROZEN_INPUTS --pilot PILOT_ARCHIVE --gguf QWEN4_NVFP4_GGUF --phase performance --arm basalt-no-draft --repeats 3 --timeout 600
```

For the complete quality study, download the versioned EvalPlus datasets from [the frozen protocol](../../methodology/evalplus.json). The exact previous prompt-file bytes can be reconstructed from the official releases, without publishing an archive of raw prompts. The script verifies both dataset hashes, all task IDs and the original prompt-file SHA-256 `3c49abf79de86eb829efd386678df7cacf1bcab721431c9a3f63ca4da4b11aa2`.

```sh
python scripts/basalt-validation/prepare_frozen_prompts.py --datasets DATA_DIRECTORY --protocol methodology/evalplus.json --output FROZEN_INPUTS/prompts.json
python scripts/basalt-validation/benchmark_client.py --root NEW_ARCHIVE --baseline FROZEN_INPUTS --pilot PILOT_ARCHIVE --gguf QWEN4_NVFP4_GGUF --phase evalplus --arm basalt-dflash --effort none
python scripts/basalt-validation/benchmark_client.py --root NEW_ARCHIVE --baseline FROZEN_INPUTS --pilot PILOT_ARCHIVE --gguf QWEN4_NVFP4_GGUF --phase evalplus --arm basalt-dflash --effort high
```

Use the existing [official grading entry point](../grade.py) and its pinned Linux evaluation environment with canonical and intentional-failure controls. Extract final answers using the frozen EvalPlus sanitizer and preserve each first response, including capped or empty completions. The benchmark client saves all raw artifacts locally and refuses to replace ambiguous incomplete attempts or mix settings. For the official community benchmark, the installed Ada version exposes `basalt-bench --community --model MODEL.basalt --submitter NAME --community-dir OUTPUT --fixtures FIXTURES --logs LOGS`; this separate vendor-defined preset has its own fixed conditions.
