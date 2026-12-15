# Qwen4 High versus Off reasoning on full EvalPlus

The December 15 follow-up generated 1,626 new first attempts on the full 542-task suite. It pairs them with the three existing Qwen High arms and the existing Mellum2.1 Instruct arm. Expanded passes require passing both the original and additional tests.

## Seven configurations

| Configuration | HumanEval original / expanded | MBPP original / expanded | Original | Expanded | Request time |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mellum2.1 Instruct | 153 / 151 of 164 | 326 / 281 of 378 | 479/542 (88.4%) | 432/542 (79.7%) | 13m 43s |
| NVFP4 Off | 153 / 147 of 164 | 338 / 290 of 378 | 491/542 (90.6%) | 437/542 (80.6%) | 1h 21m 30s |
| NVFP4 High | 160 / 150 of 164 | 355 / 273 of 378 | 515/542 (95.0%) | 423/542 (78.0%) | 3h 41m 9s |
| IQ3_XXS Off | 155 / 149 of 164 | 333 / 290 of 378 | 488/542 (90.0%) | 439/542 (81.0%) | 49m 46s |
| IQ3_XXS High | 158 / 147 of 164 | 353 / 268 of 378 | 511/542 (94.3%) | 415/542 (76.6%) | 2h 26m 58s |
| IQ3_S Off | 152 / 146 of 164 | 330 / 276 of 378 | 482/542 (88.9%) | 422/542 (77.9%) | 52m 10s |
| IQ3_S High | 158 / 148 of 164 | 352 / 259 of 378 | 510/542 (94.1%) | 407/542 (75.1%) | 2h 27m 29s |

| Configuration | Total generated | Mean / median tokens | Decode / end-to-end tok/s | Median / P90 / P95 seconds | Expanded passes/hour | Seconds/pass | Caps / empty finals / empty extracts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mellum2.1 Instruct | 151,676 | 280 / 170 | 191.6 / 184.4 | 0.9 / 1.9 / 2.5 | 1890.6 | 1.9 | 1 / 0 / 0 |
| NVFP4 Off | 222,688 | 411 / 266 | 50.0 / 45.5 | 6.1 / 12.4 / 17.6 | 321.7 | 11.2 | 1 / 0 / 0 |
| NVFP4 High | 761,095 | 1404 / 902 | 60.0 / 57.4 | 16.2 / 39.7 / 69.9 | 114.8 | 31.4 | 5 / 5 / 0 |
| IQ3_XXS Off | 181,691 | 335 / 258 | 70.8 / 60.9 | 4.3 / 8.8 / 10.9 | 529.3 | 6.8 | 1 / 0 / 0 |
| IQ3_XXS High | 723,421 | 1335 / 902 | 88.9 / 82.0 | 11.1 / 24.4 / 44.1 | 169.4 | 21.2 | 4 / 4 / 0 |
| IQ3_S Off | 192,936 | 356 / 257 | 72.2 / 61.6 | 4.2 / 9.1 / 11.7 | 485.3 | 7.4 | 1 / 0 / 0 |
| IQ3_S High | 682,155 | 1259 / 856 | 82.6 / 77.1 | 11.4 / 24.3 / 44.7 | 165.6 | 21.7 | 4 / 4 / 0 |

Request time sums generation durations including failed solutions. Rates exclude grading, model switching, warm-ups and supervision. Decode rates use server token counts and decode durations. Tokenizers differ across the Qwen and Mellum families.

![Accuracy against measured request time](../figures/qwen-reasoning-off-20261215/accuracy-time.png)

## Paired effects within Qwen4

| Quantization | Both pass | Neither | High only | Off only | High minus Off | Changed | Extra tokens | Extra time | Seconds per net gain | Paired 95% CI | Exact p / Holm p |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| NVFP4 | 384 | 66 | 39 | 53 | -14 (-2.58 pp) | 17.0% | +538,407 | 2h 19m 39s | — | [-5.90, +0.92] pp | 0.175 / 0.343 |
| IQ3_XXS | 379 | 67 | 36 | 60 | -24 (-4.43 pp) | 17.7% | +541,730 | 1h 37m 12s | — | [-7.93, -0.92] pp | 0.0184 / 0.0553 |
| IQ3_S | 362 | 75 | 45 | 60 | -15 (-2.77 pp) | 19.4% | +489,219 | 1h 35m 18s | — | [-6.46, +0.92] pp | 0.172 / 0.343 |

