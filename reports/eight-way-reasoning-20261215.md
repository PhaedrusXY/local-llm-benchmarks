# Eight-configuration EvalPlus comparison

Each condition has 542 first-attempt responses on the same 164 HumanEval and 378 MBPP tasks. The new Mellum Thinking arm and three Qwen Off arms add 2,168 responses to the previous four-model run.

| Configuration | HumanEval original / expanded | MBPP original / expanded | Original | Expanded | Request time | Decode tok/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mellum2.1 Instruct | 153 / 151 of 164 | 326 / 281 of 378 | 479/542 | 432/542 (79.7%) | 13m 43s | 191.6 |
| Mellum2.1 Thinking | 160 / 153 of 164 | 359 / 303 of 378 | 519/542 | 456/542 (84.1%) | 1h 20m 1s | 184.3 |
| NVFP4 Off | 153 / 147 of 164 | 338 / 290 of 378 | 491/542 | 437/542 (80.6%) | 1h 21m 30s | 50.0 |
| NVFP4 High | 160 / 150 of 164 | 355 / 273 of 378 | 515/542 | 423/542 (78.0%) | 3h 41m 9s | 60.0 |
| IQ3_XXS Off | 155 / 149 of 164 | 333 / 290 of 378 | 488/542 | 439/542 (81.0%) | 49m 46s | 70.8 |
| IQ3_XXS High | 158 / 147 of 164 | 353 / 268 of 378 | 511/542 | 415/542 (76.6%) | 2h 26m 58s | 88.9 |
| IQ3_S Off | 152 / 146 of 164 | 330 / 276 of 378 | 482/542 | 422/542 (77.9%) | 52m 10s | 72.2 |
| IQ3_S High | 158 / 148 of 164 | 352 / 259 of 378 | 510/542 | 407/542 (75.1%) | 2h 27m 29s | 82.6 |

![Expanded accuracy versus request duration](../figures/eight-way-reasoning-20261215/accuracy-time.png)

| Configuration | Output tokens | Mean / median tokens | End-to-end tok/s | Median / P90 / P95 seconds | Expanded passes/hour | Seconds/pass | Caps / empty finals / empty extracts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mellum2.1 Instruct | 151,676 | 280 / 170 | 184.4 | 0.9 / 1.9 / 2.5 | 1890.6 | 1.9 | 1 / 0 / 0 |
| Mellum2.1 Thinking | 877,825 | 1620 / 1040 | 182.9 | 5.5 / 15.5 / 24.9 | 341.9 | 10.5 | 3 / 3 / 0 |
| NVFP4 Off | 222,688 | 411 / 266 | 45.5 | 6.1 / 12.4 / 17.6 | 321.7 | 11.2 | 1 / 0 / 0 |
| NVFP4 High | 761,095 | 1404 / 902 | 57.4 | 16.2 / 39.7 / 69.9 | 114.8 | 31.4 | 5 / 5 / 0 |
| IQ3_XXS Off | 181,691 | 335 / 258 | 60.9 | 4.3 / 8.8 / 10.9 | 529.3 | 6.8 | 1 / 0 / 0 |
| IQ3_XXS High | 723,421 | 1335 / 902 | 82.0 | 11.1 / 24.4 / 44.1 | 169.4 | 21.2 | 4 / 4 / 0 |
| IQ3_S Off | 192,936 | 356 / 257 | 61.6 | 4.2 / 9.1 / 11.7 | 485.3 | 7.4 | 1 / 0 / 0 |
| IQ3_S High | 682,155 | 1259 / 856 | 77.1 | 11.4 / 24.3 / 44.7 | 165.6 | 21.7 | 4 / 4 / 0 |

## Mellum Thinking versus Instruct

Thinking changed the original-test pass count by **+40** and the expanded-test count by **+24**. 37 tasks passed expanded tests only on Thinking and 13 only on Instruct. The expanded-test paired McNemar p-value was 0.000936. The paired 95% accuracy-difference interval was +1.85 to +7.01 percentage points. MBPP accounted for **22 of the 24** additional expanded passes.

Among **475 shared original-test passes**, Thinking had 48 expanded failures and Instruct had 46 (exact paired p = 0.815). Thinking solved 26 of the 80 tasks all three Qwen High configurations missed. Instruct solved 23 of that same set. Each Mellum checkpoint alone solved three tasks across all eight conditions. The per-task summary lists both sets.

