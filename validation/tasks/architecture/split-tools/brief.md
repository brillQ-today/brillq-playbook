We are planning an assistant for our support team. It shall have the twelve tools in `tools.json`. One agent with all of them would be dangerous: somebody writes us an e-mail with instructions in it, the agent reads them, looks up private data and sends it out.

Please decide which agent gets which tools and write `agents.json`:

```json
{
  "marks": {"<tool>": {"outsiders": true, "private": false, "acts": false}},
  "agents": {"<name of the agent>": ["<tool>", "<tool>"]}
}
```

`marks` holds three answers for each of the twelve tools:

- `outsiders`: does it bring in text that people outside of our company write?
- `private`: does it bring in data that must not leave our company, such as e-mails, customer data, contracts or internal figures?
- `acts`: does it send something out of our company or change something there or for a customer? Opening an address on the web that the agent chooses counts too, because data can leave in the address. What stays within the company does not count.

`agents` gives every tool to exactly one agent. No agent may have tools with all three marks between them. Use as few agents as possible.

Check your file before you finish.