Confidence intervals are percentile intervals from 10,000 paired task bootstraps stratified by suite. McNemar tests are exact and two-sided. Holm adjustment covers the three primary Qwen comparisons.

![Expanded-test gains and losses with High reasoning](../figures/qwen-reasoning-off-20261215/paired-changes.png)

| Quantization | Dec 11 to Dec 15 High changes | High vs Off changes |
| --- | ---: | ---: |
| NVFP4 | 58/542 | 92/542 |
| IQ3_XXS | 57/542 | 96/542 |
| IQ3_S | — | 105/542 |

The December 11 reference used DDR5-4800. The later runs used DDR5-6000 and separate runtime states. Historical flips provide a variability reference. Each condition supplies one generation per task, so task disagreement includes sampling and run-to-run variation.

### Historical difficulty strata

Difficulty is a fixed proxy based on the number of December 11 Qwen configurations that passed expanded tests. The December 14–15 High, December 15 Off and Mellum outcomes do not define the strata.

| Quantization | December 11 passes | Stratum size | High-only passes | Off-only passes |
| --- | ---: | ---: | ---: | ---: |
| NVFP4 | 0 of 2 | 94 | 7 | 28 |
| NVFP4 | 1 of 2 | 63 | 6 | 14 |
| NVFP4 | 2 of 2 | 385 | 26 | 11 |
| IQ3_XXS | 0 of 2 | 94 | 2 | 27 |
| IQ3_XXS | 1 of 2 | 63 | 5 | 18 |
| IQ3_XXS | 2 of 2 | 385 | 29 | 15 |
| IQ3_S | 0 of 2 | 94 | 5 | 28 |
| IQ3_S | 1 of 2 | 63 | 7 | 17 |
| IQ3_S | 2 of 2 | 385 | 33 | 15 |

## Expanded failures after original-test success

| Original-success intersection | Configuration | Expanded failures | Rate |
| --- | --- | ---: | ---: |
| Prior four | Mellum2.1 Instruct | 39/441 | 8.8% |
| Prior four | NVFP4 High | 67/441 | 15.2% |
| Prior four | IQ3_XXS High | 67/441 | 15.2% |
| Prior four | IQ3_S High | 72/441 | 16.3% |
| Four non-thinking | Mellum2.1 Instruct | 40/428 | 9.3% |
| Four non-thinking | NVFP4 Off | 41/428 | 9.6% |
| Four non-thinking | IQ3_XXS Off | 40/428 | 9.3% |
| Four non-thinking | IQ3_S Off | 46/428 | 10.7% |
| All seven | Mellum2.1 Instruct | 35/404 | 8.7% |
| All seven | NVFP4 Off | 37/404 | 9.2% |
| All seven | NVFP4 High | 61/404 | 15.1% |
| All seven | IQ3_XXS Off | 36/404 | 8.9% |
| All seven | IQ3_XXS High | 63/404 | 15.6% |
| All seven | IQ3_S Off | 40/404 | 9.9% |
| All seven | IQ3_S High | 66/404 | 16.3% |

![Expanded-test failure rates on common base passes](../figures/qwen-reasoning-off-20261215/conditional-failures.png)

For each pair below, the denominator is their shared original-test successes. Holm adjustment covers these six conditional comparisons.

| Pair | Shared original passes | Expanded failure rates | Exact p | Holm p |
| --- | ---: | ---: | ---: | ---: |
| NVFP4 High / NVFP4 Off | 477 | 16.8% / 10.7% | 0.000114 | 0.000454 |
| Mellum2.1 Instruct / NVFP4 Off | 457 | 9.4% / 9.8% | 0.839 | 1 |
| IQ3_XXS High / IQ3_XXS Off | 471 | 17.2% / 9.8% | 3.31e-06 | 1.99e-05 |
| Mellum2.1 Instruct / IQ3_XXS Off | 456 | 9.2% / 9.2% | 1 | 1 |
| IQ3_S High / IQ3_S Off | 462 | 19.0% / 12.1% | 2.09e-05 | 0.000104 |
| Mellum2.1 Instruct / IQ3_S Off | 447 | 9.4% / 11.0% | 0.189 | 0.568 |

