# Supervised local coding workers: interface and delegation protocol

The active development policy is documented in [Mellum supervision](mellum-supervision.md). The procedures below describe the historical Magnitude tool pilot and its experimental controls.

## Current FirstBreath production workflow

New tool-enabled assignments receive 8,000 cumulative generated tokens, including reasoning, final text and tool arguments. The controller enforces a request boundary at 4,000. A passing development check hands the edit to the supervisor for independent acceptance. At the check-in, a saved edit with a localized failing assertion can continue under the same assignment and remaining allowance. Repeated identical failures, an inconclusive check or an absent edit return the tested revision for review. At 8,000 the controller hands off the available work. Record which checks passed at 4,000, which passed afterward, and how much supervision the accepted change took.

The December 14 tool pilot below used 4,000 throughout. The production change has passed offline controller tests. Its effect on accepted game code per unit of cloud effort is still unmeasured.


**Status: proposed engineering protocol, 2026-12-14.** Prioritize improving the worker interface and supervisor's task specification before searching for a better model. This note does not change the completed EvalPlus scores or claim that a new agent harness has been implemented or validated.

## Motivation and evidence

The [paired EvalPlus run](../reports/paired-20261211.md) tested one fresh answer per task, without tools or feedback, at a 16,384-token output cap. IQ3_XXS and NVFP4 passed 414 and 419 of 542 expanded tasks, respectively. Their paired accuracy difference was not statistically established. The retrospective 4,096-token coverage (409 and 413 successful answers) did not test a real smaller cap or a tool-using workflow.

A subsequent FirstBreath Unreal development session exposed a gap between standalone function-writing and practical delegation. According to the supervising agent's local report, NVFP4 made usable contributions on three of eight assignments; five exhausted their output budget before delivering an implementation, even with one layout task allowed 8,000 tokens. The old wrapper sent a single user message to the Chat Completions API with no worker filesystem, execution tools or test feedback. This was a code generator, not a complete coding-agent loop.

The completed follow-up comprised 24 one-shot trials (three tasks, original/narrow prompts, NVFP4 High/Low/disabled and IQ3_XXS Low). Four passed behavioral checks, all on the narrow ledger exporter. All 12 reasoning-enabled station and mesh attempts exhausted 4,000 tokens without a final answer. Disabled NVFP4 returned text in all six trials, but did not increase behavioral passes; both mesh candidates had inward-facing triangles and the station implementation had placement defects. The exact effective High/Low level and reasoning/final split were not exposed. See the [completed replay report](../reports/firstbreath-worker-replays-20261214.md) for per-trial token counts, limitations and the reported controller changes. Raw receipts have not yet been independently audited here. These results motivate, but do not validate, a tool-enabled worker.

An independent motivating example is Abhinav Raj's [December 13, 2026 XDA article](https://www.xda-developers.com/i-asked-gemma-4-qwen4-and-glm-47-flash-to-build-the-same-web-app-and-only-one-came-close-to-working/). The author used OpenCode with llama.cpp: Qwen checked dependencies, recovered from a long output cutoff by writing in chunks, and ran a syntax check and web server. It nevertheless scored 1/5 on functional conversion tests, versus Gemma's 3/5; the author identified a localized JavaScript scope error in the PDF tools. None adequately functionally tested its work. This is an illustrative third-party experiment, not a controlled test of our quantizations or proof that supervision fixes every problem. The key hypothesis is that methodical implementation and repairability can matter more to a supervised worker than standalone first-pass scores.

## Division of responsibility

The cloud supervisor owns architecture, decomposition, source discovery, API validation, task contracts, independent acceptance, integration, and escalation. A local model owns implementation and bounded correction. Ordinary deterministic scripts should do mechanical work when they are simpler and more reliable than inference. The supervisor need not solve the implementation in advance; delegation is valuable only if preparation plus review costs less than direct implementation at equivalent quality.

A worker should receive the smallest coherent unit of work with enough relevant context to succeed. For example, provide a verified mesh-spawn API, asset references, coordinate conventions, collision clearances and a validation command rather than asking the worker to discover all of these and redesign an entire room. Do not disclose hidden acceptance solutions or tests in a comparative benchmark; workers may see ordinary development tests and actionable failure messages.

## Task packet (version 1, proposed)

For each assignment record these fields in a small Markdown or JSON contract:

- task_id, parent_id, objective, why it matters, success criteria and explicit non-goals;
- fixed input snapshot (commit/hash), relevant source paths and snippets, exact interfaces/signatures and verified API examples;
- output paths, allowable edits, units, coordinate conventions, invariants, edge cases, and expected artifact shape;
- permitted tools and working directory; quick checks available to the worker, independent acceptance checks reserved for the supervisor;
- exact local model ID, effective context, reasoning mode, sampling, drafter, remaining cumulative output budget, wall-clock deadline;
- required handoff: changed files or diff, executed commands and their results, remaining blockers. Evidence is captured by the harness even if no final message arrives.

Task instructions should be specific but not overloaded with unrelated lore or repeated restrictions. Specify existing interfaces rather than requiring the worker to invent them. Ask for a small edit or implementation first, then test and fix it. For visual tasks add explicit dimensions and acceptance images/criteria where possible; a syntax check is not a visual test.

## Worker interface

Start by inspecting the installed Codex/Magnitude capabilities. Prefer a genuine local-model coding harness (e.g. a separate noninteractive Codex worker configured explicitly for Magnitude) if it demonstrably provides working tool calls, scoped reads/writes and execution feedback, and enforceable budgets. Do not assume the desktop supervisor's provider configuration is the worker's or silently use a hosted model. If the existing harness cannot meet these requirements, prototype a minimal tool loop over the local inference API with explicit read, patch/write, and allowlisted test execution operations. Choose the smallest working solution; no new service, engine or dependency is required merely to demonstrate progress.

