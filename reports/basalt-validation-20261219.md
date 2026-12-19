# Independent Basalt-Ada throughput and full EvalPlus validation

December 19, 2026 · completed performance and accuracy study

**The original 252.8 tokens/s result is independently confirmed on this RTX 4070.** The saved original responses yield 252.3 visible tokens/s using a conservative client-duration proxy, compared with the original server counter of 252.8. A new externally timed, independently tokenized repeat of the same seven task contents yielded **257.3 tokens/s** across three Basalt DFlash2 rounds, versus 257.4 from the server. The same first round measured 260.7 for Basalt and 63.5 for Magnitude. The official community preset reached 320.8 tok/s on its own fixed decode fixtures.

On the full 542-task EvalPlus benchmark, **Basalt with reasoning off passed 445 expanded tests (82.1%) in 16.1 request minutes**. High reasoning passed 413 (76.2%) in 48.6 minutes, despite passing more original tests. The expanded difference was significant in the paired exact test (p = 0.000973). Reasoning off is the preferred first attempt for bounded Qwen coding tasks. Mellum Thinking still has the highest observed standalone expanded score, 456/542, while Mellum Instruct yielded more correct solutions per generation hour. A useful inspected failure can justify a targeted alternate attempt.

[Previous pilot](basalt-freefall-20261219.md) · [Numerical measurements](../results/basalt-validation-20261219) · [Reproduce](../scripts/basalt-validation/README.md)

![Independent estimated decode throughput and original-panel repeat results](../figures/basalt-validation-20261219/performance.png)

## Scope and measurement method

The machine, model packs and native runtime versions match the earlier pilot. Basalt ran its official Qwen4-35B-A3B NVFP4 pack on the Ada v0.9.0-ada.1 Windows build, RAM PLE, 32,768 context, int8 KV and a 768 MiB VRAM reserve. We separately ran DFlash2 with a window of eight and speculation disabled, restarting the dedicated benchmark runtime between arms. Magnitude 0.3.25 used its existing Qwen4 NVFP4 GGUF, 32,768 context and DFlash2 BF16. The existing Magnitude model configuration was checked before loading and again after unloading. Everyday model routing and the earlier experiment archive were preserved.

The new panel consists of the earlier seven requests (four public EvalPlus task IDs, an arithmetic/decision problem and two structured-output cases), fixed creative and structured probes, one conversational task and two longer-context retrieval requests. Each Basalt condition completed 36 requests with three rotated rounds. Each request used a unique short deterministic identifier at the beginning of its otherwise matching message to prevent long cached prefixes. The same identifier and sampling settings were used across configurations. All 84 primary requests reported zero cached prompt tokens. After the complete first 12-task Magnitude round, the operator ended further repeated Magnitude inference to limit marginal work. One additional response was delivered and one in-flight request was interrupted. The 85 completed receipts are retained in the public tables with the extra response identified separately. Basalt's three rounds and Magnitude's first round are the primary analysis. The earlier saved Magnitude and Basalt responses also received independent CPU-side retokenization without generation.

For each streaming request, a Python client measured start, first nonempty reasoning or final-content event, last generated event, last final-content event, last reasoning event and completion using `time.perf_counter_ns()`. Raw SSE, actual returned reasoning and final text, reported usage, native timings, finish reason and speculative counters were saved privately. GPU power, utilization, VRAM and host RAM/CPU were sampled every second. No generated code was executed in this performance phase.

Neither provider returned an explicit emitted-token-ID array on the observed streams. An offline reference byte-level BPE tokenizer loaded the exact vocabulary, merges and token types from the selected official Basalt pack or Magnitude GGUF. It independently encoded the full returned reasoning and content channels separately, verified text round trips and counted the visible tokens in the first event. The external decode estimate divides independently counted tokens after that first event by the interval from first to last generated event. End-to-end throughput divides total visible tokens by full client request duration. Server-native decode divides native predicted tokens by native decode duration. No SSE chunk count or rejected speculative token was treated as output. Old archived streams have first-token and completion timing only, so their decode proxy uses completion minus TTFT and may include final streaming overhead.

## Verified original-panel speed

| Configuration | Primary requests | Independent visible tokens | Total client seconds | Client E2E tok/s | Estimated client decode tok/s | Native decode tok/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Magnitude DFlash2, one round | 7 | 13,725 | 265.66 | 51.7 | **63.5** | 63.5 |
| Basalt no draft, three rounds | 21 | 40,962 | 399.30 | 102.6 | **104.1** | 104.2 |
| Basalt DFlash2, three rounds | 21 | 41,586 | 167.43 | 248.4 | **257.3** | 257.4 |