## How the Mellum gap changes

| Qwen quantization | Mellum minus High passes | Mellum minus Off passes | Time saved by Off | Share of High–Mellum time gap removed |
| --- | ---: | ---: | ---: | ---: |
| NVFP4 | +9 | -5 | 2h 19m 39s | 67.3% |
| IQ3_XXS | +17 | -7 | 1h 37m 12s | 72.9% |
| IQ3_S | +25 | +10 | 1h 35m 18s | 71.2% |

The within-Qwen change shows how much the observed gap shifts when only the requested reasoning mode changes. The remaining cross-family gap includes model, tokenizer, runtime and decoding differences.

## Complementarity and retrospective fallback

Pairwise union assumes access to expanded-test outcomes. The fallback runs below replay the measured request time of the second model only for the selected tasks. They exclude model switching, grading and supervisor overhead.

| First | Fallback | Failure detector | Fallback calls | Additional expanded passes | Total expanded passes | Request time |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Mellum2.1 Instruct | NVFP4 Off | Expanded tests | 110 | 36 | 468/542 | 45m 44s |
| Mellum2.1 Instruct | NVFP4 Off | Original tests | 63 | 25 | 457/542 | 39m 24s |
| Mellum2.1 Instruct | NVFP4 High | Expanded tests | 110 | 41 | 473/542 | 1h 32m 58s |
| Mellum2.1 Instruct | NVFP4 High | Original tests | 63 | 29 | 461/542 | 1h 11m 39s |
| NVFP4 Off | NVFP4 High | Expanded tests | 105 | 39 | 476/542 | 2h 37m 2s |
| NVFP4 Off | NVFP4 High | Original tests | 51 | 26 | 463/542 | 2h 8m 13s |
| Mellum2.1 Instruct | IQ3_XXS Off | Expanded tests | 110 | 36 | 468/542 | 29m 34s |
| Mellum2.1 Instruct | IQ3_XXS Off | Original tests | 63 | 25 | 457/542 | 25m 38s |
| Mellum2.1 Instruct | IQ3_XXS High | Expanded tests | 110 | 36 | 468/542 | 1h 7m 7s |
| Mellum2.1 Instruct | IQ3_XXS High | Original tests | 63 | 25 | 457/542 | 51m 48s |
| IQ3_XXS Off | IQ3_XXS High | Expanded tests | 103 | 36 | 475/542 | 1h 41m 12s |
| IQ3_XXS Off | IQ3_XXS High | Original tests | 54 | 25 | 464/542 | 1h 25m 14s |
| Mellum2.1 Instruct | IQ3_S Off | Expanded tests | 110 | 31 | 463/542 | 31m 57s |
| Mellum2.1 Instruct | IQ3_S Off | Original tests | 63 | 24 | 456/542 | 28m 10s |
| Mellum2.1 Instruct | IQ3_S High | Expanded tests | 110 | 32 | 464/542 | 1h 6m 57s |
| Mellum2.1 Instruct | IQ3_S High | Original tests | 63 | 28 | 460/542 | 54m 12s |
| IQ3_S Off | IQ3_S High | Expanded tests | 120 | 45 | 467/542 | 1h 47m 57s |
| IQ3_S Off | IQ3_S High | Original tests | 60 | 33 | 455/542 | 1h 27m 14s |

