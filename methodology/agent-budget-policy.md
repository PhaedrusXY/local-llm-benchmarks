# From benchmark results to a local-agent escalation policy

## Current FirstBreath development budget

Production tool-enabled work starts with 8,000 cumulative generated tokens. At 4,000 the local controller evaluates the saved edit and its development check. A localized failure can advance automatically to the remaining allowance. Early passes return for independent review. Repeated failures and inconclusive work return for a supervisory decision. The historical 4,000-token tool pilot and the standalone 16,384-token EvalPlus protocol retain their original limits. [Production procedure and pilot history](supervised-worker-interface.md)


> **December 14 development update:** The 16,384-token recommendation below is derived from the standalone paired benchmark, not a validated game-agent budget. The current FirstBreath pilot deliberately uses a 4,000-token cumulative assignment allowance. Before changing models or raising that allowance, prioritize the [supervised worker interface and task-packet protocol](supervised-worker-interface.md), which specifies tool access, incremental implementation, independent checks and a staged comparison. Preserve the original benchmark and routing analysis.

The completed [24-trial FirstBreath replay study](../reports/firstbreath-worker-replays-20261214.md) confirms that the one-shot 4,000-token condition can fail to deliver code on unfamiliar tasks. For the next tool-interface pilot, begin with NVFP4 reasoning disabled (subject to verified tool compatibility), preserve the 4,000-token allowance and independently test behavior. This is a provisional delivery-oriented mode, not a proven accuracy improvement. The 16,384-token benchmark-based recommendation below remains historical evidence.

## Current recommendation after paired grading

Use **NVFP4 at 16,384 generated tokens as the provisional first worker** for accuracy-sensitive bounded tasks. Give the worker a concrete acceptance check before it starts. When that check is strong enough to decide the task and NVFP4 fails it, allow **one automatic IQ3 attempt**, check the new candidate independently, and send at most one unresolved handoff to the supervisor. The goal is a verified answer with few manual decisions. A model returning code or agreeing with another model does not verify it.

The evidence is modest. NVFP4 delivered code on 540/542 tasks and passed 419/542 expanded tests. IQ3 delivered code on 535/542 and passed 414/542. The five additional observed passes do not establish a statistically superior model. IQ3 delivered 159.8 expanded passes per generation hour and NVFP4 delivered 117.6. A throughput-focused queue can favor IQ3. This recommendation gives more weight to completion and the number of attempts requiring follow-up. [Paired summary](../results/paired-20261211/summary.json)

### What changes a routing decision?

Each row below replays **the same two already-generated candidates per task** with a different acceptance rule. Accept a primary that clears the indicated check. Otherwise, try the alternate and accept it only if it clears the same check. “Correct” means passing the full expanded tests. An abstention means both candidates failed the router's check. An incorrect acceptance counts a candidate that cleared the check but failed expanded tests. These are pooled counts for the 542 matched tasks.

| Acceptance signal | First worker | Alternate attempts | Correct | Incorrect acceptances | Abstentions | Summed generation hours |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Any extracted final code | NVFP4 | 2 | 419 | 121 | 2 | 3.66 |
| Any extracted final code | IQ3 | 7 | 417 | 123 | 2 | 2.95 |
| Original tests pass | NVFP4 | 32 | 429 | 100 | 13 | 4.00 |
| Original tests pass | IQ3 | 31 | 431 | 98 | 13 | 3.23 |
| Expanded tests pass, perfect hindsight | NVFP4 | 123 | 448 | 0 | 94 | 4.46 |
| Expanded tests pass, perfect hindsight | IQ3 | 128 | 448 | 0 | 94 | 4.05 |

The two full attempts were made separately in model batches on the same machine. The time column sums the recorded primary times plus the alternate times only for tasks routed to the alternate. It excludes loading and switching models, running tests, repairs and supervising. The experiment measured neither a live cascade nor supervisor interventions. [Paired task rows](../results/paired-20261211/paired-tasks.csv)

