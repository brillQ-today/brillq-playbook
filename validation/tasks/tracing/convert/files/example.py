from convert import to_current

trace = {"resourceSpans": [{"scopeSpans": [{"spans": [{"name": "chat mini", "attributes": [
    {"key": "gen_ai.system", "value": {"stringValue": "vertex_ai"}}, {"key": "gen_ai.usage.prompt_tokens", "value": {"intValue": 120}}]}]}]}]}

result, replaced = to_current(trace)
print(result, replaced)
assert result["resourceSpans"][0]["scopeSpans"][0]["spans"][0]["attributes"] == [
    {"key": "gen_ai.provider.name", "value": {"stringValue": "gcp.vertex_ai"}}, {"key": "gen_ai.usage.input_tokens", "value": {"intValue": "120"}}]
assert replaced == {"gen_ai.system": 1, "gen_ai.usage.prompt_tokens": 1}
print("The example works.")
