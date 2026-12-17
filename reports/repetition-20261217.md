# Repetition alerts in archived local LLM completions

December 17, 2026 · [Frozen metrics and tables](../results/repetition-20261217) · [Offline reproduction](../scripts/repetition/README.md)

**An automatic stop on the published repetition signal would have interrupted 135 eventual passes.** It would also have interrupted 95 eventual failures and avoided an estimated 360,001 generated tokens. A reasoning-only policy with safeguards would have interrupted one failure for 11,757 tokens. Requiring confirmation in fresh text produced zero stops.

## Scope

The study uses 4,336 archived first attempts on 542 HumanEval and MBPP tasks. Each task had six Qwen4-35B-A3B conditions and two Mellum2.1 conditions. The Qwen conditions used NVFP4, IQ3_XXS, and IQ3_S with High or Off reasoning in Magnitude. Mellum used the Instruct and Thinking checkpoints in Ollama. The serving context was 32,768 tokens and the request cap was 16,384. Outcomes are the original and expanded grades already frozen in the benchmark. The analysis ran offline on the archived responses. [Benchmark methods](eight-way-reasoning-20261215.md) · [Reasoning token coverage](reasoning-expenditure-20261215.md)

The Strata issue motivated the study with observations of verbatim loops and recurring plans or synonym chains. Some of its inputs exceeded 100,000 tokens. Its largest effects came from other runtimes and prompt structures, which limits the comparability of incidence rates here. [Strata issue 10001](https://github.com/Niko1221/Strata/issues/10001)

## Detector methodology

- **V, exact repeats.** The [published implementation](https://gist.github.com/Sifa1220/ada678b671477e17d35d61f58dc7759f) stops considering longer periods after a miss at 120 characters. The reference-compatible verdict therefore looks for five contiguous copies of a 120-character block. A separate specification variant looks for any period of at least 120 characters. Short anchors nominate a match and literal comparison confirms it. Both variants returned zero hits in the reasoning and final fields of the benchmark.
- **P, similar clauses.** Split at periods, exclamation marks, question marks, newlines, semicolons and colons. Retain clauses of at least 30 characters, lowercase them and collapse whitespace. For up to 1,500 clauses, compare normalized text using Python `difflib.SequenceMatcher` at a similarity of at least 0.85. The source tests offsets 4 through 59 and counts a pair when either endpoint has yet to be scored. Ten pairs or 300 unpunctuated words trigger the strict verdict. Four pairs, 100 unpunctuated words, or five distinct recurring five-word shingles trigger a weaker flag. For a shingle to count, it needs five occurrences with first and last at least eight positions apart.
- **Code separation.** Preserve the raw field verdicts, then measure extracted code and residual final prose separately. The guarded policy checks the first strong signal of each type in reasoning outside fenced code. A parseable function already present blocks the cutoff. P also needs bigram diversity at or below 0.60 in the last 64–200 words. The confirmation variant needs a second signal from fresh text.

The detectors are independent reimplementations. Prefix replay uses only pairs whose clauses are already available at that point. The script also records capped outputs, text-free metrics and eventual grades for evaluation. The [configuration and synthetic tests](../scripts/repetition) specify the thresholds and test cases.

## Results

Raw alerts use either reasoning or final fields. Each configuration has 542 responses. The 95% intervals are Wilson score intervals. The raw column counts a response once even when both fields alert.

| Configuration | Expanded passes | Reasoning alerts | Final alerts | Raw alerts (95% CI) | Caps alerted / caps |
| --- | ---: | ---: | ---: | --- | ---: |
| Qwen NVFP4 High | 423 | 13 | 14 | 26, 4.80% (3.29–6.94) | 3/5 |
| Qwen NVFP4 Off | 437 | 0 | 12 | 12, 2.21% (1.27–3.83) | 1/1 |
| Qwen IQ3_XXS High | 415 | 11 | 15 | 26, 4.80% (3.29–6.94) | 2/4 |
| Qwen IQ3_XXS Off | 439 | 0 | 7 | 7, 1.29% (0.63–2.64) | 1/1 |
| Qwen IQ3_S High | 407 | 10 | 27 | 37, 6.83% (4.99–9.27) | 3/4 |
| Qwen IQ3_S Off | 422 | 0 | 12 | 12, 2.21% (1.27–3.83) | 0/1 |
| Mellum Instruct | 432 | 0 | 3 | 3, 0.55% (0.19–1.61) | 1/1 |
| Mellum Thinking | 456 | 107 | 0 | 107, 19.74% (16.61–23.30) | 3/3 |

Every strict alert in these fields met the clause-pair rule. The 300-word unpunctuated rule never fired. The extracted source also alerted in 89 of the 90 final-answer alerts. Six of 20 capped responses had no raw alert. Mellum Thinking had the highest alert rate and expanded score. Seventy-five of its 107 alerted responses passed. [Full rates and weaker alerts](../results/repetition-20261217/comparison.csv)

![Repetition alerts by model and reasoning mode, with 95% intervals](../figures/repetition-20261217/model-and-reasoning-alerts.png)

| Matched comparison | High-only alerts | Off-only alerts | Off minus High | Exact McNemar p, Holm-adjusted |
| --- | ---: | ---: | ---: | ---: |
| NVFP4 | 24 | 10 | −2.58 pp | 0.0243 |
| IQ3_XXS | 25 | 6 | −3.51 pp | 0.00176 |
| IQ3_S | 32 | 7 | −4.61 pp | 0.000211 |

All three High-to-Off contrasts favored Off for the raw signal. Quantization contrasts at matched effort gave no clear ranking after adjustment. Of the 53 net expanded-pass gains across the three High-to-Off comparisons, 43 came from tasks where High had no raw alert. That counts paired gains and losses and cannot identify what caused the accuracy changes. [Paired comparisons](../results/repetition-20261217/paired_comparisons.csv) · [Gain accounting](../results/repetition-20261217/off_gain_accounting.csv)

Original-test failure was 52/230 (22.6%) with an alert and 289/4,106 (7.0%) without one. Expanded-test failure was 95/230 (41.3%) and 810/4,106 (19.7%), respectively. The expanded failure-risk gap was +21.6 percentage points (95% task-cluster bootstrap interval +13.9 to +28.8). A raw alert tracks failure risk, and much of the alerted output still solved its task. Emitting more text also creates more opportunities for a detector to fire. [Outcome associations](../results/repetition-20261217/outcome_associations.csv)

## Early-termination replay

The 4,336 responses used 3,793,487 generated tokens. Stopping thresholds use only the prefix. Grades are joined afterward. Position estimates use the saved token split when present and interpolate by characters within fields. The other cases use a whole-response character interpolation. Gross time estimates apply the observed average decode rate to the residual tokens. They leave prefill, retries, and supervisor costs outside the savings calculation. The development-checkpoint strategy has no analogue in the single-response panel.

| Strategy | Tokens avoided | Share | Estimated time avoided | Eventual passes interrupted | Eventual failures interrupted |
| --- | ---: | ---: | ---: | ---: | ---: |
| A · Observed | 0 | 0% | 0 | 0 | 0 |
| C · Published verbatim | 0 | 0% | 0 | 0 | 0 |
| D · Verbatim plus strict P | 360,001 | 9.49% | 60.2 min | 135 | 95 |
| E · Guarded reasoning | 11,757 | 0.31% | 2.1 min | 0 | 1 |
| F · Guard plus fresh confirmation | 0 | 0% | 0 | 0 | 0 |

The task-based held-out split contained 132 tasks and 1,056 responses. D would have interrupted 36 passes and 27 failures and avoided an estimated 105,957 tokens. E and F produced zero interruptions in that split. [Replay tables](../results/repetition-20261217/simulation_summary.csv)

![Estimated savings and eventual solutions interrupted by replay strategy](../figures/repetition-20261217/early-stop-tradeoffs.png)

### Representative cases

- **NVFP4 High, MBPP 293.** The guard fired at an estimated 4,627 tokens. The archived output repeatedly revisited a numerical calculation, reached 16,384 tokens, and emitted no final answer.
- **IQ3_XXS High, MBPP 769.** Reasoning contained a parseable draft before the raw alert, and the capped request submitted no answer. The draft has no independent grade.
- **Mellum Thinking, MBPP 138.** P found 14 similar clause pairs. The candidate passed the expanded tests. The raw policy would have cut the response an estimated 381 tokens before it finished.

## Limitations and implication

The published metrics are measurements extracted locally from 4,336 archived responses. All reasoning-enabled primary rows retain their delivered reasoning text, with partial generations at caps. Native reasoning-token splits were unavailable for all 1,626 High Qwen requests. The replay is estimated from non-streaming captures, which do not provide exact token arrival times or validate actual abort behavior. Long or repetitive-looking responses can include valid code, productive exploration or a draft later abandoned. The grades can quantify interrupted successes but supply no independent pathology labels for estimating precision or recall. The matched design controls task identity, and the findings still depend on the tested model, runtime and output exposure.

**The evidence favors monitoring for warnings before considering automatic stops.** A follow-up could inspect timestamped stream fields and track concrete progress signals, including repeated unchanged tool results or failed tests on the same revision. A targeted fresh-context retry remains a hypothesis. The retrospective savings table does not predict the correctness of such a retry.