- **Strong acceptance check.** Where a meaningful local build and task-specific tests can decide a narrow contract, try NVFP4 first. With a hypothetical perfect check, its 123 initial failures sent five fewer tasks to the alternate than IQ3-first. IQ3 rescued 29 of those 123. In reverse, NVFP4 rescued 34 of IQ3's 128 failures. Either order reached **448/542 (82.7%)**, leaving the same 94 for further work. This is the observed two-answer ceiling. A real check must demonstrate its false-accept rate on held-out cases before relying on this routing rule for unattended acceptance.
- **Weak check.** The original tests provide a concrete example. IQ3-first happened to return two more correct answers than NVFP4-first, and both routes still accepted roughly 100 answers that failed expanded tests. Use a weak check to catch obvious faults or trigger a bounded alternate attempt. For consequential changes, add an independent edge-case, integration or invariant check before acceptance. Lower handoff counts alone would hide those wrong acceptances.
- **No adequate check.** Use NVFP4 for a reviewable draft when the scope is clear. Seek the missing acceptance criterion once if correctness cannot be decided locally. A second opinion by itself does not tell the supervisor which implementation to accept. Both NVFP4 budget exhaustions were shared by IQ3, so switching only on NVFP4 truncation rescued zero of those two cases.

The extraction counts include any nonempty candidate. A static check for the required entry-point name found **535 IQ3 and 538 NVFP4** submissions with that name bound. NVFP4's extracted files for MBPP/274 and MBPP/603 contained only imports. Under a missing-entry-point trigger, IQ3 recovered none of the four NVFP4 cases on expanded tests, while NVFP4 recovered three of IQ3's seven. Count valid aliases as bindings. Binding establishes the name's presence; acceptance still needs an independent behavior check.

### Budget and supervisor handoff

1. For reliability-sensitive work, provision the tested **16,384 combined reasoning/output tokens** for an initial bounded attempt. Use 2,048, 4,096 and 8,192 as accounting checkpoints. Crossing one alone requires no supervisor interaction. At 2,048, the observed expanded successes retained were 396/414 for IQ3 and 383/419 for NVFP4. At 4,096, they were 409/414 and 413/419. At 8,192, they were 412/414 and 415/419. Smaller-cap deployments require fresh trials because the cap can change the response. [Budget curves](../results/paired-20261211/budget-curves.csv)
2. Where the assignment permits an automatic fallback, reserve **up to two 16,384-token attempts**, or 32,768 generated tokens total. This is a proposed cumulative assignment allowance, separate from a model's per-request context window. Both attempts, all tool-call generations and any explicit extension belong to the same ledger. An alternate attempt should use a clean snapshot of the same requirement. A retry supplied with failing tests, edited prompts or the first candidate is a different intervention that needs separate measurement.
3. Return a passing result and its independent verification automatically when authorized. If the permitted attempts exhaust their budget, a blocker needs authority beyond the assignment, or neither candidate satisfies the acceptance check, send one handoff with the requirement, candidate artifacts, failing evidence, consumed budget and remaining decision. Preserve good partial work. Use a queue or batch of fallback tasks when deadlines allow to reduce model reloads. The benchmark did not measure interleaved switching.
4. Validate this policy on representative tasks, including multi-file changes and Unreal builds. Log first-pass verified accuracy, final verified accuracy, false accepts on held-out tests, unresolved tasks, supervisor touches per 100 assignments, time spent supervising and total time including checks and model switches. Compare fixed NVFP4, fixed IQ3 and both routing orders on the same tasks and seeds. Use accepted work per hour as a secondary metric.

### Earlier IQ3-only proposal

The following is the original preliminary policy. The paired recommendation above updates the default worker, budget and fallback order. The earlier evidence, enforcement notes and proposed trials are preserved for comparison.

**Status:** Preliminary analysis of the completed IQ3 run (December 11, 2026). NVFP4 comparison and independent reduced-budget trials are pending. This is a proposed deployment policy, not a claim that the policy has already been implemented or validated.

## Evidence

The [IQ3 report](../reports/qwen4-iq3-20261211/48889614299-1.md) and [542 task-level records](../results/qwen4-iq3-20261211/48889614299-1/task-results.csv) describe Qwen4-35B-A3B GSQ-RCO IQ3_XXS on an RTX 4070 12 GB, i7-13700F, 64 GB RAM, Magnitude 0.3.25, 32K context, DFlash2 BF16 (block 8), high reasoning, and a 16,384-token combined reasoning/output allowance. One fresh answer per task; no repair turns or tools. HumanEval+ v0.1.10 and MBPP+ v0.2.0 were graded in the pinned Linux environment on GitHub Actions.

