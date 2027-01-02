We are planning an assistant for our support team. It shall have the twelve tools in `tools.json`. Please decide how many agents we need and which of them gets which tools, and write `agents.json`:

```json
{"agents": {"<name of the agent>": ["<tool>", "<tool>"]}}
```

Every tool goes to exactly one agent. Each further agent costs us money and time, so take no more than necessary. Our head of security is going to look at the result.