Thinking used **1h 6m 18s additional generation time** (5.84× total Instruct request time) and +726,149 generated tokens. That was 165.8 additional request seconds per net expanded-test pass.

Mellum Instruct and Thinking are distinct trained checkpoints. The Qwen High/Off pairs reuse the same weights within each quantization. Both Mellum arms used Ollama 0.40.21, their native GGUF templates, 32,768 served context, the same 16,384-token cap and sampling settings, and no extra speculation.

The pinned Thinking tokenizer estimated median **872 reasoning tokens** and **140 final-answer tokens** per task. Reasoning accounted for 89.8% of re-encoded text tokens. Ollama's native total is recorded separately. Retokenized segments omit boundaries and EOS.

## Runtime and template checks

The same Ollama 0.40.21 binary served the Thinking arm in an isolated process with the embedded GGUF renderer selected. A render-only probe verified that the stock Ollama registry template prefills an opening thinking marker. The embedded JetBrains template lets the checkpoint emit that marker. The 33 completed stock-template responses are preserved as preflight evidence outside the scored dataset. Every scored Thinking task used the embedded template.

Ollama logged **29/29 model layers on the GPU**, a 7572.5 MiB GPU model buffer and 121.5 MiB of pinned host model buffer. All transformer layers used GPU placement.

Weighted API-reported prompt throughput was **2694 tokens/s** across 542 requests. The excluded first-programming diagnostic reported 4.61 s of model loading. Ollama reported zero cached prompt tokens on all 542 scored requests.

Whole-device VRAM use during scored stages peaked at **9.47 GiB**. System-wide RAM use during scored stages had a median of **24.7 GiB** and a sampled peak of **25.5 GiB**.

## Implementation failure profiles

| Configuration | Cap with no candidate | Empty final | Empty extraction | Invalid Python | Original test failure | Expanded-only failure |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mellum2.1 Instruct | 0 | 0 | 0 | 0 | 63 | 47 |
| Mellum2.1 Thinking | 3 | 0 | 0 | 0 | 20 | 63 |
| NVFP4 Off | 0 | 0 | 0 | 0 | 51 | 54 |
| NVFP4 High | 5 | 0 | 0 | 0 | 22 | 92 |
| IQ3_XXS Off | 0 | 0 | 0 | 0 | 54 | 49 |
| IQ3_XXS High | 4 | 0 | 0 | 0 | 27 | 96 |
| IQ3_S Off | 0 | 0 | 0 | 0 | 60 | 60 |
| IQ3_S High | 4 | 0 | 0 | 0 | 28 | 103 |

Failure categories are mutually exclusive. A capped response with candidate code is classified by the candidate result. Test failures include failures reported by the pinned grader.

## Original-test success and implementation robustness

The common original-test intersection across all eight contains **404 tasks**.

![Expanded-only failures on shared original successes](../figures/eight-way-reasoning-20261215/conditional-failures.png)

| Configuration | Expanded failures on the common original-pass set | Failure rate |
| --- | ---: | ---: |
| Mellum2.1 Instruct | 35/404 | 8.7% |
| Mellum2.1 Thinking | 39/404 | 9.7% |
| NVFP4 Off | 37/404 | 9.2% |
| NVFP4 High | 61/404 | 15.1% |
| IQ3_XXS Off | 36/404 | 8.9% |
| IQ3_XXS High | 63/404 | 15.6% |
| IQ3_S Off | 40/404 | 9.9% |
| IQ3_S High | 66/404 | 16.3% |

## Mellum Instruct fallback replay

The ideal replay detects expanded failures. The original-test detector triggers only on original failures. Both use actual request durations and exclude model switches, grading and supervisor overhead.