The independent Basalt DFlash2 estimate was 260.7, 256.1 and 255.1 tok/s across the three rounds. The official pack with speculation achieved 2.47× its no-draft decode rate and 4.05× the fresh Magnitude rate on this task mix. The first Magnitude request included 42.06 seconds before its first generated token while native prefill reported 3.20 seconds, consistent with a substantial cold startup delay. Removing the first task from both first rounds gives 48.45 seconds for Basalt DFlash2 versus 198.68 for Magnitude on the same remaining six tasks. Their independently estimated decode rates were 261.2 and 65.3 respectively. All attempts, including the cold request, remain in the measurements.

| Original archived panel | API completion tokens | Independently visible tokens | Client seconds | Completion-minus-TTFT decode proxy | Native decode tok/s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Magnitude DFlash2 | 12,844 | 12,830 | 236.80 | 56.1 | 56.1 |
| Basalt DFlash2 | 14,337 | 14,323 | 58.44 | **252.3** | **252.8** |

The archive independently reproduces the reported rate without any model execution. All seven original responses per provider differ from the corresponding API count by two visible tokens. Across the newly generated primary panel, the total API-minus-visible count is 51 for each Basalt arm and 17 for Magnitude, with a largest individual difference of two tokens and zero tokenizer round-trip failures. The small discrepancies may reflect control tokens or retokenization across output boundaries. Exact internal emitted token IDs were unavailable for verification.

### Different workloads

| Estimated client decode tok/s | Magnitude DFlash2 | Basalt no draft | Basalt DFlash2 |
| --- | ---: | ---: | ---: |
| Coding | 59.8 | 103.8 | 252.3 |
| Mathematical reasoning | 72.5 | 104.6 | 267.9 |
| Structured output | 46.5 | 102.0 | 240.1 |
| General conversation | 46.4 | 105.6 | 163.3 |
| Creative prose | 30.2 | 102.4 | 133.5 |
| Long-context retrieval | 26.5 | 92.3 | 147.5 |
| All primary requests | 61.2 | 104.0 | 249.6 |

The widest gains are in predictable code and mathematical reasoning output. Creative prose sees a smaller gain from speculation. Long-context decode rates alone omit prefill. The independently measured end-to-end rate for the two longer-context cases was 11.7 tok/s for Basalt DFlash2, 11.2 without speculation, and 3.3 for Magnitude. The earlier pilot's long-context correctness limitations still apply. The full coding benchmark uses 32K configured context and short public coding prompts.

### Speculation and resource measurements

| Original panel (primary) | Proposed | Accepted | Rejected | Acceptance | Peak VRAM (MiB) | Peak system RAM (GiB) | Approx. mean GPU W |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Magnitude DFlash2 | 18,395 | 9,932 | 8,463 | 54.0% | 11,692 | 35.14 | 81.1 |
| Basalt no draft | 0 | 0 | 0 | — | 11,468 | 44.07 | 154.5 |
| Basalt DFlash2 | 26,010 | 19,496 | 6,514 | 75.0% | 11,283 | 43.52 | 172.3 |

These speculative counts are the runtime's own telemetry, with rejected calculated as proposed minus accepted. Split reasoning phases may affect completeness of reported draft counters. They are distinct from emitted visible output. Approximate GPU-only energy for the first seven-request round was 2.60 Wh for Basalt DFlash2, 5.82 without drafting and 5.99 for Magnitude. These estimates use sampled request mean GPU watts times client duration, including the first cold Magnitude request. They exclude CPU, SSD and total-system power. The raw numerical dataset includes per-request RAM, GPU utilization, CPU, power, VRAM and whether a within-request or nearest sample was available.

## Configuration differences and scope

The official Basalt pack (`09bc931b1a7b8e2544fcc2b9d8c567f72e778fd4b4cbad0d7c21f7a74e3d07c0`) and Magnitude's original NVFP4 GGUF use different curated tensor representations, integrated drafters and vocabulary files. Both expose Qwen4's 248,320-token vocabulary size and Qwen4 pre-tokenizer, but the canonical vocabulary, merge and type hashes differ. Magnitude uses the GGUF's compatibility Jinja chat template (SHA-256 `fa5c7fb06ab489f810663114f507c0473460162d89721c3b6b85081a1b65da4f`). The official Basalt pack uses its native Qwen4 encoder (source SHA-256 `23472038a0a350f80821e792daffb69695a9558bed0c55d731a947b88a193375`). These are configuration-level comparisons, including model, encoder and runtime effects.

