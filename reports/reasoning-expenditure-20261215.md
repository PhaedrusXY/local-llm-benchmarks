# Reasoning expenditure in the archived benchmark responses

The retrospective audit found **0/1626** native per-task reasoning counts in the archived Qwen High responses, eligible usage database columns, and preserved inference-log windows. The native total generated-token counts remain intact. Separate text-segment counts are tokenizer estimates. The rolling logs cover only the preserved time intervals, which the audit records. The audit used existing responses only. The earlier diagnostic got native counts from Magnitude's Responses endpoint. The archived scored requests used Chat Completions, which did not persist that field. The usage database stored combined totals. Mellum Instruct was the original non-thinking condition.

## Reasoning expenditure in matched correctness disagreements

Each entry classifies the same task under its High and Off Qwen runs. The token column is the median estimated reasoning length of the saved High reply.

| Qwen build | Expanded-test outcome | Tasks | High caps | Median estimated reasoning tokens | Neither arm capped | Median estimated reasoning, neither capped |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| NVFP4 | High Only | 39 | 0 | 431 | 39 | 431 |
| NVFP4 | Off Only | 53 | 3 | 272 | 50 | 264 |
| IQ3-XXS | High Only | 36 | 0 | 363 | 35 | 343 |
| IQ3-XXS | Off Only | 60 | 1 | 222 | 59 | 219 |
| IQ3-S | High Only | 45 | 0 | 374 | 45 | 374 |
| IQ3-S | Off Only | 60 | 1 | 255 | 59 | 254 |

The machine-readable tables condition on the number of December 11 Qwen models that passed expanded tests on each task. That earlier result is a difficulty proxy. Cap-excluded strata help distinguish long answers from outputs cut short at the cap.

The uncapped High-only wins had higher median estimated reasoning than Off-only wins on all three quantizations. The direction also held within each December 11 difficulty stratum. Some strata contain only two to seven High-only wins. Across all tasks, failed High responses had higher median reasoning than successful responses even after removing capped generations.

![Estimated High reasoning on paired Qwen disagreements](../figures/eight-way-reasoning-20261215/reasoning-disagreements.png)

## Reasoning and final-answer expenditure by outcome

| Configuration | Outcome group | Tasks | Median reasoning estimate | Median final estimate | Share of estimated text tokens spent reasoning | Native reasoning count coverage |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| nvfp4-high | All | 542 | 231 | 618 | 52.6% | 0/542 |
| nvfp4-high | Expanded pass | 423 | 200 | 591 | 41.3% | 0/423 |
| nvfp4-high | Expanded failure | 119 | 353 | 735 | 69.5% | 0/119 |
| nvfp4-high | Original pass, expanded failure | 92 | 304 | 729 | 50.9% | 0/92 |
| iq3-xxs-high | All | 542 | 221 | 655 | 48.5% | 0/542 |
| iq3-xxs-high | Expanded pass | 415 | 196 | 616 | 38.1% | 0/415 |
| iq3-xxs-high | Expanded failure | 127 | 367 | 809 | 64.0% | 0/127 |
| iq3-xxs-high | Original pass, expanded failure | 96 | 322 | 808 | 51.4% | 0/96 |
| iq3-s-high | All | 542 | 206 | 596 | 49.9% | 0/542 |
| iq3-s-high | Expanded pass | 407 | 173 | 551 | 38.7% | 0/407 |
| iq3-s-high | Expanded failure | 135 | 322 | 768 | 64.6% | 0/135 |
| iq3-s-high | Original pass, expanded failure | 103 | 288 | 788 | 52.4% | 0/103 |
| mellum-thinking | All | 542 | 872 | 140 | 89.8% | 0/542 |
| mellum-thinking | Expanded pass | 456 | 826 | 137 | 87.8% | 0/456 |
| mellum-thinking | Expanded failure | 86 | 1216 | 147 | 94.4% | 0/86 |
| mellum-thinking | Original pass, expanded failure | 63 | 1120 | 142 | 91.6% | 0/63 |

## Associations with final code structure

Rank correlations below use parseable submissions from the cap-excluded observations. These relationships are descriptive. Task difficulty can affect both reasoning length and implementation length.

| Configuration | Reasoning vs nonempty code lines | Reasoning vs AST nodes | Reasoning vs branch sites |
| --- | ---: | ---: | ---: |
| nvfp4-high | +0.29 | +0.41 | +0.32 |
| iq3-xxs-high | +0.30 | +0.46 | +0.33 |
| iq3-s-high | +0.36 | +0.44 | +0.28 |
| mellum-thinking | +0.53 | +0.52 | +0.39 |

Reasoning share for estimates divides separately retokenized reasoning by separately retokenized reasoning plus final text. It excludes delimiters and end tokens. Native fractions, where available, use service totals. The tokenizer can segment sampled text differently, particularly at boundaries. The re-encoded sum was a median two tokens below Magnitude's native total for each Qwen quantization and six below Ollama's native Mellum Thinking total. Qwen and Mellum use different vocabularies.

[Per-task token breakdown](../results/eight-way-reasoning-20261215/reasoning-token-breakdown.csv) · [Statistics by outcome, cap treatment, and difficulty](../results/eight-way-reasoning-20261215/reasoning-expenditure.json)
