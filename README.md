# Local LLM benchmarks

## Operating workflow

- [Game development](workflows/game-development.md) covers tool selection, bounded delegation and independent acceptance.

Reproducible programming benchmarks for locally served models. Each published run pairs frozen model-generated Python with the official EvalPlus outcomes and the time and tokens spent on **every** attempt.

## Independent Basalt throughput and full EvalPlus · December 19, 2026

The earlier 252.8 tokens/s result is independently confirmed. Repeated, externally timed Qwen4 requests measured **257.3 tokens/s** on Basalt with DFlash2, **104.1** without speculation and **63.5** on a fresh Magnitude round. On the full 542-task EvalPlus suite, the official Basalt pack passed **445 expanded tests (82.1%) in 16.1 minutes with reasoning disabled**, versus 413 (76.2%) in 48.6 minutes with high reasoning. Both full runs returned every response and passed the official grader controls. The installed community benchmark also completed at 320.8 native decode tok/s. [Final report and figures](reports/basalt-validation-20261219.md) · [Numeric task outcomes and paired analysis](results/basalt-validation-20261219) · [Reproduction scripts](scripts/basalt-validation/README.md)

## Basalt-Ada and Freefall · December 19, 2026

On a seven-request Qwen4 panel, the official Basalt NVFP4 pack with DFlash2 completed in **58.44 s** versus Magnitude's **236.80 s**. Server-reported pooled decode reached **252.8 versus 56.1 tokens/s**. Both passed two of four expanded EvalPlus tests and five of eight independently checked desktop tasks. This is a small configuration-level pilot with different weight packs. Basalt-Ada is our preferred local runtime for compatible workloads, subject to independent acceptance. [Report](reports/basalt-freefall-20261219.md) · [Sanitized numerical measurements](results/basalt-freefall-20261219) · [Reproduction and analysis](scripts/basalt-freefall/README.md)

## Repetition in archived completions · December 17, 2026

Across 4,336 EvalPlus responses, the published repetition rule would have interrupted 135 eventual passes and 95 failures. A reasoning-only guard with code protection found one failed response it could have stopped, for an estimated 11,757 tokens saved. [Report](reports/repetition-20261217.md) · [Metrics and tables](results/repetition-20261217) · [Offline reproduction](scripts/repetition/README.md)

## Qwen4 NVFP4 on an RTX 4070 · December 16, 2026

**December 16 recommendation was Magnitude 0.3.25 for this setup.** On eight matched EvalPlus tasks, the archived Magnitude run took 113.52 seconds and Ollama's API took 132.06 seconds. Launching Ollama's bundled llama.cpp server directly with an expert cache and pinned host memory took 108.84 seconds. The small time saving came with higher CPU use and GPU power draw. Ollama and the pinned configuration each passed seven expanded tests, compared with six for Magnitude. [Runtime comparison and limitations](reports/nvfp4-runtime-20261216.md) · [48 per-task results](results/nvfp4-runtime-20261216/task-results.csv)

## Eight-configuration reasoning comparison · December 15, 2026

Each configuration answered the same 542 EvalPlus tasks. Mellum2.1 Thinking passed 456 expanded tests in 80.0 request minutes. Instruct passed 432 in 13.7 minutes. The three Qwen builds gained 14, 24 and 15 expanded passes with reasoning disabled. These are measurements of first-attempt Python function completions. [Full report](reports/eight-way-reasoning-20261215.md) · [Sanitized task results and settings](results/eight-way-reasoning-20261215) · [Reasoning-expenditure analysis](reports/reasoning-expenditure-20261215.md)

In a retrospective replay, an independent original-test failure detector would route 63 of Instruct's responses to Mellum Thinking. Measured responses and request times for those task IDs yield 461 expanded passes in 34m 56s before any model-switching, checking or supervisor costs. Production fallback receives diagnostic feedback, a shared 8,000-token allowance and tools. Its effectiveness is a separate development question.

The December 16 development policy prioritized deterministic tools and direct supervisor work, using Mellum2.1 Instruct for justified local assignments and Thinking or selected NVFP4 for targeted repairs. The [current workflow](workflows/game-development.md) now favors compatible Basalt-Ada workloads. Cloud savings remain unmeasured. [Supervisory methodology and history](methodology/mellum-supervision.md)

## Four-model full EvalPlus · December 15, 2026

Mellum2.1 Instruct, NVFP4, IQ3_XXS, and IQ3_S completed the same 542 tasks per model. Expanded-test passes were 432, 423, 415, and 407 respectively. [Report](reports/four-way-20261215.md) · [Per-task CSV](results/four-way-20261215/task-results.csv) · [Summary and configuration](results/four-way-20261215)

