# Game development workflow

## Tool selection

Use scripts and existing tools for deterministic searches, moves, conversions and validation. Use a local model for bounded semantic tasks and small independently testable changes when preparation and review are worthwhile. Cloud Codex handles architecture, ambiguous requirements, cross-file debugging, creative decisions and integration.

Prefer **Basalt-Ada with the official Qwen4-35B-A3B NVFP4 pack and DFlash2** for compatible local workloads. Use reasoning off as the first attempt for bounded coding, based on the earlier Qwen comparisons. Use a deliberate reasoning mode for a clearly specified reasoning-heavy assignment. The new [Basalt pilot](../reports/basalt-freefall-20261219.md) measured 58.44 versus 236.80 seconds for seven requests and equal expanded-test outcomes on four coding tasks. Keep independent acceptance and preserve the runtime, pack, context, actual native token count and mode in the receipt. The official Basalt pack is a different quantization mix from Magnitude's NVFP4 GGUF; accuracy equivalence remains unestablished.

The [independent performance and full EvalPlus validation](../reports/basalt-validation-20261219.md) measured 257.3 externally estimated decode tokens/s with DFlash2 across three complete panel rounds. On the full 542-task suite, Basalt off passed 445 expanded tests in 16.1 request minutes, compared with 413 in 48.6 minutes for high reasoning. The off condition is the default for compatible bounded Qwen coding. High reasoning is a targeted repair or difficult-task option when an independent test supplies a specific reason to use it. A retrospective selection on original-test failure would have called high on 41 task IDs and added 17 expanded passes. Actual diagnostic repairs under the production token budget remain unmeasured. Mellum Thinking had the highest standalone expanded point estimate (456), and Mellum Instruct the highest observed expanded correct/hour (1,891). Choose alternate workers when the verified task interface or acceptance evidence warrants it.

The earlier FirstBreath pilot favored NVFP4 (4/6 accepted including one supervisor correction versus Mellum 1/6). The pilots differed in runtime, budgets and supervision, and the sample was small. Ollama with Mellum Instruct or Thinking and the existing Magnitude deployment remain options for unsupported models or verified tool paths. Use direct local assistance through Basalt when its interface supports the task. Model-specific multi-tool controllers must be verified with the selected runtime before production use.

## Delegation

Give a short objective, relevant source and interface, permitted files and a concrete acceptance check. If explaining the solution requires most of the work, implement directly. Use an isolated scratch snapshot with restricted tools and paths. Preserve unrelated work and keep integration and publishing with the supervisor.

Run independent checks appropriate to the change, including behavioral or visual tests when needed. Permit one focused repair when a useful patch and specific failure justify it. Stop early on unchanged failures, absent progress or broken tools. Preserve partial work and confirm the worker has stopped before takeover. The existing 8,000 combined generated-token ceiling and 4,000-token progress check apply to the established FirstBreath worker protocol.

Start Basalt using the measured native Ada release on loopback. Prefer RAM PLE when sufficient physical memory is available; direct SSD PLE is a tested lower-memory alternative. Use 32,768 as the tested context ceiling and trim input to the relevant evidence. The exact-retrieval probes passed at 4K and 8K and failed at 16K and 32K. Keep one large model loaded at a time and unload before competing GPU work. Use the native OpenAI cloud connection for the supervisor and an explicitly separate local endpoint for delegated requests.

## Evaluation

Record preparation, execution, review, repair and supervisor effort for naturally occurring assignments. Distinguish independent passes from assisted results. Count failed attempts. Estimate direct-work costs explicitly when unmeasured.

Keep repetition detection out of production for now. The [retrospective study](../reports/repetition-20261217.md) found automatic text stops would interrupt many eventual passes. Use actual test progress and unchanged failures to guide early takeover. No new model benchmark is required for routine work.

See the [pilot report](../reports/firstbreath-tool-pilot-20261214.md) and [supervision history](../methodology/mellum-supervision.md).
