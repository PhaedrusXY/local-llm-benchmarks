# Game development workflow

## Tool selection

Use scripts and existing tools for deterministic searches, moves, conversions and validation. Use a local model for bounded semantic tasks and small independently testable changes when preparation and review are worthwhile. Cloud Codex handles architecture, ambiguous requirements, cross-file debugging, creative decisions and integration.

Prefer Qwen NVFP4 with reasoning off for bounded local coding. The FirstBreath pilot favored NVFP4 (4/6 accepted including one supervisor correction versus Mellum 1/6). The pilots differed in runtime, budgets and supervision, and the sample was small. Mellum Instruct remains an option for simple extraction, classification and straightforward transformations with cheap verification. Thinking is an optional targeted experiment.

## Delegation

Give a short objective, relevant source and interface, permitted files and a concrete acceptance check. If explaining the solution requires most of the work, implement directly. Use an isolated scratch snapshot with restricted tools and paths. Preserve unrelated work and keep integration and publishing with the supervisor.

Run independent checks appropriate to the change, including behavioral or visual tests when needed. Permit one focused repair when a useful patch and specific failure justify it. Stop early on unchanged failures, absent progress or broken tools. Preserve partial work and confirm the worker has stopped before takeover. The existing 8,000 combined generated-token ceiling and 4,000-token progress check apply to the established FirstBreath worker protocol.

## Evaluation

Record preparation, execution, review, repair and supervisor effort for naturally occurring assignments. Distinguish independent passes from assisted results. Count failed attempts. Estimate direct-work costs explicitly when unmeasured.

Keep repetition detection out of production for now. The [retrospective study](../reports/repetition-20261217.md) found automatic text stops would interrupt many eventual passes. Use actual test progress and unchanged failures to guide early takeover. No new model benchmark is required for routine work.

See the [pilot report](../reports/firstbreath-tool-pilot-20261214.md) and [supervision history](../methodology/mellum-supervision.md).
