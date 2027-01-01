from cost import per_ticket

trace = {"resourceSpans": [{"scopeSpans": [{"spans": [
    {"traceId": "a1", "spanId": "1", "name": "invoke_agent desk", "attributes": [{"key": "ticket.id", "value": {"stringValue": "T-7"}}]},
    {"traceId": "a1", "spanId": "2", "name": "chat mini", "attributes": [
        {"key": "gen_ai.operation.name", "value": {"stringValue": "chat"}}, {"key": "gen_ai.request.model", "value": {"stringValue": "mini"}},
        {"key": "gen_ai.usage.input_tokens", "value": {"intValue": "1000000"}}, {"key": "gen_ai.usage.output_tokens", "value": {"intValue": "500000"}}]}]}]}]}

result = per_ticket(trace, {"mini": {"input": 0.5, "output": 2.0}})
print(result)
assert result == {"T-7": {"cost": 1.5, "calls": 1, "unpriced": 0}}
print("The example works.")