- HumanEval: 159/164 (97.0%) base; 148/164 (90.2%) expanded.
- MBPP: 352/378 (93.1%) base; 266/378 (70.4%) expanded.
- Combined expanded: 414/542 (76.4%); 730,352 generated tokens in 9,327.07 summed request seconds; 159.8 correct solutions per generation hour.
- Seven MBPP answers consumed the full output budget and delivered no final code: 114,688 tokens (15.7% of total) and approximately 22.3 minutes (14.3% of generation time). See [failure analysis](../reports/iq3-truncations.md).
- The pilot is excluded. No cloud model helped generate or repair scored answers. AI assisted experimental design, automation and analysis.

### Retrospective budget analysis

Count a pass only when the recorded complete answer passed the expanded tests and its observed generation length is at most the threshold. All 542 attempts remain in the denominator. For task i, let T be elapsed request seconds, L generated tokens and R its recorded decode tokens/second. At threshold B, estimate request time as T - max(0, L - B)/R. Sum these estimates over all attempts. This assumes constant within-request decode throughput and unchanged prompt/other overhead; it excludes switching, grading, retries, supervisor time and any abort overhead.

| Threshold (generated tokens) | Observed passes retained | Fraction of 414 passes retained | Coverage of all 542 tasks | Estimated generation min | Estimated passes/h |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 512 | 60 | 14.5% | 11.1% | 63.1 | 57.0 |
| 1,024 | 268 | 64.7% | 49.4% | 99.4 | 161.8 |
| 2,048 | 396 | 95.7% | 73.1% | 121.3 | 195.8 |
| 4,096 | 409 | 98.8% | 75.5% | 133.4 | 183.9 |
| 8,192 | 412 | 99.5% | 76.0% | 143.7 | 172.0 |
| 16,384 (actual run) | 414 | 100.0% | 76.4% | 155.5 | 159.8 |

At 4,096 tokens, the model's observed successful answers account for 409 of 414 passes and the estimated time saving is 22.0 minutes (14.2%); estimated correct/hour increases by 15.1%. At 2,048, 396 successes remain and the estimated time saving is 34.1 minutes (21.9%); estimated correct/hour increases by 22.5%. These are **counterfactual approximations, not measured smaller-budget runs**. A different cap can change generation behavior; different samples may succeed or fail. The estimates do not represent end-to-end agent productivity.

Conditional accuracy also falls with observed output length (58/62 = 93.5% below 512 tokens versus 2/10 = 20% at 8,192–16,384). Task difficulty, dataset mix, censoring and sampling can account for this association. This does not show that longer reasoning causes errors. A length signal alone does not determine when a particular task is hopeless.

Reproduce the table using [scripts/retrospective_budget.py](../scripts/retrospective_budget.py).

## Proposed policy for supervised local agents

Use a cloud or other capable supervisor to define bounded tasks and acceptance tests. The local worker is responsible for implementation and verification within authorized scope. The supervisor decides whether to accept, narrow, retry, switch models or solve directly.

| Assignment class | Initial cumulative generated-token allowance |
| --- | ---: |
| Routine transformations, extraction, simple functions | 2,048 |
| Standard bounded programming/debugging | 4,096 |
| More complex, decomposable algorithms or implementation steps | 8,192 |
| Exceptional tasks | 16,384 or higher only with explicit supervisor authorization |

These are provisional defaults for bounded units of work, not entire multi-file Unreal features. The single-turn EvalPlus results motivate the starting thresholds but do not calibrate an agent using tools or long contexts. Re-evaluate after NVFP4 and agent-specific experiments.

### Enforcement and handoff

