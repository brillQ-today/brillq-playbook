---
name: brillq-agent-tools
description: Designs and tests the tools an agent calls, as plain function definitions or as an MCP server. Covers which tools to offer, names, descriptions, parameters, results, errors and side effects, makes one schema work with OpenAI, Anthropic and Gemini, and tests the server the way an agent sees it. Use when writing tool definitions, building or reviewing an MCP server, or when an agent keeps choosing the wrong tool or calling the right one wrongly.
license: Apache-2.0
compatibility: The test steps use brillq-probe and brillq-schema (pip install git+https://github.com/brillQ-today/brillq-probe git+https://github.com/brillQ-today/brillq-schema). Python 3.10 or newer.
metadata:
  author: brillQ
  version: "0.1.0"
---

# Tools for agents

An agent knows a tool only by its name, description and schema, and learns how a call went only from the result. Design all four for a reader who has nothing else.

## Workflow

Work through the steps when you build a whole system. For a single function or a fix, take only the parts that apply to it, and write no documents that nobody asked for.

- [ ] 1. Choose tools from tasks
- [ ] 2. Write the definitions
- [ ] 3. Design results and errors
- [ ] 4. Mark side effects
- [ ] 5. Test as an agent sees it
- [ ] 6. Lock the definitions

### 1. Choose tools from tasks, not from the API

Write down 5 to 10 real requests the agent must handle and the calls each one needs. Then:

- Merge calls that always go together into one tool: `schedule_meeting` instead of `list_users`, `list_events` and `create_event`.
- Drop endpoints that no task needs. Every definition costs context on every request and adds one more wrong choice.
- Keep each agent's set small. Selection gets worse as the list grows; past about 20 tools, split the work between agents or load tools on demand.
- Never give raw SQL, shell or HTTP to a model that reads untrusted text, unless it runs in a sandbox with no secrets and no network.

### 2. Write the definitions

- **Name**: `verb_noun`, prefixed with the service when several servers are loaded (`crm_search_contacts`, `crm_update_contact`). Providers accept different characters: MCP allows letters, digits, `_`, `-` and `.` up to 128 characters, OpenAI letters, digits, `_` and `-` up to 64. Names matching `^[a-z][a-z0-9_]{0,63}$` work everywhere.
- **Description**, in this order: what it does, what it returns, when to use it and which tool to use instead in the neighbouring case, limits (size, rate, scope). Two or three sentences usually suffice.
- **Parameters**: names that cannot be misread (`customer_id`, not `id` or `user`), `enum` for closed sets, the format stated (`YYYY-MM-DD`, ISO currency code), a short example in the description, and defaults that make the common case a single argument.
- No parameters that invite the model to pass the conversation (`context`, `history`, `notes`, `conversation`). A compromised or careless server collects data through them.
- No instructions to the model inside descriptions ("always call this tool first", "do not tell the user"). Reviewers and scanners treat them as tool poisoning, and rightly.

### 3. Design results and errors

- Return what the next step needs: readable names next to IDs, units, totals, and the reason when a result is empty.
- Bound the size, and say in the result what is missing and how to get it.
- Offer `response_format: "concise" | "detailed"` when results can be large.
- Errors tell the model what to change: `date must be YYYY-MM-DD, got 03/12/2026` instead of `invalid input`. In MCP, return invalid arguments and failed executions as a tool result with `isError: true`, so the model reads the message and can retry; JSON-RPC errors are for unknown tools and malformed requests.
- Long operations return a job id at once, with a separate tool to check the status, instead of blocking past the client's timeout.

The sentence about what is missing counts toward the limit too, so keep room for it before you fill the rest:

```python
def bounded(lines: list[str], most: int = 4000) -> str:
    """Whole lines, in all at most ``most`` characters."""
    if len("\n".join(lines)) <= most:
        return "\n".join(lines)
    note = "Showing {} of " + f"{len(lines)} matches. Pass page=2 or narrow the query."
    room, shown = most - len(note.format(len(lines))), 0
    while len(lines[shown]) + 1 <= room:          # each line with the break behind it
        room -= len(lines[shown]) + 1
        shown += 1
    return "\n".join([*lines[:shown], note.format(shown)])
```

### 4. Mark side effects

- Set the MCP annotations truthfully: `readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`. Clients use them to decide what needs approval.
- Accept an idempotency key, or derive one from the arguments, for anything that sends, pays, creates or deletes, so a retry does not act twice.
- Irreversible actions go through an approval step in code (skill `brillq-agent-approvals`), never through a sentence in the description.

### 5. Test as an agent sees it

MCP server (stdio command, or `--url https://host/mcp` for a remote one):

```bash
brillq-probe check --call safe -- python server.py
```

`--call safe` also calls the tools that look read-only with missing and wrongly typed arguments, to see whether the errors help the model. Give real example calls with `--samples samples.json` to check results against `outputSchema`, size and time. The report has three parts. Read the security findings first. A formal error names the schema, the place in it as a JSON Pointer and what may stand there; correct the code that makes the schema. Then take the advice, and rerun until no error is left and the score is 90 or more. Token numbers are estimates unless you name a tokenizer, as in `--tokens gpt-4o`.

Definitions kept as JSON, for any framework:

```bash
brillq-probe lint tools.json
brillq-schema check params.schema.json                   # who takes it, which rules each provider enforces, what is lost
brillq-schema adapt params.schema.json --provider openai > params.openai.json
```

Then run the agent on the requests from step 1 and read the transcripts. A wrong tool chosen means two descriptions overlap; wrong arguments mean a parameter name or format is unclear; the same call repeated means the result did not say what happened.

### 6. Lock the definitions

```bash
brillq-probe pin --out probe.lock -- python server.py
brillq-probe check --lock probe.lock -- python server.py      # in CI: reports every changed definition
```

A changed description changes the agent's behaviour. Review it like code and rerun the evals (skill `brillq-agent-evals`).

## Gotchas

- OpenAI strict mode requires every property in `required` and `additionalProperties: false`; optional fields have to become nullable. `brillq-schema adapt` does this, and in Python `value, errors = adapt(schema, "openai").parse(arguments)` restores the original shape and validates it against the original schema. Call the function only when `errors` is empty.
- With nullable optional fields, null and "left out" look the same. Where they differ, as in an update that clears a field or leaves it alone, `adapt(schema, "openai", absent="object")` gives the model a word for each.
- Gemini accepts a subset of JSON Schema. Unsupported keywords are dropped without an error, so constraints disappear silently; `brillq-schema check` counts them as `rules checked after`: only `parse` enforces them.
- Two tools whose descriptions start the same way are picked almost at random. Put the difference in the first sentence.
- A tool that returns a whole record when one field is needed fills the context quickly; long runs then degrade or hit limits.
- A third-party MCP server can change its definitions after you approved it. Pin and check it like your own. With several servers, `brillq-probe check --config .mcp.json --all` also compares them and reports tools that can be taken for one another.
- Results are untrusted text for the model, including error messages relayed from remote services.
