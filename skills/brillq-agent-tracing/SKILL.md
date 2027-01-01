---
name: brillq-agent-tracing
description: Instruments agent systems with OpenTelemetry following the GenAI semantic conventions, so every task is one trace with agent, model and tool spans, token usage, errors and costs that any observability backend can show. Decides what content to record, propagates context across agents and services, and checks exported traces for missing or wrong attributes with brillq-signal. Use when adding observability to an agent, before going to production, or when traces exist but cannot answer what a run cost or why it failed.
license: Apache-2.0
compatibility: The check uses brillq-signal (pip install git+https://github.com/brillQ-today/brillq-signal) on traces exported as OTLP JSON. Python 3.10 or newer.
metadata:
  author: brillQ
  version: "0.1.0"
---

# Tracing agents

Without traces, a failed or expensive run cannot be explained. Instrument from the first prototype, follow the GenAI semantic conventions so any backend can read the data, and check the traces like code.

## Workflow

Work through the steps when you build a whole system. For a single function or a fix, take only the parts that apply to it, and write no documents that nobody asked for.

- [ ] 1. One trace per task
- [ ] 2. The right span for each operation
- [ ] 3. Required attributes on every span
- [ ] 4. Decide about content
- [ ] 5. Propagate context
- [ ] 6. Check exported traces in CI

### 1. One trace per task

Start a root span when a task arrives and end it when the result is delivered. Everything the task causes, in every process, becomes a child of it. Record the task identifier and the user or tenant (as a pseudonymous id) on the root span.

### 2. The right span for each operation

| Operation | Span name | Kind |
|---|---|---|
| model call | `{gen_ai.operation.name} {gen_ai.request.model}`, for example `chat model-x` | CLIENT |
| agent invocation | `invoke_agent {gen_ai.agent.name}` | CLIENT for a remote agent, INTERNAL in process |
| tool execution | `execute_tool {gen_ai.tool.name}` | INTERNAL |
| embeddings | `embeddings {gen_ai.request.model}` | CLIENT |
| MCP call | `{mcp.method.name} {target}`, for example `tools/call get_weather` | CLIENT or SERVER |

Use the instrumentation library of your SDK or framework where one exists; add spans by hand only for what it misses (often tool execution and agent boundaries). Run `brillq-signal conventions` for the full list of span types and name templates.

### 3. Required attributes on every span

- Model calls: `gen_ai.operation.name`, `gen_ai.provider.name`, `gen_ai.request.model`, and when available `gen_ai.response.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `gen_ai.response.finish_reasons`.
- Tool executions: `gen_ai.operation.name` (`execute_tool`), `gen_ai.tool.name`, and `gen_ai.tool.call.id` when the model supplied one.
- Agents: `gen_ai.agent.name`, and `gen_ai.conversation.id` when you have one.
- Failures: set the span status to error and record `error.type` (exception class or error code). A failed span without `error.type` cannot be grouped. Leave the status of a successful span unset.

Record numbers as numbers: a token count that is sent as text or as `17.7` is wrong. Use `gen_ai.provider.name`, not the deprecated `gen_ai.system`. Cost is not a convention attribute: compute it from the token counts and your price table, in the backend or as your own attribute.

### 4. Decide about content

Prompts, outputs, system instructions, tool arguments and tool results (`gen_ai.input.messages`, `gen_ai.output.messages`, `gen_ai.system_instructions`, `gen_ai.tool.call.arguments`, `gen_ai.tool.call.result`) are opt-in, because they contain personal data and secrets. Decide per environment and write it down:

- Development: record content, keep it a short time.
- Production: off by default; record for a sample, or store content elsewhere and keep only a reference (`gen_ai.input.messages_ref`); never record credentials or payment data.

### 5. Propagate context

Pass the W3C trace context (`traceparent`) on every call between services and agents: HTTP headers for remote agents and MCP over HTTP, message metadata for queues. Otherwise a multi-agent run falls apart into unrelated traces and no one can follow a failure from the orchestrator to the worker that caused it.

### 6. Check exported traces in CI

Export a trace of a test run as OTLP JSON and check it:

```bash
brillq-signal check traces.json
brillq-signal check traces/*.json --strict --min-completeness 80 --min-correctness 100     # fails the build below them
brillq-signal check traces.json --markdown >> "$GITHUB_STEP_SUMMARY"
```

It checks required and recommended attributes per span type, types and known values, deprecated names, misspelled attribute names, span names and kinds, failed spans without `error.type`, recorded content (as a privacy note) and trace structure (missing parents, tool spans outside any agent, resources without `service.name`). It gives two scores: completeness (is everything there that the conventions ask for?) and correctness (does what is there have the right name, type and value?). Every finding names its repair after `fix:`. Make it in the code that records the span, never in the exported file. Fix errors first, keep correctness at 100 and raise `--min-completeness` over time.

A program that uses the OpenTelemetry SDK, by itself or through a framework, can be checked in a test without an export:

```python
from brillq_signal.otel import Checker

provider.add_span_processor(checker := Checker())     # the TracerProvider of the program
run_the_agent()
assert checker.report().errors == [], checker.report()
```

For hand-made spans without the SDK:

```python
from brillq_signal import lint_span, make_span

span = make_span("chat model-x", recorded_attributes, kind="client")
findings, _ = lint_span(span)
assert [f for f in findings if f.level == "error"] == []
```

## What the traces answer

Check that the traces answer these questions before calling the work done: cost and tokens per task and per agent; which tool fails most and with which `error.type`; where the time goes; which runs looped (the same tool span repeated with the same arguments). Use them for budgets (`brillq-fuse replay trace.json` reads OTLP JSON) and failure analysis (skill `brillq-agent-failure-analysis`).

## Gotchas

- Provider names are fixed values (`openai`, `anthropic`, `aws.bedrock`, `azure.ai.openai`, `gcp.gemini` and others). Free text breaks grouping; `brillq-signal` reports unknown values.
- Streaming responses report usage at the end of the stream. End the span after the last chunk, or the token counts are missing.
- Retries inside an SDK can hide several calls in one span. Record each attempt, or at least the attempt count.
- Sampling that keeps 1% of traces keeps 1% of failures. Keep all traces with errors (tail-based sampling) and sample the rest.
- Span attribute limits in the SDK (count and length) silently truncate long content. Raise them only where content recording is on.
