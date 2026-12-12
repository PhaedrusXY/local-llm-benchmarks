# What failed on the paired run

On the expanded EvalPlus tests, **94 of 542 tasks defeated both models**. IQ3 failed 128 tasks in total and NVFP4 succeeded on 34 of them. NVFP4 failed 123 tasks and IQ3 succeeded on 29 of them. Only an independent acceptance test could tell the operator which result to keep on those 63 split decisions. Each configuration produced one fresh candidate per task under a single seed. These observations describe the installed configurations and this draw. Their shared preconversion checkpoint was unverified. [Official local IQ3 results](../results/paired-20261211/raw/iq3) · [Official local NVFP4 results](../results/paired-20261211/raw/nvfp4)

## What ordinary tests missed

Both candidates passed the original tests on **71 of the 94 shared expanded failures** (9 HumanEval, 62 MBPP). For a separate measure of how their failures overlapped, we compared the first reported failing input at each model's earliest failing stage, checking base before extra. On 71/94 tasks both failed at the same stage on the same serialized input. Nine showed different inputs at the same stage, nine failed at different stages and five lacked a reported input for at least one candidate. Equal inputs identify a useful test case. They cannot establish identical causes. [Frozen task IDs and releases](../methodology/evalplus.json)

| Task | Observed failure in the frozen code |
| --- | --- |
| HumanEval/124, both failed | Both date validators checked numerical ranges but accepted a three-digit year. The reference enforces field widths. Both passed the original tests. |
| MBPP/16, both failed | Both implementations searched for a lowercase substring surrounding an underscore. A mixed-case string containing such a substring failed because the reference validates the whole input. |
| HumanEval/65, only NVFP4 passed | IQ3 reduced the shift modulo the digit count before checking for an oversized shift, making the required reversal branch unreachable. NVFP4 checked the original shift first. |
| MBPP/9, only NVFP4 passed | IQ3 returned zero for a string whose shortest positive period is its full length. NVFP4 returned that length. |
| HumanEval/88, only IQ3 passed | NVFP4 sorted first and selected the direction using the sorted endpoints. The rule depends on the endpoints of the original array. Expanded tests exposed the difference. |
| MBPP/137, only IQ3 passed | With a nonempty all-zero array, NVFP4 returned zero for the zero-to-nonzero ratio. IQ3 returned infinity, matching the grader's required result. |

These examples were chosen to illustrate distinguishable mechanisms. The dates, rotations, ordering and numeric conventions can be checked directly against the archived submissions and official outcomes. Their frequency across the remaining tasks is unknown. [IQ3 submissions](../submissions/qwen4-iq3-20261211) · [NVFP4 submissions](../submissions/qwen4-nvfp4-20261211)

## Failure classifications

| Primary outcome on a failed expanded task | IQ3 | NVFP4 |
| --- | ---: | ---: |
| Empty after output-budget exhaustion | 7 | 2 |
| Failed during definition, lookup or import in diagnostic replay | 1 | 2 |
| Raised an exception on the recorded failing call | 51 | 53 |
| Returned on the recorded failing input, consistent with an incorrect result | 67 | 65 |
| Exceeded the separate diagnostic replay limit, mechanism unresolved | 2 | 1 |
| **Total expanded failures** | **128** | **123** |

The local scorer returned an official record for every submission, with zero task-level `timeout` labels and zero infrastructure failures. All nonempty candidate files parsed as Python during the static screen. For a nonempty official failure, a separate offline replay loaded the frozen program and called the entry point on the first reported failing input with a 12-second diagnostic budget. The three replay timeouts were IQ3 HumanEval/163 and MBPP/765, and NVFP4 MBPP/781. Individual checks can time out inside EvalPlus and surface as generic failures. A supplementary timeout has no effect on the official score. [IQ3 diagnostic labels](../results/paired-20261211/diagnostics/iq3) · [NVFP4 diagnostic labels](../results/paired-20261211/diagnostics/nvfp4)

## Where the output budget went

IQ3 exhausted its 16,384-token allowance seven times (1.3% of 542 requests), using 114,688 tokens and 22.3 minutes on those attempts (15.7% of its tokens and 14.3% of its request time). NVFP4 exhausted it twice (0.4%), using 32,768 tokens and 7.5 minutes (4.4% of tokens and 3.5% of time). All nine attempts ended before any final code. An output-budget failure occurs during generation. An execution timeout occurs later under the grader.