Sampling remained temperature 1.0, top-p .95, top-k 20, min-p 0, presence penalty 0, repetition penalty 1 and seed 424242 except the fixed creative and structured probes at temperature zero. The seven-task panel kept its earlier low or maximum reasoning requests and original output caps. Both Basalt arms differ only in requested speculation and resultant load/allocation behavior. The sampled answers can differ.

## Official Basalt community preset

The installed `basalt-bench --community` preset completed successfully in 80.5 seconds including setup and cold model loads. Its fixed `community-1` configuration uses int8 KV and the engine defaults, with a fresh engine for the decode fixtures and each prefill depth. An initial submitter-label validation error occurred before inference. The single-word label correction allowed the official preset to finish. No result was submitted upstream.

| Native community fixture | Tokens/s | Draft acceptance |
| --- | ---: | ---: |
| Conversation | 189.0 | 63.3% |
| Structured | 428.8 | 93.2% |
| Prose | 170.9 | 60.8% |
| **Pooled decode (9,529 tokens)** | **320.8** | — |
| 16K prefill | 5,430.3 | — |
| 64K prefill | 5,743.7 | — |

The native fixture suite uses a different input and workload mix from the independently timed API tests. Its measured system read bandwidth was 88.7 GB/s and RTX 4070 PCIe 4.0 ×16 host-to-device transfer was 24.1 GB/s. The 64K prefill completed; this experiment did not test reasoning accuracy at that length. [Official locally produced community row](../results/basalt-validation-20261219/community-preset.json)

## Full EvalPlus evaluation

Both Basalt conditions generated a fresh single-turn response for every frozen task in the original order. The reconstruction script independently verified the exact 542-prompt SHA-256 `3c49abf79de86eb829efd386678df7cacf1bcab721431c9a3f63ca4da4b11aa2`. HumanEval+ v0.1.10 (164 tasks) and MBPP+ v0.2.0 (378 tasks) used the original task statements, sample parameters and 16,384-token combined generation cap. Basalt requested `none` and `high` in separate runs, matching the established Magnitude reasoning settings. Temperature, top-p, top-k, min-p, presence/repetition penalties and seed matched the previous protocol. The Basalt requests streamed to permit external timing, whereas historical full runs used nonstreaming responses. Both Basalt rounds used separate starts of the official RAM PLE/DFlash2 runtime, 32K int8 KV, and single-request concurrency. No automatic retries replaced any response.

The final-answer extraction used the archived text-only parser and pinned EvalPlus sanitizer. Official grading executed candidates inside the existing network-disabled, read-only, unprivileged Linux Docker evaluator, at the pinned EvalPlus revision `26d6d00bb1fd0fa37f39c99d5290da67891d1c5e` and original dataset and grader digests. Canonical and deliberate-failure controls passed in both suites. The official grader returned all 1,084 task outcomes and matched the submitted code. Generation and grading ran separately to avoid affecting performance measurements. [Frozen methodology](../methodology/evalplus.json) · [Execution and integrity evidence](../results/basalt-validation-20261219/execution-summary.json) · [Per-task outcomes](../results/basalt-validation-20261219/evalplus-tasks.csv)

![Full EvalPlus accuracy and expanded correct solutions per generation hour](../figures/basalt-validation-20261219/evalplus.png)

### Original and expanded accuracy

Each cell in the suite columns gives original and expanded pass counts. Every configuration attempted the same 164 HumanEval tasks and 378 MBPP tasks, 542 in total. Historical numbers are from the published eight-configuration comparison.