## Final paired results · IQ3_XXS and NVFP4

On the same 542 tasks, NVFP4 passed **419** expanded tests (77.3%) and IQ3_XXS passed **414** (76.4%). There were 385 passes in common, 29 IQ3-only passes, 34 NVFP4-only passes and 94 shared failures. A perfect selector could reach **448/542 (82.7%)**. The exact paired tests did not establish an accuracy advantage on either suite.

| Tested configuration | HumanEval+ | MBPP+ | Expanded correct/hour | Cap exhaustions |
| --- | ---: | ---: | ---: | ---: |
| IQ3_XXS | 148/164 | 266/378 | 159.8 | 7 |
| NVFP4 | 149/164 | 270/378 | 117.6 | 2 |

The earlier Qwen-only proposal starts with NVFP4 and allows one IQ3 fallback after an independent acceptance check fails. The observed advantage in nonempty completion is small, and the number of supervisor interventions was not measured. The full report includes original-test scores, paired intervals, observed token-budget curves, timing percentiles and failure cases. [Final analysis and figures](reports/paired-20261211.md) · [Updated escalation policy](methodology/agent-budget-policy.md) · [Machine-readable results](results/paired-20261211) · [Independent failure analysis](reports/paired-failure-analysis.md)

## Preliminary IQ3 results