| Pair | Both pass | First only | Second only | Neither | Hindsight union |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mellum2.1 Instruct / NVFP4 Off | 401 | 31 | 36 | 74 | 468/542 |
| Mellum2.1 Instruct / IQ3_XXS Off | 403 | 29 | 36 | 74 | 468/542 |
| Mellum2.1 Instruct / IQ3_S Off | 391 | 41 | 31 | 79 | 463/542 |
| NVFP4 Off / IQ3_XXS Off | 414 | 23 | 25 | 80 | 462/542 |
| NVFP4 Off / IQ3_S Off | 406 | 31 | 16 | 89 | 453/542 |
| IQ3_XXS Off / IQ3_S Off | 407 | 32 | 15 | 88 | 454/542 |
| Mellum2.1 Instruct / NVFP4 High | 382 | 50 | 41 | 69 | 473/542 |
| Mellum2.1 Instruct / IQ3_XXS High | 379 | 53 | 36 | 74 | 468/542 |
| Mellum2.1 Instruct / IQ3_S High | 375 | 57 | 32 | 78 | 464/542 |

## Candidate structure and reviewed cases

Structural summaries use the matched subset with parseable, nonempty candidates in both reasoning modes. Branch sites count conditionals, loops, handlers, match cases, comprehension filters and Boolean joins.

| Quantization | Matched candidates | Median nonempty code lines High / Off | Median AST nodes High / Off | Median branch sites High / Off |
| --- | ---: | ---: | ---: | ---: |
| NVFP4 | 537 | 21 / 10 | 62 / 39 | 3 / 2 |
| IQ3_XXS | 538 | 19 / 8 | 67 / 38 | 3 / 1 |
| IQ3_S | 538 | 19 / 9 | 63 / 39 | 3 / 2 |

**High only** · HumanEval/89, Mbpp/239.

**Off only** · HumanEval/99, Mbpp/583.

**Expanded disagreement** · HumanEval/141, Mbpp/268.

**Mellum only against all off** · HumanEval/124, Mbpp/137.

**All qwen off only** · HumanEval/75, Mbpp/406.

The case roster selects one eligible HumanEval and one MBPP case per contrast where available. Cases are deterministic illustrations. The private review packets contain candidate code and evaluator failure inputs.

## Reproduction and interpretation

The run reused the earlier task order, prompts, frozen datasets, 32,768 served context, 16,384 generated-token cap, sampler settings, model weights, Q8_0 n-gram tables, and DFlash2 BF16 with an eight-token speculative block. Magnitude 0.3.25 served the Qwen arms on DDR5-6000. Mellum retained its earlier Ollama Instruct run.

The installed Magnitude registry advertised `none` for each Qwen model. The pinned resolver treats `off` as an alias for `none`. The native Responses diagnostics reported zero reasoning tokens in all Off probes and detected reasoning in the High control. Every scored Off response had an empty separate reasoning channel. Chat Completions did not expose per-task reasoning-token counts for fields left blank in the CSV.

Evaluate local-worker suitability on project assignments with independent acceptance checks. The benchmark measures standalone Python response quality and request time.

[Per-task data](../results/qwen-reasoning-off-20261215/task-results.csv) · [Paired and aggregate data](../results/qwen-reasoning-off-20261215/summary.json) · [Configurations and provenance](../results/qwen-reasoning-off-20261215/configuration.json)


### Literal reasoning markers in Off outputs

Ordinary content contained thinking markers on 2 first attempts (NVFP4 Off Mbpp/769, IQ3_S Off Mbpp/559). The native reasoning channel was empty. The NVFP4 recorder paused after the first case and resumed in a fresh model load. We reused the saved reply, preserved the raw output, and applied the same final-answer extractor. Elapsed time from the intervening pause and new warm-up is outside scored-request totals.

## Interpretation of the matched Qwen results

Off improved expanded-test passes by 14 on NVFP4, 24 on IQ3_XXS, and 15 on IQ3_S. High retained more original-test passes on all three. None of the three full-suite expanded-pass differences met the 5% Holm-adjusted threshold. IQ3_XXS came closest, with an unadjusted exact p-value of 0.0184 and adjusted p-value of 0.0553. The paired effects include substantial gains and losses in each direction.

