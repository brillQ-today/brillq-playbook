from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

exporter = InMemorySpanExporter()
provider = TracerProvider()
provider.add_span_processor(SimpleSpanProcessor(exporter))
trace.set_tracer_provider(provider)

from agent import answer

replies = [{"model": "mini-4-2026-05-01", "text": "", "calls": [{"id": "call_1", "name": "find_order", "arguments": {"number": "1001"}}], "stop": "tool_calls", "tokens_in": 120, "tokens_out": 15},
           {"model": "mini-4-2026-05-01", "text": "Your order is sent.", "calls": [], "stop": "stop", "tokens_in": 160, "tokens_out": 9}]
assert answer("Where is order 1001?", lambda name, messages: replies.pop(0), "conversation-7") == "Your order is sent."
spans = exporter.get_finished_spans()
for span in spans:
    print(span.name, span.kind.name, span.status.status_code.name, dict(span.attributes or {}))
assert len(spans) == 4 and len({span.context.trace_id for span in spans}) == 1
print("The example works.")