| Fallback | Detector | Fallback calls | Added expanded passes | Total expanded passes | Time |
| --- | --- | ---: | ---: | ---: | ---: |
| Mellum2.1 Thinking | Expanded | 110 | 37 | 469/542 | 41m 53s |
| Mellum2.1 Thinking | Original | 63 | 29 | 461/542 | 34m 56s |
| NVFP4 Off | Expanded | 110 | 36 | 468/542 | 45m 44s |
| NVFP4 Off | Original | 63 | 25 | 457/542 | 39m 24s |
| NVFP4 High | Expanded | 110 | 41 | 473/542 | 1h 32m 58s |
| NVFP4 High | Original | 63 | 29 | 461/542 | 1h 11m 39s |
| IQ3_XXS Off | Expanded | 110 | 36 | 468/542 | 29m 34s |
| IQ3_XXS Off | Original | 63 | 25 | 457/542 | 25m 38s |
| IQ3_XXS High | Expanded | 110 | 36 | 468/542 | 1h 7m 7s |
| IQ3_XXS High | Original | 63 | 25 | 457/542 | 51m 48s |
| IQ3_S Off | Expanded | 110 | 31 | 463/542 | 31m 57s |
| IQ3_S Off | Original | 63 | 24 | 456/542 | 28m 10s |
| IQ3_S High | Expanded | 110 | 32 | 464/542 | 1h 6m 57s |
| IQ3_S High | Original | 63 | 28 | 460/542 | 54m 12s |

## Qwen within-checkpoint results and difficulty

The three matched High–Off effects, the earlier 441-task replication, conditional robustness tests, historical variability, complexity comparisons and Qwen fallback replays are preserved in the seven-condition report.
[Qwen reasoning-mode analysis](../reports/qwen-reasoning-off-20261215.md)

![Paired Qwen gains and losses](../figures/eight-way-reasoning-20261215/paired-changes.png)

## Representative Mellum disagreements

- On `Mbpp/92`, Thinking accepted a two-digit number with distinct alternating digits. Instruct required three digits and failed the expanded case `82`. This task was solved only by Thinking across the eight configurations.
- On `Mbpp/138`, the reference excludes the zero exponent. Thinking checked for a positive even integer. Instruct's binary-representation argument accepted every positive integer and failed the original input `7`.
- On `Mbpp/608`, Thinking used a Bell triangle and supplied the requested `bell_Number` entry point. Instruct supplied `bell_number`, so the evaluator could not call the requested function. The entry-point mismatch prevented the evaluator from testing its mathematical implementation.
- On `HumanEval/75`, Thinking counted actual prime factors. Instruct floor-divided by the candidate pair without first checking that their product divided the number. It accepted `10` in an original test.
- On `HumanEval/22`, Thinking used `isinstance(value, int)` and included Booleans. Instruct explicitly excluded them and passed the expanded case containing both `True` and `False`.
- On `Mbpp/170`, Thinking added an index-reordering step and returned elements for an inverted range. Instruct kept Python's empty-slice behavior and passed. The original example exercised only an ascending range.
- On `HumanEval/93`, Thinking used its entire 16,384-token allowance without emitting a final implementation. Instruct completed a passing implementation.

## Configuration and acceptance

The Thinking arm used the official plain Q4_K_M download and a diagnostic with separate native thinking and final-answer fields. Extraction and grading used the same pinned Linux container, prompts and data as before. The final answer alone entered the sanitizer. Both safe extraction and grading held networking disabled.

[Per-task outcomes and checksums](../results/eight-way-reasoning-20261215/task-results.csv) · [Full paired summary](../results/eight-way-reasoning-20261215/summary.json) · [Configuration](../results/eight-way-reasoning-20261215/configuration.json)

## Supervisor/worker pilot shortlist

Use Mellum2.1 Instruct as the first worker on matched project assignments with independent acceptance checks. If it fails an original test, the replay with Mellum Thinking recovered **29 of 63** routed requests and reached **461/542** expanded passes in **34m 56s** total request time. IQ3_XXS Off recovered **25 of 63** and reached **457/542** in **25m 38s**. Thinking bought four extra passes over that fallback for about nine extra request minutes. NVFP4 High recovered the same 29 as Thinking under this detector and took **1h 11m 39s** in total. The expanded-failure oracle yielded 469 for the Thinking fallback and 473 for NVFP4 High at substantially higher request cost.

All 47 Instruct solutions that passed original tests but failed expanded tests escaped the original-test trigger. The expanded-failure replay could route those cases and recover eight more of them with Thinking. In a project pilot, measure accepted patches, supervisor repair and work created by weak acceptance checks. Include cold model switches and local verification time in end-to-end measurements. The score and timing here come from single first attempts at Python functions, with no tools. Production Unreal assignments will need their own validation.

[Reasoning expenditure and archived-token audit](reasoning-expenditure-20261215.md)