| Configuration | HumanEval base / expanded | MBPP base / expanded | Combined base | Combined expanded |
| --- | ---: | ---: | ---: | ---: |
| **Basalt NVFP4 off** | **155 / 149** | **346 / 296** | **501 (92.4%)** | **445 (82.1%)** |
| Basalt NVFP4 high | 160 / 149 | 355 / 264 | 515 (95.0%) | 413 (76.2%) |
| Magnitude NVFP4 off | 153 / 147 | 338 / 290 | 491 (90.6%) | 437 (80.6%) |
| Magnitude NVFP4 high | 160 / 150 | 355 / 273 | 515 (95.0%) | 423 (78.0%) |
| Magnitude IQ3_XXS off | 155 / 149 | 333 / 290 | 488 (90.0%) | 439 (81.0%) |
| Magnitude IQ3_XXS high | 158 / 147 | 353 / 268 | 511 (94.3%) | 415 (76.6%) |
| Magnitude IQ3_S off | 152 / 146 | 330 / 276 | 482 (88.9%) | 422 (77.9%) |
| Magnitude IQ3_S high | 158 / 148 | 352 / 259 | 510 (94.1%) | 407 (75.1%) |
| Mellum Instruct | 153 / 151 | 326 / 281 | 479 (88.4%) | 432 (79.7%) |
| Mellum Thinking | 160 / 153 | 359 / 303 | 519 (95.8%) | 456 (84.1%) |

Basalt off scored 92.4% on original tests (95% Wilson interval 89.9–94.4%) and 82.1% on expanded tests (78.7–85.1%). Basalt high scored 95.0% original (92.8–96.6%) and 76.2% expanded (72.4–79.6%). High reasoning gained 14 original passes and lost 32 expanded passes. HumanEval+ expanded accuracy tied at 149/164, with eight unique passes in each mode. The MBPP+ difference came from 53 off-only and 21 high-only passes.

Off beat every measured Qwen configuration in expanded pass count on this task mix. Compared with Magnitude NVFP4 off, the eight additional expanded passes are within the variation of paired disagreements (exact p = 0.291). Mellum Thinking's 456 expanded passes remain the highest observed standalone count, 11 higher than Basalt off (exact paired p = 0.152). These results provide evidence about the tested configurations; small paired differences do not establish a general ranking across workloads. [Historical comparison](eight-way-reasoning-20261215.md)

### Exact paired disagreements

All entries below use expanded pass@1 across 542 identical task IDs. The exact two-sided McNemar tests condition on the discordant counts. All tests are reported unadjusted for multiple comparisons. The final column assumes a perfect selection from either configuration's independently correct output.

| Basalt condition vs comparison | Both pass | Basalt only | Comparison only | Neither | Exact p | Either correct |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Off vs Basalt high | 384 | 61 | 29 | 68 | .000973 | 474 |
| Off vs Magnitude NVFP4 off | 419 | 26 | 18 | 79 | .291 | 463 |
| Off vs Magnitude NVFP4 high | 391 | 54 | 32 | 65 | .0230 | 477 |
| Off vs Mellum Instruct | 409 | 36 | 23 | 74 | .117 | 468 |
| Off vs Mellum Thinking | 426 | 19 | 30 | 67 | .152 | 475 |
| High vs Magnitude NVFP4 high | 391 | 22 | 32 | 97 | .220 | 445 |
| High vs Mellum Instruct | 373 | 40 | 59 | 70 | .0699 | 472 |
| High vs Mellum Thinking | 391 | 22 | 65 | 64 | .000004 | 478 |

For the original tests, the Basalt modes shared 490 passes, off-only 11, high-only 25 and neither 16 (exact p = .0288). Expanded paired differences separate the original-example successes from the additional correctness failures. The expanded MBPP-only exact p-value is .000256 (HumanEval p = 1). [All 108 paired comparisons by suite and test](../results/basalt-validation-20261219/paired-outcomes.csv) · [Exact discordant task IDs](../results/basalt-validation-20261219/paired-disagreements.csv)

### Generation latency and efficiency

All request durations include every attempt; model startup, tokenizer processing after request completion, grading and supervisor work are separate. The two Basalt arms generated 944,040 API-reported output tokens in 64.74 request minutes. The respective batches, including recording and independent retokenization overhead, took 16.18 and 48.73 minutes. The respective model-ready waits were 15.70 and 15.10 seconds. The official four-suite grading and controls took 320.1 seconds.

