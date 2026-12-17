# Qwen4-35B-A3B NVFP4 on a 12 GB RTX 4070

**December 16, 2026 · Magnitude, Ollama and direct llama.cpp**

**Keep Magnitude 0.3.25 for this setup.** It finished eight coding requests in 113.52 seconds. Ollama's API took 132.06 seconds and passed one additional expanded test. The fastest configuration finished in 108.84 seconds, but required launching Ollama's bundled llama.cpp server directly with a custom expert cache and pinned host memory. Its 4.69-second lead over Magnitude came with higher CPU use and GPU power draw.

The recommendation applies to this checkpoint and workstation. The experiment measured single-turn Python generation. It did not test coding agents, tool calls or the need for human corrections.

## What finished fastest?

[Download the 48 task results](../results/nvfp4-runtime-20261216/task-results.csv) · [Upstream cache documentation for the tested revision](https://github.com/ggml-org/llama.cpp/blob/59b716523/docs/moe-cache.md)

| Configuration | Decode tok/s | Prompt tok/s | Median first output (s) | Output tokens | Total time (s) | Expanded passes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Magnitude 0.3.25 + DFlash2, archived | 53.29 | 130.72 | 0.995 | 5,595 | 113.52 | 6/8 |
| Ollama 0.40.21 API | 49.06 | **222.35** | **0.580** | 6,238 | 132.06 | 7/8 |
| Direct, CPU experts | 41.97 | 137.01 | 0.930 | 6,819 | 170.16 | 6/8 |
| Direct, expert cache | 53.15 | 176.02 | 0.752 | 5,581 | 111.07 | 7/8 |
| Direct, cache + pinned host memory | 54.31 | 176.87 | 0.764 | 5,581 | **108.84** | 7/8 |
| Direct, cache + DFlash2 | **59.11** | 166.45 | 0.829 | 6,624 | 118.59 | 6/8 |

Every response completed normally and passed its original tests. Total time sums the eight warmed requests. It excludes loading, warmup, tuning and grading. Magnitude supplied native first-token timing. The new runs measured the first nonempty streamed fragment, including reasoning. These timing boundaries differ.

### Where the speed came from

- **Expert caching** raised direct decode throughput by **26.6%** with drafting off. It improved the decode rate on every task. The cached run also emitted 1,238 fewer tokens, which explains part of the 59.09 seconds saved. On two prompts capped at 160 tokens each, rates rose from 41.51 to 51.10 tok/s. Static placement with 28 expert layers on CPU and 12 on GPU reached 50.16 tok/s on those probes. Simply putting some experts in VRAM may explain much of the gain.
- **Pinning host memory** added **2.2%** to the cached rate and saved 2.23 seconds. Both runs produced identical text on all eight requests. Time to server readiness rose from 3.39 to 7.28 seconds on these starts. Windows file caches were left intact.
- **DFlash2** raised the mapped cache's decode rate by **11.2%** but generated 1,043 extra tokens and took 7.52 seconds longer. The runner accepted 4,096 of 17,640 proposals (23.22%). Magnitude recorded 4,038 of 7,281 (55.46%). Implementations and accounting can differ. We have no paired Magnitude run with drafting disabled. Two short direct draft trials with the same acceptance counts measured 47.49 and 61.53 tok/s, so a single launch gives a fragile speed ranking.

## What the expanded tests caught

| Task | Configurations that missed it | Example |
| --- | --- | --- |
| Mbpp/7 | Magnitude, Ollama | Splitting on whitespace kept a period attached to a word. |
| Mbpp/170 | All except Ollama | The reference sums an empty slice for reversed indices. Some responses raised errors and others swapped the endpoints. |
| Mbpp/637 | Direct CPU experts, direct cache + DFlash2 | Added type checks rejected Boolean inputs that the reference compares directly. |

Ollama and the direct mapped cache both scored 7/8 and missed different tasks. Each task moves this score by 12.5 percentage points. The parent panel was selected for earlier joint successes, and sampling can vary between engines. These results give little evidence for a general accuracy ranking.

## Resource use during scored requests

| Configuration | Peak VRAM (MiB) | Peak system RAM (GiB) | Median CPU | Median GPU | Mean GPU power | Drive reads (MiB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Magnitude, archived | 11,513 | 36.39 | 14.5% | 81.5% | 83.1 W | Unavailable |
| Ollama API | 11,269 | 41.42 | 53.8% | 52.0% | 96.7 W | 12.3 |
| Direct, CPU experts | 4,977 | 43.53 | 36.9% | 42.0% | 83.5 W | 23.0 |
| Direct, expert cache | 10,663 | 44.59 | 38.2% | 70.0% | 111.3 W | 25.0 |
| Direct, cache + pinned | 10,258 | 41.07 | 38.4% | 72.0% | 112.5 W | 115.8 |
| Direct, cache + DFlash2 | 11,684 | 45.93 | 39.8% | 65.0% | 113.7 W | 122.1 |

These are workstation-wide samples. The historical run had 26 observations, compared with 215–336 for each new configuration. GPU watts exclude the CPU and other system components. The SSD counter includes unrelated applications. Magnitude logged zero bytes on its expert SSD path, but the archive lacks a comparable physical drive counter.

## How to interpret or repeat the comparison

**System and weights.** Windows 11, i7-13700F, 64 GB DDR5-6000, RTX 4070 12 GB, driver 610.88 and Samsung 9100 PRO. All runs used [Qwen4-35B-A3B NVFP4](https://huggingface.co/magnitudedev/Qwen4-35B-A3B-GGUF/tree/6205f4e2717c518d64219e7e67013b1553b12290). We reused the eight corresponding measurements from the DDR5-6000 rollback archive because the installed Magnitude version, model and drafter matched. That baseline was measured on a different day, with other tasks between selected requests.

**Compatibility.** The original split GGUF imported into an isolated Ollama library, but inference failed on the BF16 normalization vector `output_hc_norm.weight`. All five new runs used a separate copy with 223 one-dimensional BF16 tensors expanded exactly to FP32. Reversing the change reproduced the original SHA-256. All 120 NVFP4 expert tensors stayed byte-identical. The Q8_0 n-gram table used the original second shard with lazy reads. The direct draft also needed the matching target tokenizer metadata and lossless expansion of 32 auxiliary tensors. These changes preserve weight values while allowing different kernels.

**Runtime settings.** Ollama used its Qwen4 renderer and parser, mapped loading, automatic placement, 12 CPU threads and batch size 512. The four direct configurations used the same signed llama.cpp 1.1.0-dev executable at commit `59b716523`, eight threads, batch size 2,048, microbatch 512 and Flash Attention. Windows Application Control blocked the [standalone b13368 build](https://github.com/ggml-org/llama.cpp/releases/tag/b13368). The newer in-graph cache and pipelined SSD reads remain untested.

| CSV configuration | Runtime or flags |
| --- | --- |
| `magnitude` | Magnitude 0.3.25 with the BF16 DFlash2 drafter, block size 8 |
| `ollama` | Ollama API with High reasoning and drafting disabled |
| `host` | Direct with `-ngl all --fit off --cpu-moe -lm auto --moe-cache-mib 0` |
| `cache` | Same as host with `--moe-cache-mib 5632 --moe-cache-cpu-share 0.8` |
| `pinned` | Same as cache with `-lm none` replacing `-lm auto` |
| `draft` | Same as cache plus `--spec-type draft-dflash2 --spec-draft-model <compatible-draft.gguf> --spec-draft-n-max 7` |

The [revision-matched tuner](https://github.com/ggml-org/llama.cpp/blob/59b716523/scripts/moe-cache-tune.py) tested 1,792 and 5,184 MiB with CPU shares of 0, 0.5 and 0.95 with shorter generation limits. It suggested 5,632 MiB and 0.8, predicting 60.2 tok/s. The measured mapped run reached 53.15 tok/s with 84.68% expert hits for microbatches up to eight, including warmup and probes.

**Protocol.** Take positions 2, 5, 8, 11, 14, 17, 20 and 23 from the frozen 24-task control panel, in order. Use one request at a time, High reasoning, context 32,768, maximum output 16,384, seed 424242, temperature 1, top-p 0.95, top-k 20, min-p 0, presence penalty 0 and repetition penalty 1. Each new run began with HumanEval/66 capped at 32 tokens and two 160-token probes, HumanEval/118 and Mbpp/168. The five new runs had identical rendered prompts and 1,028 scored input tokens each. Magnitude matched every prompt count. Its internal rendered text was unavailable.

**Grading and calculations.** The offline Linux grader used EvalPlus revision `26d6d00bb1fd0fa37f39c99d5290da67891d1c5e` with positive and negative controls. Expanded success requires passing both suites. Group CSV rows by configuration. Divide summed output tokens by summed decode seconds, sum wall seconds, and count expanded passes. Blank draft fields indicate disabled drafting. The CSV contains timings and grades only. Raw responses, reasoning traces and model files stay local.
