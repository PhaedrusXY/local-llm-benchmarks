# FirstBreath delegation replays: 24 one-shot trials

**Status:** Completed local experiment, as reported by the supervising Codex agent on December 14, 2026. This note transcribes the operator's report and derives simple counts from its table; the public repository does not yet contain independently reviewed raw trial receipts. It is not a new EvalPlus result or a tool-enabled-agent evaluation.

## Design and settings

Three previously unsuccessful or difficult FirstBreath assignments (recovery stations, transfer-cover mesh, ledger exporter) were each tested with the original and a narrower prompt. The four conditions were NVFP4 High, NVFP4 Low, NVFP4 reasoning disabled, and IQ3_XXS Low: 24 trials, one draw per cell. Each used a single-message Magnitude Chat Completions request, a 4,000-token combined generation allowance, and DFlash2 BF16. The worker had no file-reading, editing, execution or test-feedback tools.

The operator reports that the input and generated counts for all 24 trials matched Magnitude's native usage database. The following table is input tokens / generated tokens.

| Assignment | Prompt | NVFP4 High | NVFP4 Low | NVFP4 disabled | IQ3_XXS Low |
| --- | --- | ---: | ---: | ---: | ---: |
| Recovery stations | Original | 536 / 4,000 | 536 / 4,000 | 537 / 4,000 | 536 / 4,000 |
| Recovery stations | Narrow | 761 / 4,000 | 761 / 4,000 | 762 / 2,773 | 761 / 4,000 |
| Transfer-cover mesh | Original | 365 / 4,000 | 365 / 4,000 | 366 / 1,213 | 365 / 4,000 |
| Transfer-cover mesh | Narrow | 604 / 4,000 | 604 / 4,000 | 605 / 3,325 | 604 / 4,000 |
| Ledger exporter | Original | 303 / 2,221 | 303 / 2,109 | 304 / 776 | 303 / 1,801 |
| Ledger exporter | Narrow | 540 / 3,511 | 540 / 2,879 | 541 / 2,136 | 540 / 1,871 |

**Reasoning-mode caveat:** The server accepted the High and Low requests and returned a native reasoning field on all 18 reasoning-enabled trials, but did not echo the effective High/Low level. The six disabled trials returned answer content without a visible reasoning field and used one additional input token on matching prompts. Separate reasoning/final token counters were absent. All 12 enabled station and mesh trials used the full allowance and returned empty final answers. Six enabled exporter trials contained both channels, but their exact token split is unknown. Do not infer that High and Low were behaviorally equivalent or that disabled mode eliminates all internal computation. The operator maintained context settings during runs; the exact served capacity, sampling and seed per trial should be recovered from receipts before claiming complete configuration equivalence.

## Outcomes

| Measure | Observed count |
| --- | ---: |
| Behavioral passes | 4/24 |
| Final text returned | 12/24 |
| Parseable Python | 11/24 |
| Full allowance reached | 13/24 |
| Full allowance and empty final answer | 12/24 |
| Original prompt passes | 0/12 |
| Narrow prompt passes | 4/12 |

Each condition passed exactly one of six trials, the narrow ledger exporter. All four original exporter trials failed. No station or mesh trial passed its acceptance checks. Each reasoning-enabled condition delivered final text on the two exporter prompts only; disabled NVFP4 returned text on all six prompts, including one original station response cut off mid-expression. Thus disabling reasoning improved delivery (6/6 versus 2/6 per enabled condition), but **did not improve the observed behavioral pass count**. Generated token totals calculated from the table are 21,732 (NVFP4 High), 20,988 (NVFP4 Low), 14,223 (NVFP4 disabled), and 19,672 (IQ3_XXS Low). These are local generation costs, not total development or supervisor costs.

The narrower exporter included an example ledger, exact field rules and an expected result. Its success across all four conditions is the clearest positive signal for better task preparation. The geometry/layout failures illustrate why returning code is insufficient: both generated meshes had inward-facing triangles; the narrower disabled station implementation ran twice in an Unreal Engine 5.9 scratch project, placed 30 parts, obscured a display and positioned all four stretcher wheels 92 cm above the floor.

## Interpretation and immediate operational decision

- A real 4,000-token cap produced many empty answers on selected unfamiliar tasks. The earlier 4,096-token EvalPlus coverage was retrospective and the actual baseline had a 16,384-token allowance. These are different experiments.
- The single-message interface deprived the worker of intermediate edits, environment inspection and corrective feedback. Its limitation is documented; whether a genuine tool loop improves results remains a hypothesis.
- Better specifications helped on the exporter, not on the two spatial tasks. This is not evidence that prompt engineering alone solves the latter. Reasoning disabled is a provisional delivery-oriented starting point, not a statistically established superior model or mode.
- The report states the controller now defaults to NVFP4 with reasoning disabled for small independently testable Python tasks, supports explicit source attachments and produces a candidate for separate testing. Eight controller regression tests passed and all 61 protected original files matched their pre-experiment hashes. Architecture, full environment construction, topology, Unreal integration and visual acceptance remain supervisor responsibilities. This controller revision is not yet evidence of a functioning multi-turn tool-enabled worker.
- The local review checkpoint reported by the operator is `5a799de` on `firstbreath-worker-review`. Its local experiment records should be preserved, and any sanitized public export should include the fixed prompt versions, model/settings evidence, candidate hashes, test definitions, per-trial results and timing where licensing permits. Do not expose private machine paths, licensed assets or unrelated files.

## Next experiment

Follow the [supervised worker interface protocol](../methodology/supervised-worker-interface.md). Do not repeat the 24 one-shot trials. Begin with NVFP4, reasoning disabled, and a verified tool-capable harness with a cumulative 4,000-token allowance. Compare the existing narrower one-shot results against the same task contracts and checks under actual scoped read/edit/test feedback. Verify that budget exhaustion preserves edits. Add one new small project-relevant task and a direct cloud-only comparison where practical. Treat the ledger as a positive control and spatial tasks as deliberately hard probes; keep broad spatial design with the supervisor and separately test a smaller, well-defined geometry or placement subroutine before delegating a whole room. If disabled reasoning is incompatible with tool use, test a supported alternative as a separately labeled condition.

Measure verified outcomes, independent versus assisted completions, retained code, supervisor preparation/review/correction effort and end-to-end time. Stop rather than silently exceeding the assignment budget. The purpose is to improve a working development pipeline, not to maximize the number of synthetic benchmark runs. Once the interface has been demonstrated, test IQ3_XXS and genuine IQ3_S on the most informative conditions.

**Limitations:** Three deliberately selected assignments, single samples, no measured causal effect of a tool loop, incomplete effective reasoning-level verification, and no isolated supervisor token accounting in the supplied report. No claims about general coding ability, model-family superiority, or expected production success rates are justified by these counts.