| Configuration | Native decode tok/s | Request minutes | API output tokens | Expanded correct/hour | Tokens/expanded correct |
| --- | ---: | ---: | ---: | ---: | ---: |
| **Basalt NVFP4 off** | **268.5** | **16.1** | **232,915** | **1,658** | **523** |
| Basalt NVFP4 high | 253.1 | 48.6 | 711,125 | 510 | 1,722 |
| Magnitude NVFP4 off | 50.0 | 81.5 | 222,688 | 322 | 510 |
| Magnitude NVFP4 high | 60.0 | 221.2 | 761,095 | 115 | 1,799 |
| Magnitude IQ3_XXS off | 70.8 | 49.8 | 181,691 | 529 | 414 |
| Magnitude IQ3_XXS high | 88.9 | 147.0 | 723,421 | 169 | 1,743 |
| Magnitude IQ3_S off | 72.2 | 52.2 | 192,936 | 485 | 457 |
| Magnitude IQ3_S high | 82.6 | 147.5 | 682,155 | 166 | 1,676 |
| Mellum Instruct | 191.6 | 13.7 | 151,676 | 1,891 | 351 |
| Mellum Thinking | 184.3 | 80.0 | 877,825 | 342 | 1,925 |

Basalt's off configuration used about one fifth of the Magnitude NVFP4 off request time and yielded eight more expanded successes. High Basalt took 22.0% of the historical Magnitude high request time, with ten fewer expanded passes. Mellum Instruct produced more expanded correct per hour than Basalt off by using substantially shorter answers, even though Basalt's pooled decode rate is higher. Speed and quality per token are therefore task- and configuration-dependent.

