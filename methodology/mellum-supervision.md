# Local-model supervision for repository development

**December 19 update.** The [current development workflow](../workflows/game-development.md) favors Basalt-Ada for compatible local workloads after the [runtime and desktop pilot](../reports/basalt-freefall-20261219.md). The policy below records the December 16 Mellum supervision configuration and its established acceptance discipline.

**Operating policy as of 2026-12-16.** Cloud Codex owns architecture, task selection, specification, verification and integration. Local inference is an optional technical-assistance tier; the default local model, when a task warrants delegation, remains JetBrains Mellum2.1 Instruct Q4_K_M on Ollama. Mellum2.1 Thinking Q4_K_M (embedded GGUF renderer) is a targeted alternative, not an automatic second attempt. Qwen NVFP4 is available for explicitly selected bounded tasks; other Qwen quantizations and Magnitude benchmark configurations remain historical unless separately requested. This policy change does not alter model settings, published scores, or claim a newly validated implementation.

## Task selection before model selection

Choose direct tools/scripts for deterministic operations. Prefer local inference for bounded semantic work: extracting source-attributed information, classifying or summarizing logs, drafting routine documentation, preparing structured data, and suggesting edge cases. Prefer reviewable intermediate artifacts over exploratory edits to working code. A local model's claims need verification; it does not establish facts or independently accept its own results.

Delegate narrowly specified code only when a starter or relevant source, known interface, allowed file scope, quick check and independent acceptance already exist or can be provided cheaply. Keep architecture, ambiguous requirements, cross-file debugging, integration, and decisions requiring expensive diagnosis with the supervisor. If preparing and reviewing a task costs as much as doing it directly, skip the local worker. Do not create work to fill the local allowance.

## Delegation and acceptance

1. Write one bounded contract with the existing source, exact interface, relevant API example, edge cases and a concrete example.
2. Assign a scratch snapshot to the selected worker. It can read listed files, edit named artifacts and run a supervisor-authored development check in an offline sandbox. For information-only tasks, prefer read-only access and a small structured return.
3. Run independent acceptance checks against the submitted revision or verify the returned evidence against source material. The supervisor reviews the result before integration. Workers do not merge or publish work, change unrelated files, or modify acceptance tests.
4. Check concrete progress early. Give at most one focused local repair when a useful partial artifact and a specific failing case make it likely cheaper than direct supervisor repair. Instruct or Thinking (or explicitly selected NVFP4) may receive that repair on the original remaining allowance. Stop rather than cascading if the first attempt produces no meaningful progress, repeats an unchanged failure, lacks working tools, or requires the supervisor to solve the implementation first.
5. On early stop, deadline, budget exhaustion or failed repair, preserve useful intermediate revisions and actual diagnostic evidence, confirm the worker cannot continue writing, and hand off to the supervisor. Independent acceptance remains required.

The assignment has an 8,000-token combined generated allowance across local attempts with a progress check by 4,000. Reasoning, final text and tool call arguments count against the same allowance. These are ceilings, not targets; the supervisor can stop earlier and must not reset the parent budget automatically. The controller restricts writable paths, tool choices and executions independently of the model and preserves receipts for review.

## Lightweight operational evaluation

Track roughly 20 naturally occurring eligible assignments during ordinary development rather than starting another general benchmark. Record task category and selection rationale, direct versus delegated route, model/runtime/settings, time spent preparing, executing, checking, reviewing and repairing, local and cloud usage when available, result of independent acceptance, supervisor interventions, and disposition. Include failed attempts and takeovers. Separate accepted independent local work from assisted completions, and measured cloud-only controls from estimated counterfactuals. If cloud usage is unavailable, mark it unavailable; time and intervention counts are imperfect proxies, not token savings. Review at equivalent quality whether the workflow reduces actual cloud effort. Do not force artificial assignments to reach the target count.

## Evidence and open questions

- **Measured benchmark.** The [eight-configuration analysis](../reports/eight-way-reasoning-20261215.md) compares fresh, one-response Python tasks with no tool access. Its task hashes and request timings are available in [the public results](../results/eight-way-reasoning-20261215). The [reasoning audit](../reports/reasoning-expenditure-20261215.md) labels separately retokenized segments as estimates.
- **Retrospective fallback.** The fallback tables replay existing responses on matching task IDs after a simulated failure signal. They exclude model loads, switching, verification, and supervisor time. The expanded-test oracle is an upper-bound routing scenario.
- **Revised production hypothesis.** Carefully selected technical-assistance tasks and small, testable implementations may reduce supervisor effort. Previous development pilots motivated conservative task selection, not an assumption that the strongest standalone benchmark performer is the strongest general-purpose agent. Evaluate on real assignments and record all costs. The EvalPlus results do not measure those outcomes.

[Ollama chat API](https://docs.ollama.com/api/chat) · [Ollama tool calling](https://docs.ollama.com/capabilities/tool-calling) · [JetBrains Thinking GGUF](https://huggingface.co/JetBrains/Mellum2.1-12B-A2.5B-Thinking-GGUF)