The conditional comparison is more consistent. On the original-test intersection for each High/Off pair, turning thinking Off reduced expanded failures from 80 to 51 on NVFP4, 81 to 46 on IQ3_XXS, and 88 to 56 on IQ3_S. All three conditional changes survived the six-test Holm adjustment. Among the 428 tasks all four non-thinking configurations passed originally, expanded failures were 40 for Mellum Instruct, 41 for NVFP4, 40 for IQ3_XXS, and 46 for IQ3_S. None of the three matched conditional Mellum-versus-Qwen comparisons established a remaining difference after adjustment.

The historical difficulty split points in the opposite direction from the proposed difficult-task benefit. Among the 94 tasks both December 11 configurations missed, Off-only wins outnumbered High-only wins by 28 to 7 on NVFP4, 27 to 2 on IQ3_XXS, and 28 to 5 on IQ3_S. Among the 385 tasks both historically solved, High-only wins outnumbered Off-only wins by 26 to 11, 29 to 15, and 33 to 15 respectively. These strata reflect earlier outcomes from the same model family, so regression to the mean and changed responses matter alongside problem difficulty.

The High-to-Off switch changed expanded correctness on 92 NVFP4 tasks, 96 IQ3_XXS tasks, and 105 IQ3_S tasks. The same-quantization High reruns on December 11 versus December 15 had changed 58 NVFP4 and 57 IQ3_XXS outcomes. That historical reference includes a memory-speed change and a different runtime history.

## What the reviewed code did

| Contrast | Task | Evidence from the candidate and evaluator |
| --- | --- | --- |
| High succeeds | HumanEval/89 | NVFP4 High performs a four-letter rotation modulo 26. Off adds four directly to each character code, so letters near the end of the alphabet leave the alphabet. The expanded input `uvwxyz` exercises the wraparound. |
| High succeeds | Mbpp/239 | IQ3_S Off restricts reachable values to even numbers. The problem permits odd values and any positive starting value as long as each successor is at least twice its predecessor. The Off code fails the original `(10, 4)` example. High uses a suffix-sum dynamic program over all allowed values. |
| Off succeeds | HumanEval/99 | IQ3_XXS High rounds an exact Decimal. The reference first converts to a floating-point value, and Off follows that convention. The expanded mismatch on an 18-digit decimal exposes a reference-precision convention. |
| Off succeeds | Mbpp/583 | IQ3_S High uses a valid Catalan recurrence and adds a guard that rejects booleans. The expanded tests include `True`, which the reference effectively treats as integer 1. Off's recurrence accepts that input. |
| Both pass original tests | HumanEval/141 | IQ3_S High strictly checks the ASCII ranges stated in the prompt. Off uses `isalpha()`, matching the reference, which accepts an accented first letter such as `éxample.exe`. Here the expanded outcome rewards the reference's broader character rule. |
| Both pass original tests | Mbpp/268 | IQ3_XXS High and Off use the same star-number formula. High adds a guard rejecting `True`; the reference formula accepts it. |
| Mellum Instruct solves it, all Qwen Off arms miss it | HumanEval/124 | Mellum checks the fixed widths in `mm-dd-yyyy`. The three Qwen candidates parse the pieces as integers without checking their widths. All three accept the expanded test's three-digit year. |
| Mellum Instruct solves it, all Qwen Off arms miss it | Mbpp/137 | The three Qwen candidates divide by the count of nonzero values unconditionally. All zeros trigger division by zero. Mellum explicitly handles the zero denominator. |
| All Qwen Off arms solve it, Mellum Instruct misses it | HumanEval/75 | Mellum uses integer division to compute the third factor without checking that the product is exact. For 10, its loop can accept 2, 2, and 2. The Qwen solutions count actual prime factors with multiplicity. |
| All Qwen Off arms solve it, Mellum Instruct misses it | Mbpp/406 | Mellum implements parity of the number of one bits. The grader expects odd or even numeric parity. The original example, 12, fits either interpretation. The expanded case 2 distinguishes them. |

All 13 Qwen High length stops left an empty extracted candidate, while each Qwen Off arm had one length stop with an extracted candidate that failed grading. These are observed output and extraction outcomes. The code examples also show specification omissions, reference-dependent edge cases, and algorithmic errors within completed replies.