| Full Basalt configuration | Independent decode tok/s | Independent E2E tok/s | Median TTFT (s) | Median task (s) | P90 task (s) | P95 task (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Off | 269.7 | 240.5 | 0.185 | 1.14 | 2.44 | 3.19 |
| High | 253.2 | 243.3 | 0.205 | 3.35 | 8.44 | 14.19 |

High reasoning generated 3.05× as many API output tokens as off, while obtaining fewer expanded passes. Longer responses amortize TTFT and request overhead, explaining the similar external end-to-end rates. Both full configurations reported zero cached prompt tokens. The separately measured model loading and grading times are excluded from the rate figures.

### Reasoning expenditure and completion reliability

The Basalt channel breakdown is independently tokenized visible text. Historical high-mode counts come from the existing published retrospective estimates (coverage 542/542 for each high condition); earlier off-mode responses had no recorded separate reasoning channel. Total API tokens remain the denominator for cross-model efficiency.

| Condition | Reasoning tokens | Final-answer tokens | API total |
| --- | ---: | ---: | ---: |
| Basalt off, independently counted | 0 | 232,375 | 232,915 |
| Basalt high, independently counted | 342,484 | 367,553 | 711,125 |
| Magnitude NVFP4 high, historical estimate | 399,910 | 360,095 | 761,095 |
| Magnitude IQ3_XXS high, historical estimate | 350,605 | 371,716 | 723,421 |
| Magnitude IQ3_S high, historical estimate | 339,548 | 341,528 | 682,155 |
| Mellum Thinking, historical estimate | 784,970 | 89,545 | 877,825 |

The Basalt API reported 343,029 reasoning tokens in the high arm. The visible count differs by 545. Total API-minus-independent output counts were 540 (off) and 1,088 (high), with individual maximum absolute discrepancies of two and five tokens. All 1,084 independent text round-trip checks passed. The absence of emitted IDs and possible control-token accounting prevents equating these visible token counts with the exact internal token sequence.

| Completion | Basalt off | Basalt high |
| --- | ---: | ---: |
| Completed requests | 542 | 542 |
| Transport failures or request timeouts | 0 | 0 |
| Official evaluator timeout labels | 0 | 0 |
| Output-cap finishes | 2 | 0 |
| Capped answers failing expanded tests | 1 | 0 |
| Missing final answer / empty extraction | 0 / 0 | 0 / 0 |
| Failed original tests | 41 | 27 |
| Passed original, failed expanded | 56 | 102 |

One capped Basalt off response still passed expanded tests; the other failed. Both modes returned nonempty extracted candidates for every task. The historical Magnitude NVFP4 high configuration had five length finishes and five missing finals; Mellum Thinking had three of each. Magnitude NVFP4 off and Mellum Instruct each had one length finish and no missing final. The user-facing policy should continue to distinguish a cap finish from behaviorally incorrect code and check final outcomes. Zero explicit evaluator timeout labels do not rule out input-specific time-limit effects.

### Representative paired failures

- **Mbpp/118 (off only).** The problem calls for splitting by the literal space character. Off preserved empty fields, including runs of spaces. High added filtering and normalization, passing the original cases but failing expanded whitespace cases.
- **Mbpp/138 (high only).** Off treated one as an allowed power of two and accepted odd numbers. High accounted for the nonzero-exponent constraint, recovering both original and expanded correctness.
- **HumanEval/124 (shared expanded failure).** Both passed the original date-validation examples. Off accepted a year with only three digits; high used a regex whose end-of-line behavior also accepted a trailing newline. These are distinct missing boundary checks for the same task.

The examples show why high reasoning sometimes helps interpret a constraint and sometimes introduces an unsupported behavior. Causal explanations of internal reasoning remain unverified. The [paired discrepancy dataset](../results/basalt-validation-20261219/paired-disagreements.csv) contains the exact task-level outcomes for further study.

### Hardware utilization and power

| Full Basalt mode | Peak RAM (GiB) | Peak VRAM (MiB) | Time-weighted GPU % | Time-weighted CPU % | Approx. GPU W | Approx. GPU Wh |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Off | 45.37 | 11,445 | 96.1 | 71.2 | 167.7 | 45.0 |
| High | 46.28 | 11,550 | 97.4 | 70.9 | 172.6 | 139.9 |

The estimates weight per-request one-second sensor observations by request wall time. Short tasks with no within-request sample use the nearest captured observation; these cases are labeled in the numerical tables. GPU energy is approximate and excludes CPU, RAM, SSD, startup, and system energy. Speculation offered 230,273 and accepted 176,299 tokens in the off arm (76.6%) and offered 613,167 and accepted 462,847 in the high arm (75.5%); inferred rejected counts are 53,974 and 150,320. These reported native draft totals are distinct from independent visible output and may have phase-specific accounting limitations.

## Updated operating policy

Use the official Basalt-Ada NVFP4 pack with DFlash2 and reasoning disabled for the initial bounded Qwen coding request. Select other verified model/runtime combinations when their interfaces or task characteristics warrant them. For a useful but failing candidate, give one concrete diagnostic and retain the remaining assignment allowance. Reserve high reasoning for a targeted, justified alternative. This prioritizes the better expanded accuracy, nonempty completions and lower total work observed for Basalt off. Maintain independent acceptance and the existing production token ceilings.

| Retrospective off-first selection rule | High requests | Additional expanded passes | Combined expanded passes | Request minutes | Output tokens | Correct/hour |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Off only | 0 | 0 | 445 | 16.11 | 232,915 | 1,658 |
| Use high after an original-test failure | 41 | 17 | 462 (85.2%) | 28.16 | 396,105 | 984 |
| Use high after an expanded-test failure | 97 | 29 | 474 (87.5%) | 35.23 | 495,545 | 807 |

These replay estimates pair the saved unconditional high responses with the off outcomes by task ID. The first rule assumes the original-test failure is detectable, and the second has access to the full expanded-test verdict. Both exclude integration, switching, checking and feedback costs and use the benchmark's independent 16K caps. Production repair rates under a shared 8K allowance remain unmeasured. Maintain cloud supervisor responsibility for project architecture, expensive diagnosis, and integration. [Current development workflow](../workflows/game-development.md)

## Reproduction and limitations

The public archive contains numerical per-request and per-task results, exact paired outcomes, figures, tokenizer fingerprints, execution/grade environment evidence, code for independent timing/tokenization and the pinned evaluator bridge. The original frozen prompts can be regenerated bit-for-bit from the released EvalPlus datasets. The local archive retained both delivered and interrupted raw streams, separate reasoning/final channels, candidates, input/output timings, hardware records and grading controls. The 1,084 full Basalt responses and their graded candidates have verified hashes; the complete local evidence index covers 11,540 files. Raw reasoning text, prompt transcripts, generated candidate text and private filesystem paths remain in the local archive. [Reproduction guide](../scripts/basalt-validation/README.md) · [Archive integrity evidence](../results/basalt-validation-20261219/execution-summary.json)

The evidence covers one workstation, one frozen generation per task and two modes of the official Basalt pack. Prior runtime and model comparisons used different numerical representations, tokenizers, native renderers, drafters and stream modes. Differences in sampling trajectories and available API counters remain. The Magnitude repetition was shortened to a complete single new matched round at the operator's direction; the earlier archive was independently retokenized. The community preset is a separate native synthetic performance study. EvalPlus measures standalone function completion. Production development still requires task decomposition, tool integration, reliable behavioral acceptance and observed supervisor intervention costs. Correct/hour is a generation measure and excludes those costs. [Original quality pilot](basalt-freefall-20261219.md) · [Frozen EvalPlus methodology](../methodology/evalplus.json)