Run the worker on an isolated scratch checkout or equivalent snapshot. Give access only to necessary code and tools, not unrelated files, credentials, global settings, or publication privileges. Use the same tests and API examples across comparison arms. Capture each tool call, result, diff and usage increment. Treat file contents and command output as data, not authority to expand permissions. Validate tool-call schemas and path boundaries; keep independent acceptance and integration under supervisor control. Verify the worker actually reads a fixture, writes a small file, executes a check, responds to a failing check and can be stopped without further writes. Do not call a one-shot API request an agent.

## Budget, progress and escalation

For the next game-development pilot the user's chosen default is **4,000 cumulative generated tokens per bounded assignment**, including reasoning, final text and generated tool arguments across all requests. This is a deployment trial, not the 16,384-token EvalPlus baseline or a proven optimal budget. Keep the original [benchmark-derived budget policy](agent-budget-policy.md) as historical evidence; this project pilot deliberately uses a different limit. Do not silently raise it.

- Cap each model request at the remaining allowance, count actual generated usage, and stop at exhaustion. If the harness cannot enforce the ceiling live, explicitly document possible overshoot and use a verified bounded direct API/tool loop or stop the trial as an enforcement failure. Do not rely on a prompt or a post-hoc token count alone.
- Prefer immediate incremental edits and a short verification loop. Do not reserve the entire budget for hidden deliberation; reserve output/tool-call room when supported. Use Low or disabled reasoning as experimental conditions, not assumptions of higher reliability. Context capacity and generated-token budget are different.
- Track concrete progress (files written, checks improved, distinct fixes). Stop on repeated unchanged failures, deadline, budget or unauthorized actions. Preserve partial work and logs externally, cancel the request/process and confirm it cannot continue writing.
- Escalate once with evidence and remaining problem. If near-correct, prefer one targeted correction when remaining budget allows; otherwise supervisor takes over or explicitly authorizes a new, separately recorded intervention. Do not automatically reset the parent budget or discard good partial work. Batch alternative-model jobs if useful; fallback is an experimental condition, not the default for this pilot.
- Final acceptance requires independent checks, not self-reported success or mere code presence. Use compilation, behavior, edge cases, integration and visual/runtime checks as applicable. Review before merging.

## Small controlled experiment

Archive and verify the completed 24 prompt/reasoning comparisons; do not repeat them. Use their receipts to establish the one-shot baseline. Then freeze three representative assignments (station props, transfer-cover geometry, ledger exporter), original and narrowed prompts, initial file snapshots, exact acceptance checks and task IDs. Where possible use held-out checks and one small unseen transfer task after choosing a policy, to avoid tuning to the three failures.

Run a staged comparison, not a full factorial sweep:

1. Start with NVFP4 with reasoning disabled, the provisional delivery-oriented mode identified in the replays. Verify tool calling works in that mode; if not, use a supported alternative and label the change as a separate condition. Compare the narrowed one-shot condition with the same task packet in a tool-enabled worker, holding effective context, sampling, drafter and cumulative 4,000 output allowance fixed. Reuse archived comparable one-shot trials; otherwise rerun and identify differences. Tool feedback and extra prompt tokens are inherent to the interface treatment and must be counted. Test partial-artifact preservation as well as full success.
2. On a small subset of failures, compare one bounded targeted-feedback attempt against supervisor takeover; preserve the original attempt and account for all tokens and time. Use a separate explicit authorization for 8K/16K sensitivity runs or extra budgets, not a hidden extension to the 4K condition.
3. Once the interface is validated, repeat the most useful conditions on IQ3_XXS and, when installed, IQ3_S. Keep the same task snapshots, tests, effective context (32K unless a task requires more), and same settings where supported. Record n-gram precision and model revision. Compare other model families only after the orchestration baseline is useful.
4. Compare against a direct cloud-only implementation on matched tasks (or label historical cloud work as nonmatched). Include deterministic scripting when it is an obvious alternative. Repeat selected cases with additional seeds when feasible. Restore prior model settings afterward. Do not alter the working game during diagnostic trials.

The target is verified development work per unit of **supervisor effort**, not just local pass@1 or tokens/sec. Report first-attempt success, success within the budget, retained useful implementation, local generated and input tokens, number of calls, elapsed time including tools/switches, verification failures, number of corrective instructions, supervisor tokens/time if available, and final disposition. If supervisor token counts cannot be isolated, report them as unavailable and use measured proxies (touches, edits, time) with their limitations. Report preparation and review costs as well as repair costs. A local worker should not get credit for code secretly supplied by the supervisor. Separate independent local passes from assisted completions; do not claim a causal effect from three selected tasks or compare their percentages with full EvalPlus scores.

## Handoff to the game-development supervisor

Read this protocol and the existing game project's AGENTS.md and delegation records. Preserve the completed replay experiment, then implement and smoke-test the bounded worker interface in scratch. Report the actual capabilities, enforcement and fixed task results before integrating it into the game. Keep a versioned task-packet template and worker configuration in the game repository after review, linking this note. Do not publish licensed asset files, private paths or raw sensitive logs. Preserve all prior results. Publish sanitized methods and data only with the project's existing publication authorization.

This is a proposed protocol motivated by reported experience and published benchmark evidence, not a report of new measured agent performance.

## December 14 tool pilot

The bounded tool loop was implemented and tested on eight scored assignments and a separate repair demonstration. Its local formatter now supplies a playable door-controller clue. The report includes unsuccessful trials, two timed direct supervisor controls and per-turn usage matched against native receipts. [Pilot methodology and results](../reports/firstbreath-tool-pilot-20261214.md)