Qwen4-35B-A3B GSQ–RCO IQ3_XXS solved **148/164 HumanEval+ tasks** and **266/378 MBPP+ tasks**. The submissions were generated locally and graded on a GitHub-hosted Linux runner. An independent local WSL 2 run subsequently confirmed every original and expanded IQ3 task outcome. The public tables below report the GitHub-hosted IQ3 grade. [Task-level agreement across hosts](results/qwen4-iq3-20261211/48889614299-1/local-confirmation.json) [Completed Actions run](https://github.com/PhaedrusXY/local-llm-benchmarks/actions/runs/48889614299) · [Download the official grader artifact](https://github.com/PhaedrusXY/local-llm-benchmarks/actions/runs/48889614299/artifacts/16576696508)

| Suite | Original pass@1 | Expanded pass@1 | Expanded passes per generation hour |
| --- | ---: | ---: | ---: |
| HumanEval | 159/164 (97.0%) | 148/164 (90.2%) | 249.9 |
| MBPP | 352/378 (93.1%) | 266/378 (70.4%) | 133.1 |
| Combined on this task mix | 511/542 (94.3%) | 414/542 (76.4%) | 159.8 |

The added tests caught 11 HumanEval answers and 86 MBPP answers that passed their original tests. All 542 attempts count, including the seven that returned no final code. The official evaluator recorded zero infrastructure failures and zero task-level timeout labels. Two failures hit the independent diagnostic replay's time limit. [All task outcomes](results/qwen4-iq3-20261211/48889614299-1/task-results.csv) · [Raw evaluator results](results/qwen4-iq3-20261211/48889614299-1/raw)

### Time and reasoning efficiency

Generation took **2 h 35 min 27 s** and consumed **730,352 output tokens**, including reasoning. The median task took **12.1 s** and used **932 tokens**. The mean length was 1,348 tokens. The model delivered **78.3 tokens/s end to end**, **83.5 tokens/s during decode**, and spent **1,764 generated tokens per expanded-test pass** across all attempts.

Of 414 expanded-test passes, **396** finished within 2,048 tokens and **409** within 4,096. Seven MBPP+ attempts each used the full 16,384-token allowance and provided no final code. They accounted for 22.3 minutes and 15.7% of output tokens. The saved responses show repeated sequence calculations, precision checks and attempts to reconcile examples with competing interpretations. Budget figures describe the responses actually generated. Independent runs with smaller caps could yield different outcomes. [Truncation analysis](reports/iq3-truncations.md) · [Distributions, failures and budget tables](reports/qwen4-iq3-20261211/48889614299-1.md)

![Fraction of full-suite tasks solved within each observed output length](figures/qwen4-iq3-20261211/48889614299-1.png)

### What ran

Generation used an Intel Core i7-13700F, 64 GB RAM, an NVIDIA RTX 4070 (12 GB), Windows 11 and Magnitude 0.3.25. IQ3 weights came from ISTA-DASLab revision `97be0ad8caca2bdc547333da095d8551bc8019c2`. Both configurations use the Magnitude DFlash2 BF16 drafter at block size 8. Each task received one fresh response with 32,768 context, high reasoning, a 16,384-token combined output cap, temperature 1.0, top-p 0.95, top-k 20, min-p 0, presence penalty 0, repetition penalty 1 and seed 424242. [Configuration](configurations/qwen4-iq3-20261211.json) · [Frozen protocol and ordered task IDs](methodology/evalplus.json)

GitHub graded HumanEval+ v0.1.10 and MBPP+ v0.2.0 using the pinned EvalPlus source and Docker image. Docker disabled networking for candidate execution and enforced 2 CPUs, 6 GiB memory, 192 PIDs, one evaluation worker and a 4 GiB process limit. Reference solutions passed and deliberately incorrect controls failed the original and expanded tests on each suite. The cloud runner used an Intel Xeon 6975P-C running Ubuntu, while local grading uses Docker on WSL 2. CPU-dependent timeouts can differ. [Actual runner environment](results/qwen4-iq3-20261211/48889614299-1/environment.json) · [Official controls](results/qwen4-iq3-20261211/48889614299-1/raw/controls)

### Published reference scores

The EvalPlus leaderboard reports **87.2% HumanEval+ and 72.2% MBPP+** for GPT-4o (August 2024), and **81.7% and 74.3%** for Claude Sonnet 3.5 (June 2024). These are historical external results. The leaderboard uses greedy decoding and describes 399 hand-verified MBPP tasks. This run used seeded sampling, reasoning tokens and 378 verified MBPP IDs. Public benchmark exposure, prompts, inference settings and host differences limit quantitative comparisons. The results measure standalone Python function writing. They do not establish equivalent agent performance or predict Unreal Engine build success. A common preconversion checkpoint for IQ3 and NVFP4 was not verified. [EvalPlus leaderboard protocol](https://evalplus.github.io/leaderboard.html) · [Revision-pinned leaderboard data](https://github.com/evalplus/evalplus.github.io/blob/87418456d3a8c2bc6265f24ff91d2dd0e7993f4b/results.json)

## Agent deployment implications (preliminary)

The completed IQ3 data suggest a useful starting point for bounded local-agent assignments: **4,096 generated tokens** as the standard escalation threshold, with 2,048 for routine tasks and 8,192 for more complex subtasks.

Retrospectively, 4,096 tokens covers 409 of the 414 expanded-test successes (98.8%) and would save an estimated 22.0 minutes under a constant-decode-rate approximation. A 2,048-token threshold covers 396 successes (95.7%) with an estimated 34.1 minutes saved. Neither threshold has been tested in a new capped run; harder problems tend to elicit more tokens, and tool-using agents differ from single-turn function generation.

We propose a supervisor-managed cumulative token budget, independent verification, stall detection and safe escalation with partial work preserved. The policy and the reduced-budget/adaptive follow-up experiment are documented in [Agent budget and escalation policy](methodology/agent-budget-policy.md). Reproduce the retrospective estimates with `python scripts/retrospective_budget.py`. No changes to the frozen IQ3 run or ongoing NVFP4 protocol are implied.

## Supervised workers: next development experiment

A subsequent Unreal Engine development session reported usable local contributions on three of eight assignments; five exhausted their output budgets. The worker was a one-shot API wrapper, not a tool-using coding agent. The completed 24-trial replay study yielded **4/24 behavioral passes**, all on the narrowed ledger exporter. Twelve reasoning-enabled station and mesh trials exhausted the 4,000-token cap without final answers. Disabling reasoning increased code delivery but did not improve the observed pass count. See the [completed replay report and per-trial token data](reports/firstbreath-worker-replays-20261214.md). These are operator-reported results, not independently audited raw receipts.

The next priority is a **tool-enabled local worker with precise task packets, incremental edits, independent tests, bounded feedback and a cumulative token ledger**, before expanding the model comparison. The game-development pilot uses the user's chosen 4,000-token allowance per assignment; this is not the 16,384-token EvalPlus protocol or a demonstrated optimal cap. The [worker-interface and delegation protocol](methodology/supervised-worker-interface.md) describes the proposed architecture and staged comparison. The earlier benchmark findings remain unchanged.

## Reproduce or extend the run

Open **Actions → Grade frozen submissions → Run workflow**, choose `qwen4-iq3-20261211` and select both suites or one. The workflow verifies both dataset hashes and both frozen submission files before scoring. Each invocation retains its own artifact. To rebuild the analysis after downloading and extracting the artifact, run `python scripts/analyze.py /path/to/extracted-artifact qwen4-iq3-20261211` from the checkout. [Full instructions and attribution](methodology/README.md) · [Frozen submissions](submissions/qwen4-iq3-20261211) · [Machine-readable summary](results/qwen4-iq3-20261211/48889614299-1/summary.json) · [Figure specification](figures/qwen4-iq3-20261211/48889614299-1.vl.json)
