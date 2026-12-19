# Independent Basalt-Ada throughput validation

December 19, 2026 · preliminary performance findings

**The original 252.8 tokens/s result is independently confirmed on this RTX 4070.** The saved original responses yield 252.3 visible tokens/s using a conservative client-duration proxy, compared with the original server counter of 252.8. A new externally timed, independently tokenized repeat of the same seven task contents yielded **257.3 tokens/s** across three Basalt DFlash2 rounds, versus 257.4 from the server. The same first round measured 260.7 for Basalt and 63.5 for Magnitude. Full 542-task EvalPlus grading and the vendor's community benchmark preset are pending in this preliminary release.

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

The widest gains are in predictable code and mathematical reasoning output. Creative prose sees a smaller gain from speculation. Long-context decode rates alone omit prefill: the independently measured end-to-end rate for the two longer-context cases was 11.7 tok/s for Basalt DFlash2, 11.2 without speculation, and 3.3 for Magnitude. The earlier pilot's long-context correctness limitations still apply until larger independent grading is complete.

### Speculation and resource measurements

| Original panel (primary) | Proposed | Accepted | Rejected | Acceptance | Peak VRAM (MiB) | Peak system RAM (GiB) | Approx. mean GPU W |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Magnitude DFlash2 | 18,395 | 9,932 | 8,463 | 54.0% | 11,692 | 35.14 | 81.1 |
| Basalt no draft | 0 | 0 | 0 | — | 11,468 | 44.07 | 154.5 |
| Basalt DFlash2 | 26,010 | 19,496 | 6,514 | 75.0% | 11,283 | 43.52 | 172.3 |

These speculative counts are the runtime's own telemetry, with rejected calculated as proposed minus accepted. Split reasoning phases may affect completeness of reported draft counters. They are distinct from emitted visible output. Approximate GPU-only energy for the first seven-request round was 2.60 Wh for Basalt DFlash2, 5.82 without drafting and 5.99 for Magnitude. These estimates use sampled request mean GPU watts times client duration, including the first cold Magnitude request. They exclude CPU, SSD and total-system power. The raw numerical dataset includes per-request RAM, GPU utilization, CPU, power, VRAM and whether a within-request or nearest sample was available.

## Configuration differences and scope

The official Basalt pack (`09bc931b1a7b8e2544fcc2b9d8c567f72e778fd4b4cbad0d7c21f7a74e3d07c0`) and Magnitude's original NVFP4 GGUF use different curated tensor representations, integrated drafters and vocabulary files. Both expose Qwen4's 248,320-token vocabulary size and Qwen4 pre-tokenizer, but the canonical vocabulary, merge and type hashes differ. Magnitude uses the GGUF's compatibility Jinja chat template (SHA-256 `fa5c7fb06ab489f810663114f507c0473460162d89721c3b6b85081a1b65da4f`). The official Basalt pack uses its native Qwen4 encoder (source SHA-256 `23472038a0a350f80821e792daffb69695a9558bed0c55d731a947b88a193375`). These are configuration-level comparisons, including model, encoder and runtime effects.

Sampling remained temperature 1.0, top-p .95, top-k 20, min-p 0, presence penalty 0, repetition penalty 1 and seed 424242 except the fixed creative and structured probes at temperature zero. The seven-task panel kept its earlier low or maximum reasoning requests and original output caps. Both Basalt arms differ only in requested speculation and resultant load/allocation behavior; the sampled answers can differ. The user authorized the full Basalt EvalPlus comparison, which will use the original hashed 542-task prompt set and separate disabled and high reasoning runs with the frozen 16,384-token maximum output allowance.

This report establishes independent performance evidence. New correctness scores, paired task-level disagreements, quality per generation hour, full-suite failure classifications and the official community preset are reserved for the subsequent complete result. [Original quality pilot](basalt-freefall-20261219.md) · [Frozen EvalPlus methodology](../methodology/evalplus.json)