| IQ3 capped tasks | NVFP4 result at the identical cap |
| --- | --- |
| MBPP/84, /260, /293 | Passed expanded tests, using 15,188, 9,755 and 5,896 tokens respectively. |
| MBPP/430 and /742 | Also exhausted the cap. Each model used 32,768 tokens across the two tasks and delivered no code on either. |
| MBPP/590 and /603 | Returned final text after 15,775 and 5,102 tokens respectively. Both submissions failed. The first used a different output shape from the example. The second missed the required entry point. |

The shared capped responses on MBPP/430 explored competing formulas for a parabola's directrix. On MBPP/742 they dwelt on numeric precision in a tetrahedron-area calculation. Repeated eight-word windows accounted for just 1.0% and 1.5% on /430, and 0.9% and 2.1% on /742 (IQ3 and NVFP4 respectively). By comparison, /84 showed repeated sequence calculations in both responses (24.3% and 18.0%) and NVFP4 still passed. A repetition threshold would need separate validation as a stop or escalation signal. The percentages count duplicate positions after the first occurrence in sliding eight-word windows of lowercased alphanumeric word fragments from the archived reasoning field. Qualitative descriptions characterize visible behavior and cannot identify the cause of a particular generation. [IQ3 truncation case notes](iq3-truncations.md)

## When code extraction changes the diagnosis

A nonempty extraction can still omit the required callable. Across 542 submissions per model, the expected module-level function name or alias was present in **535 IQ3** and **538 NVFP4** submissions. IQ3's seven missing entries were its empty capped answers. NVFP4 had two empty capped answers and two imports-only extractions, MBPP/274 and /603. In both imports-only cases the original final text used a differently spelled function name. IQ3 passed none of these four tasks. Checking for an exact `def` line would also reject working aliases in IQ3's MBPP/614 and NVFP4's MBPP/126. A named entry point alone says little about its output.

On MBPP/65, **both original final texts contained a flattening helper**. Both frozen submissions raised a name error in the independent replay. In both frozen submissions, the entry point retained the call and the helper definition was absent. Individual examples of the same extraction problem include IQ3's HumanEval/39 and NVFP4's HumanEval/160. These scored failures are real for the submitted artifact. They do not establish how the unsubmitted text would have scored. No answer was repaired or substituted in this analysis. To audit extraction locally, compare `final.txt` with `candidate.py` under the model's corresponding scored task folder. The public export contains the exact solution text the scorer saw. [Frozen submissions](../submissions)

## Hardware evidence

Local generation used a 12 GB RTX 4070, Core i7-13700F and 64 GB system RAM, with Magnitude 0.3.25 and the shared DFlash2 BF16 drafter. The run archived per-request engine counters. The sums below cover 542 requests per configuration and exclude warm-up, model loading and grading.

| Measured engine counter | IQ3 | NVFP4 |
| --- | ---: | ---: |
| Prompt processing, summed seconds | 544.9 | 484.1 |
| Decoding, summed seconds | 8,744.9 | 12,290.5 |
| Decoded tokens per decode second, weighted | 83.5 | 60.0 |
| Draft tokens accepted / proposed | 541,061 / 1,031,338 (52.5%) | 524,787 / 950,787 (55.2%) |

NVFP4 accepted a slightly larger fraction of the drafter's proposals and still decoded more slowly. The archive has no synchronized GPU or CPU utilization samples, measured peak GPU/host memory, board or system power measurements, or integrated energy. It cannot support utilization percentages, watt-hours, energy per correct answer or an attribution of the speed difference to one device bottleneck. Magnitude's placement estimates and Docker's 6 GiB grading limit describe different quantities. The configuration catalogs record the GPU driver and hardware. To reproduce engine totals from the preserved local run, sum the `prompt_ms`, `predicted_ms`, `predicted_n`, `draft_n_accepted` and `draft_n` fields in the scored `result.json` records' `server_timings` objects. [IQ3 configuration](../configurations/qwen4-iq3-20261211.json) · [NVFP4 configuration](../configurations/qwen4-nvfp4-20261211.json)
