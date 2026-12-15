# Mellum supervision for repository development

Cloud Codex owns architecture, task selection, the specification, verification and integration. JetBrains Mellum2.1 Instruct Q4_K_M on Ollama is the default local implementer. The secondary worker is the separately trained JetBrains Mellum2.1 Thinking Q4_K_M checkpoint on Ollama using its embedded GGUF chat template. Qwen and Magnitude are retained as historical configurations outside the routine worker rotation.

## Delegation and acceptance

1. Write one bounded contract with the existing source, exact interface, relevant API example, edge cases and a concrete example.
2. Assign a scratch snapshot to Instruct. It can read listed files, edit named artifacts and run a supervisor-authored development check in an offline sandbox.
3. Run the independent acceptance checks against the submitted revision. The supervisor reviews the source and the evidence before integration.
4. If a simple defect has a cheap correction, give Instruct one focused follow-up within the original budget. For more substantial failures, give Thinking the preserved work and targeted diagnostic feedback. A complex debugging task can start on Thinking directly.
5. Escalate to the supervisor when checks or the worker fail to produce adequate evidence. Preserve useful intermediate revisions for repair or integration.

The assignment has an 8,000-token combined generated allowance across local attempts with a progress check at 4,000. Reasoning, final text and tool call arguments count against the same allowance. The supervisor can stop earlier. The controller restricts writable paths, tool choices and executions independently of the model and preserves receipts for review.

## Evidence and open questions

- **Measured benchmark.** The [eight-configuration analysis](../reports/eight-way-reasoning-20261215.md) compares fresh, one-response Python tasks with no tool access. Its task hashes and request timings are available in [the public results](../results/eight-way-reasoning-20261215). The [reasoning audit](../reports/reasoning-expenditure-20261215.md) labels separately retokenized segments as estimates.
- **Retrospective fallback.** The fallback tables replay existing responses on matching task IDs after a simulated failure signal. They exclude model loads, switching, verification, and supervisor time. The expanded-test oracle is an upper-bound routing scenario.
- **Production hypothesis.** A short Instruct implementation and an independent check may use less supervisor time than an initial Thinking pass, while targeted Thinking may rescue more substantial defects. Test this on repository assignments and record accepted outputs, repair interventions, model residency and switching, inference, tests, and integration. Separate independent acceptance from supervisor-assisted success. The EvalPlus results do not measure those outcomes.

[Ollama chat API](https://docs.ollama.com/api/chat) · [Ollama tool calling](https://docs.ollama.com/capabilities/tool-calling) · [JetBrains Thinking GGUF](https://huggingface.co/JetBrains/Mellum2.1-12B-A2.5B-Thinking-GGUF)