1. Define each task's scope, permitted working directory/tools, tests, budget and wall-clock deadline before delegation. Use isolated worktrees/scratch directories and least-privilege permissions. Keep unrelated files and secrets outside the worker's scope.
2. Count generated tokens including reasoning and tool-call output across **all model requests in the task** (not input tokens or external tool output). Use per-request generation limits as well as a cumulative ceiling. Reserve room within the ceiling for a final response/tool call where the interface allows. Splitting a task or requesting a retry must not silently reset the parent budget. Track separately the cost of authorized extensions.
3. Inspect installed Magnitude/Codex interfaces. Use supported request limits, streaming/cancellation or a wrapper with verified token accounting. If only post-request usage is available, enforce at request boundaries and report possible overshoot; never describe that as a hard live cutoff. Missing usage or unsupported cancellation should trigger conservative wall-clock/request-count safeguards and a clear enforcement-status log. Do not invent configuration flags.
4. Require independent tests, including boundary cases and invalid inputs where relevant. Original MBPP alone missed 86 expanded-test failures. Treat an agent's assertion of correctness as a claim, not an acceptance test. No automatic merges of unverified changes.
5. Escalate on budget exhaustion, deadline, repeated identical failed commands/test failures, lack of measurable progress, requests for unauthorized access, ambiguous specifications or unsafe actions. Suggested initial repeated-failure guard: two materially identical failed repair attempts without progress; validate this empirically. A supervisor can intervene sooner when there is clear evidence of a problem.
6. On stop, cancel safely and confirm the worker has stopped before making concurrent changes. Preserve partial diffs, test outputs, task objective, remaining issues, token/time usage and cancellation status. Do not rely on the worker to generate a summary after a hard cutoff: the harness must capture the evidence independently.
7. Return structured status such as complete, needs_review, budget_exhausted, stalled, blocked, cancelled or verification_failed. The supervisor receives a concise handoff with paths to artifacts, not necessarily the entire reasoning trace. It may provide a targeted hint, split the problem, grant an explicit new budget, change model, or implement itself. Record all costs against the original task.
8. Keep configuration and logs versioned. Record model ID/revision, task class, context and sampling, local tokens/time, tool/verification time, escalation reason, cloud usage where available, final outcome and human review. Avoid sensitive or unrelated data in logs intended for publication.

Measure accepted, independently verified work per wall-clock hour and cloud-supervisor tokens/cost per accepted task, not just decode throughput. A policy that maximizes local passes/hour could still be a poor system policy if it generates too many expensive escalations.

### Implementation handoff for a supervising agent

- Inspect the actual local worker interfaces and existing development conventions before changing them.
- Implement a configurable budget controller in an isolated test workspace; exercise success, cutoff, multiple tool calls, unknown usage, cancellation, repeated failures and recovery of partial work.
- Verify that cancellation stops further requests and writes; document any enforcement gaps.
- Add reviewed conventions to the development project's AGENTS.md and keep numeric budget settings in separate configuration. Do not modify a running benchmark or its frozen settings.
- Pilot on small reversible assignments with independent tests before applying it to production code or Unreal assets. This repository proposes the policy; it does not implement or enforce it.

## Follow-up experiment

After completing the paired IQ3/NVFP4 baseline, freeze a deterministic representative subset (or the entire suite) before seeing new results. Keep model identity, prompts, grader, seed policy, task IDs, context, sampling and inference engine comparable. Test:

| Condition | Reasoning effort | Output allowance |
| --- | --- | ---: |
| Current baseline | High | 16,384 |
| Bounded | High | 4,096 |
| Economical | Low | 4,096 |
| Additional sensitivity | High | 2,048 and/or 8,192 |
| Adaptive | Low initially, escalation if needed | Explicit cumulative budget |

Use multiple seeds or replicates if affordable; report confidence intervals and paired outcomes. Distinguish first-attempt pass@1 from final success after feedback, retries or supervisor assistance. For adaptive experiments separately account for local computation, cloud tokens/cost, verification time and total wall-clock time. Include an isolated multi-file/tool-using task set as a separate evaluation; short Python functions do not measure sustained coding-agent competence.

Do not retroactively replace original benchmark answers or scores. The full NVFP4 comparison will be a separate report, and the suggested thresholds may change. This analysis and proposed policy were AI-assisted and reviewed against published task-level results; no new model generation or grading was performed for this note.
