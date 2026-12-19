# Basalt-Ada and Freefall on an RTX 4070

December 19, 2026 · exploratory paired runtime and desktop-assistance pilot

The official Basalt NVFP4 pack completed a seven-request coding, reasoning and structured-output panel in **58.44 seconds** versus **236.80 seconds** for Magnitude's Qwen4 NVFP4, a 4.05× reduction in summed request time. Server-reported pooled decode throughput was 252.8 versus 56.1 tokens/s. Both configurations passed the same two of four expanded EvalPlus tests and five of eight independently checked Freefall desktop tasks. Basalt used more CPU time, host RAM and instantaneous GPU power. The different model packs, small sample sizes and native timing definitions limit causal conclusions. Independent client-side token-count validation and a larger quality comparison would be additional experiments.

[Numerical dataset and summary](../results/basalt-freefall-20261219) · [Offline analysis and reproduction notes](../scripts/basalt-freefall/README.md)

The [independent throughput follow-up](basalt-validation-20261219.md) subsequently confirmed the decode rate using fresh externally timed requests and separate retokenization of the original archive.

## Environment and configurations

All generations ran locally on Windows 11 (build 26300), Intel Core i7-13700F (16 cores, 24 threads), 64 GiB RAM, and GeForce RTX 4070 (12,282 MiB VRAM, 200 W power limit, driver 610.88, CUDA driver API 13.3). Basalt-Ada v0.9.0-ada.1 (`d3fd97d131f05c6012ad471b766792d6261cb509`) used the native Windows SM 8.9 build, verified by its device self-test. Magnitude 0.3.25 and Ollama 0.40.21 were the comparison runtimes. Freefall v0.3.0 source revision was `8fc22dd0255aebf05d1aa777dd2920ebdcdd472a`.

| Configuration | Pack and memory placement | Drafter |
| --- | --- | --- |
| Magnitude | Qwen4-35B-A3B NVFP4 GGUF, vendor deployment | DFlash2 BF16, block 8 or off |
| Basalt repaired | Adapted same GGUF expert bytes and global weight scales, 45,055,851,954 B, RAM PLE | Off |
| Basalt official | Qwen4-35B-A3B NVFP4 Basalt pack, 34,384,266,513 B, RAM or direct SSD PLE | DFlash2, MTP (8) or off |
| Ollama | Bonsai-27B Q1_0, bundled vision projector | Runtime default |

