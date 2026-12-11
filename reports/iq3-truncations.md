# Seven IQ3 responses exhausted the output budget

All seven occurred on MBPP+. Each consumed 16,384 generated tokens and returned an empty final answer. Together they used 114,688 tokens (15.7% of all 730,352) and 22.3 minutes (14.3% of measured generation time). Each contributes a failed submission to the score denominator. The original response bytes remain in the local archive.

| MBPP ID | Topic | Observed behavior | Repeated eight-word sequences |
| --- | --- | --- | ---: |
| 84 | Newman–Conway sequence | Repeatedly recomputed the opening terms and revisited indexing. | 24.3% |
| 260 | Newman–Shanks–Williams primes | Revisited the candidate sequence and continued testing divisibility by hand. | 3.5% |
| 293 | Third side of a right triangle | Extended numeric precision checks into long integer arithmetic. | 3.9% |
| 430 | Directrix of a parabola | Tried competing formulas to reconcile the prompt and example. | 1.0% |
| 590 | Polar and rectangular coordinates | Explored different interpretations of the two requested return values. | 2.2% |
| 603 | Ludic numbers | Repeatedly checked sequence terms and alternative generation rules. | 7.2% |
| 742 | Tetrahedron area | Pursued decimal and floating-point precision checks into individual digits. | 0.9% |

The last column counts occurrences of lowercased, eight-token word sequences after their first occurrence, divided by the number of eight-token windows. Tokens here are alphanumeric word fragments, rather than model tokens. Only the first case shows extensive exact repetition by this measure. The qualitative descriptions identify observable patterns and cannot establish the internal cause of the timeout. These seven cases reached the output limit during generation. Grading timeouts are counted separately.
