# Reproduce the repetition analysis

The package provides two offline entry points. The published panel can be reproduced directly from the released numeric metrics. The detectors can also scan a reader's own locally retained completions. Python 3.11 or newer is sufficient. Matplotlib is optional for plotting.

Run these commands from the repository root.

```sh
python -B -m unittest discover -s scripts/repetition -p 'test_*.py'
python -B scripts/repetition/summarize.py results/repetition-20261217/metrics.csv --out reproduction/tables
python -B scripts/repetition/figures.py --tables reproduction/tables --out reproduction/figures
```

The released [metrics CSV](../../results/repetition-20261217/metrics.csv) has one row per public EvalPlus task and condition. It records combined tokens, prompt length, decode duration, test verdicts, cap and text-presence flags, per-field detector indicators, estimated cutoff tokens and a parseable-prefix indicator. A missing cutoff is blank. Pass indicators use 1 for a pass. Each estimated cutoff is measured from the start of generation and already accounts for any earlier reasoning field. The summary code groups by task, applies the deterministic hash split in `detector_config.json`, and recomputes rates, intervals, paired McNemar tests with Holm adjustment, outcome associations, and the five replay rows. Plots use the resulting tables directly.

The released archive contains measurements. Reproducing detector decisions from scratch requires locally retained completion text. To analyze a local corpus, prepare one JSON object per line with the fields below and invoke the scanner. The input texts remain on the machine running the script. Keep the JSONL outside the repository.

```sh
python -B scripts/repetition/analyze.py local-completions.jsonl --out reproduction/local-metrics.csv
```

| Field | Type and purpose |
| --- | --- |
| `task_id`, `condition` | Strings identifying matched task and condition |
| `reasoning`, `final` | Text in generation order, with reasoning treated as preceding final output |
| `generated_tokens`, `input_tokens`, `decode_ms` | Combined native generation and prompt counts and decode duration |
| `base_pass`, `expanded_pass` | Archived Boolean grades, joined after cutoff decisions |
| `finish_reason`, `max_tokens` | Optional string and per-request cap used to identify length stops |
| `native_reasoning_tokens` | Optional native split for estimating a prefix token position |
| `reasoning_tokens_estimated`, `final_tokens_estimated` | Optional tokenizer counts for split estimation when the native split is missing |
| `extracted_code` | Optional separately extracted source for classifying final-field code |
| `tool_arguments` | Optional text for allocating the token total across captured fields |
| `stream_boundaries` | Optional object mapping field names `reasoning` and `final` to sorted character offsets |

The published summary groups the 542 tasks in the frozen eight-condition panel. The scanner works on other corpora and emits per-response metrics. Scan output contains only the declared scalar fields. It reads Python source with the AST parser for prefix detection and never executes a submitted answer.