The official pack is from `jesdga/Qwen4-35B-A3B-Basalt` revision `e986e975935d96b01f491dd9f9bf4ca9dce112d5`, SHA-256 `09bc931b1a7b8e2544fcc2b9d8c567f72e778fd4b4cbad0d7c21f7a74e3d07c0`. Its dense int8/FP8 HC/IQ4_NL PLE components and integrated DFlash2, MTP and vision differ from the Magnitude GGUF (revision `6205f4e2717c518d64219e7e67013b1553b12290`). We ran Basalt at a 32,768-token context, int8 KV, GPU 0 and a 768 MiB VRAM reserve. The official pack was the primary performance arm. [Basalt-Ada release](https://github.com/KurrynDev13/Basalt-Ada/releases/tag/v0.9.0-ada.1) · [Official pack](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt/tree/e986e975935d96b01f491dd9f9bf4ca9dce112d5) · [Precision architecture](https://github.com/KurrynDev13/Basalt-Ada/blob/v0.9.0-ada.1/docs/precision/qwen4-35b-a3b.md) · [Freefall release](https://github.com/walidboulanouar/freefall/releases/tag/v0.3.0)

The generic GGUF converter omitted 240 matrix scale and input-scale tensors and its resulting pack failed allocation/verification. An independent adapter restored 30,720 exact FP32 weight-scale entries across 10,240 expert payloads. It verified every expert byte and 11 other sections unchanged. Basalt's NVFP4 path does not use the original input activation scales, and auxiliary tensor formats differ, so even this repaired comparison does not establish numerical equivalence. It ran successfully without a drafter. [Adapter](../scripts/basalt-freefall/repack_nvfp4.py) · [Scale verification](../results/basalt-freefall-20261219/additional-checks.json)

## Inference performance

Two fixed 192-token probes requested long structured records and descriptive prose, respectively, with thinking off and temperature zero. Each arm produced 384 output tokens. Other inference tasks used temperature 1, top-p .95, top-k 20, min-p 0, presence penalty 0, repetition penalty 1 and seed 424242. The two structured tasks requested low reasoning, four public coding tasks and the factory problem requested maximum reasoning (`xhigh`), with caps of 1,024, 4,096 and 6,144 output tokens respectively. Context and vision tasks disabled thinking. The API was streamed; client TTFT measures the first nonempty content/reasoning delta and client wall time runs until the request ends. Native throughput pools each engine's reported token counts and native milliseconds. Neither metric counts SSE chunks as tokens. Speculation counters are engine-reported; split reasoning phases may undercount Basalt's offered and accepted drafts. There was one request per task in an arm, apart from the explicitly identified repeats.

| Fixed probes | Structured tok/s | Prose tok/s | Pooled decode tok/s | Client seconds | Draft acceptance |
| --- | ---: | ---: | ---: | ---: | ---: |
| Magnitude DFlash2 | 63.4 | 34.0 | 44.5 | 10.57 | 40.0% |
| Magnitude no draft | 25.6 | 19.7 | 22.4 | 24.43 | — |
| Basalt repaired, RAM, no draft | 103.0 | 104.9 | 103.9 | 4.64 | — |
| Basalt official, RAM, no draft | 106.5 | 107.4 | 107.0 | 4.63 | — |
| Basalt official, RAM, DFlash2 | 258.1 | 138.7 | 180.5 | 2.89 | 70.0% |
| Basalt official, RAM, MTP | 259.9 | 150.9 | 191.0 | 3.08 | 75.7% |
| Basalt official, SSD, DFlash2 | 249.0 | 138.1 | 177.7 | 2.89 | 67.3% |
| Basalt official, RAM, DFlash2 repeat | 249.8 | 132.5 | 173.2 | 2.94 | 68.4% |

MTP's pooled decode was fastest on these two probes. DFlash2 gave the shortest complete request time and was used on the seven-task panel. The initial no-draft Magnitude run included a 6.54-second cold first-token delay. The short probes are sensitive to scheduling and startup effects.

| Seven matched requests | Completion tokens | Pooled decode tok/s | Pooled prefill tok/s | Median client TTFT (s) | Client seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| Magnitude DFlash2 | 12,844 | 56.1 | 212 | 1.18 | 236.80 |
| Basalt official RAM DFlash2 | 14,337 | 252.8 | 988 | 0.25 | 58.44 |

All 52 requests across 21 arm/set summaries returned a finish reason. Sixteen length finishes were the intentionally fixed-size probes. Raw text is retained privately; token usage and native timings in the public CSV are the values emitted by the servers. Independent tokenization of every returned response was outside this pilot.

### Correctness

Ten extracted Python solutions were graded with the existing hash-pinned EvalPlus Linux Docker environment. Canonical references succeeded and intentional-error controls failed both test suites. The original and expanded test outcomes are distinct.

| Public task ID | Magnitude | Basalt official | Basalt repaired |
| --- | --- | --- | --- |
| HumanEval/0 | Base + expanded | Base + expanded | Base + expanded |
| HumanEval/124 | Base only | Base only | — |
| Mbpp/2 | Base + expanded | Base + expanded | Base + expanded |
| Mbpp/448 | Base only | Fail | — |
| **Base** | **4/4** | **3/4** | **2/2** |
| **Expanded** | **2/4** | **2/4** | **2/2** |

The two complete panels have the same expanded passes. The repaired subset includes only two easier tasks. The exact-JSON structured inventory case passed in both complete panels. The factual JSON task passed in Magnitude and failed in Basalt on a stable hydrogen isotope count. Both mathematical responses failed the full independent rubric. The exact backward-induction oracle gave the following expected costs per unit.

| Policy | Cost |
| --- | ---: |
| No test, ship | $10.00 |
| Test A only | $7.40 |
| Test B only | $7.40 |
| Adaptive A-first | $6.77 |
| Adaptive B-first | **$6.14** |

Run B first, ship after B−, test A after B+, and repair only B+A+. This saves $38,600 per 10,000 units against shipping all and $12,600 against either single-test strategy. Magnitude found the optimal decision structure and overall cost yet erred on single-test and A-first calculations. Basalt found the correct single-test tie and A-first cost but used the wrong A test fee in its B-first total. [Exact rational oracle](../scripts/basalt-freefall/factory_oracle.py) · [Oracle output](../results/basalt-freefall-20261219/factory-oracle.json)

### Context and resources

| Target context | Actual prompt tokens | Magnitude prefill tok/s | Basalt prefill tok/s | Magnitude TTFT (s) | Basalt TTFT (s) | Correct M / B |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 4K | 3,817 | 1,838 | 6,173 | 2.22 | 0.64 | Yes / Yes |
| 8K | 7,758 | 2,645 | 6,608 | 3.07 | 1.20 | Yes / Yes |
| 16K | 15,640 | 2,003 | 6,684 | 7.88 | 2.38 | No / No |
| 32K | 31,185 | 2,148 | 6,093 | 14.65 | 5.17 | No / No |

An exact repeat of the 31,185-token Basalt input reused 31,180 cached tokens. TTFT fell from 5.17 to 0.038 seconds and wall time from 5.44 to 0.21 seconds. The answer remained incorrect. Direct SSD PLE achieved 5,862 prefill tok/s and 5.83 s TTFT on the same long input, again with an incorrect answer. A hybrid KV configuration was planned but did not undergo live quality or performance testing.

| Seven-task arm | Peak GPU (MiB) | Peak RAM (GiB) | Median GPU (%) | Median CPU (%) | Mean GPU (W) | Approx. GPU energy (Wh) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Magnitude DFlash2 | 11,412 | 32.14 | 82 | 10.7 | 83.3 | 5.5 |
| Basalt official RAM DFlash2 | 11,199 | 41.81 | 98 | 75.4 | 173.4 | 2.8 |

The sensors sampled whole-workstation CPU, RAM and NVIDIA GPU statistics every two seconds. Energy is mean GPU watts times summed client duration. It excludes startup, CPU, SSD and other system power. Direct SSD PLE reduced peak host RAM to 31.16 GiB from approximately 41.75 GiB on short paired probes, at nearly the same request time.

## Practical Freefall Windows pilot

The native Freefall client used explicit loopback providers and private per-application Background capture. The fixtures were synthetic. Independent UI Automation, saved-state or local submission checks determined success, including runs where the model claimed to finish incorrectly. Each of the eight task types below was attempted with each Qwen configuration.

| Task | Magnitude correct / elapsed (s) | Basalt correct / elapsed (s) |
| --- | ---: | ---: |
| Notes | Yes / 19.10 | Yes / 4.68 |
| File organization | Yes / 11.56 | Yes / 5.47 |
| Spreadsheet | No / 9.06 | No / 7.36 |
| Form | Yes / 9.04 | Yes / 8.52 |
| Edit/correct/validate | No / 11.95 | No / 7.48 |
| Speech-to-note | Yes / 7.08 | Yes / 4.10 |
| Native Calculator | No / 26.53 | No / 3.54 |
| Browser mock form | Yes / 19.00 | Yes / 9.06 |
| **Correct** | **5/8** | **5/8** |

| Matched desktop arm | Client seconds | Positive / total acknowledgments | Peak RAM (GiB) | Peak GPU (MiB) |
| --- | ---: | ---: | ---: | ---: |
| Magnitude | 105.33 | 42/44 | 34.57 | 11,243 |
| Basalt | 43.69 | 33/33 | 43.48 | 11,369 |
| Ollama Bonsai, separate two-task comparison | 36.33 | 11/11 | 25.68 | 10,579 |

The acknowledgment count includes non-mutating commands. Both Qwen configurations made incorrect append/replacement decisions and produced the wrong Calculator display. Magnitude's retry and Excel trial also failed. The isolated Notepad attempt was safely blocked by focus validation; Explorer's ambiguous target selection was refused before capture. These supplemental investigations are kept separate from the matched eight-task denominator. Bonsai completed one of two desktop tasks. All three tested vision configurations identified the two counterfactual color arrangements semantically and failed both strict JSON checks (Markdown fences). The synthetic 4.555-second speech file was transcribed exactly after normalization by the local Whisper adapter in 0.472 seconds, then both Qwen systems acted on that text. The Freefall stdio MCP handshake exposed nine tools without a desktop attached.

Loopback-only connections were observed for the sampled Freefall processes. The checks were limited in scope, and there was no whole-machine packet audit. Windows headless Drive mode was unavailable, cross-application autonomy and live microphone use were untested, and some Magnitude desktop measurements overlapped download/conversion work. [Freefall Windows client](https://github.com/walidboulanouar/freefall/blob/v0.3.0/clients/windows/README.md) · [Security design](https://github.com/walidboulanouar/freefall/blob/v0.3.0/SECURITY.md)

## Operating policy and limitations

Prefer the official Basalt-Ada pack with DFlash2 for compatible local Qwen workloads, with independent acceptance before integrating a result. A direct tool or supervisor remains appropriate for deterministic calculations, high-impact actions and expensive diagnosis. Keep Magnitude and Ollama for supported models, historical comparisons and tasks whose verified tools require them. Use bounded context, inspect actual final effects, permit a focused repair when useful, and escalate promptly on unchanged failures or absent progress. The current evidence supports adopting a faster local runtime for eligible tasks, with coding acceptance and intervention rates still to be measured on larger production samples. [Current workflow](../workflows/game-development.md)

The runtime comparison is between complete configurations on one workstation. Model pack, quantization, template and speculation differences can influence both speed and correctness. Timings are server-native plus client request duration, not independently counted emitted token IDs. The panel had a small, selected task mix and mostly single measurements. Conclusions about general programming accuracy, arbitrary context retrieval, or autonomous desktop reliability require larger repeated trials. This public release contains only allowlisted numeric/categorical results and synthetic oracle/analysis code. Original measurements and raw responses remain in the private archive.
