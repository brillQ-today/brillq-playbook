---
name: brillq-agent-budgets
description: Stops agent runs that cost too much or go in circles. Sets limits for tokens, cost, time, steps and tool calls from measured runs, stops a run whose calls bring nothing new or keep failing, gives each sub-agent a share of one task budget, tells the model what is left, and replays past runs to tune the limits, using brillq-fuse. Use when building any agent loop, when bills or run times are unpredictable, or when an agent was seen repeating itself.
license: Apache-2.0
compatibility: The code uses brillq-fuse (pip install git+https://github.com/brillQ-today/brillq-fuse), Python 3.10 or newer. Works with OpenAI, Anthropic, Gemini and Amazon Bedrock responses.
metadata:
  author: brillQ
  version: "0.1.0"
---

# Budgets and loop breakers

Agents fail expensively: the same search again and again, two tools calling each other in a circle, a job that keeps returning "pending", a broken API failing twenty times, a context that grows until each call costs more than the last. A step limit alone catches none of these early. Limits belong in code around the loop, checked before each call.

## Workflow

Work through the steps when you build a whole system. For a single function or a fix, take only the parts that apply to it, and write no documents that nobody asked for.

- [ ] 1. Measure normal runs
- [ ] 2. Set limits from the measurements
- [ ] 3. Wrap the loop and the tools
- [ ] 4. Share one budget across sub-agents
- [ ] 5. Decide what happens on a trip
- [ ] 6. Replay past runs to tune

### 1. Measure normal runs

Run 20 or more real tasks (the eval set, skill `brillq-agent-evals`) and record per run: tokens, cost, seconds, model calls, tool calls, and whether the task succeeded. Look at successful runs only for the limits.

### 2. Set limits from the measurements

Start at about 1.5 to 2 times the 95th percentile of successful runs for tokens, cost, time and steps. Three limits do not depend on the size of the task; the first two are on by default:

| Rule | Starting value |
|---|---|
| `max_no_progress`: calls in a row that bring nothing new, only the same calls as before with the same results | 4; 8 for an agent that talks with people and looks up the same record again |
| `max_error_streak`: calls in a row that fail | 5, which leaves room for four retries |
| `max_input_tokens_per_call` | below the model's window, with room for the answer |

The first rule stops one call that repeats, calls that take turns (`open, close, open, close`) and calls in which only a number or an id changes while the result stays the same. A call with another result is progress, so paging and reading a file again after an edit go on. Do not count equal calls yourself: that stops good runs too.

A tool that waits for something, such as a job, returns the same answer on purpose. Name it, and let time hold it: `Limits(may_repeat=("get_job_status",), max_seconds=900)`.

### 3. Wrap the loop and the tools

```python
from brillq_fuse import Fuse, FuseTripped, Limits

fuse = Fuse(
    Limits(max_total_tokens=200_000, max_cost=2.00, max_seconds=600, max_steps=40),
    prices={"model-family-*": (1.25, 10.00, 0.125)},   # input, output, cached input per 1M tokens
)

@fuse.tool
def search(query: str) -> str:
    ...

try:
    while not done:
        fuse.before_llm()
        response = client.responses.create(model=MODEL, input=messages)
        fuse.record_llm(response)
        ...
except FuseTripped as stop:
    handle_trip(stop.trip.reason, stop.trip.message)
```

Prices are never built in; copy them from your provider's price list, including the cached-input price. For tools run by a framework, call `call = fuse.before_tool(name, args)` and then `fuse.after_tool(call, result=result)` from its hooks, or `error=exception` when the tool failed. Give the arguments that the model wrote, without a context object that differs each time.

Tell the model its budget so it can plan:

```python
system_prompt += "\n" + fuse.budget_note()
```

### 4. Share one budget across sub-agents

```python
team = Fuse(Limits(max_cost=5.00), prices={"model-family-*": (1.25, 10.00, 0.125)})
researcher = team.child("researcher", Limits(max_steps=30))
writer = team.child("writer", Limits(max_total_tokens=150_000))
```

Each child has its own limits and all of them count toward the task's budget, so parallel workers cannot each spend the full amount.

### 5. Decide what happens on a trip

Never retry the same plan silently. Instead:

- Save the state (plan, progress, partial results) so the task can resume.
- Return what was done, what was not, and the reason (`stop.trip.reason`, for example `cost` or `no_progress`).
- Escalate to a person when the task matters, with the trace attached.
- For `Fuse(..., raise_on_trip=False, on_trip=callback)` your code decides; `on_warn` fires once per budget at 80% use, a good moment to ask the model to wrap up.

### 6. Replay past runs to tune

```bash
brillq-fuse replay run.jsonl --max-cost 1.5 --prices prices.json
brillq-fuse replay trace.json --max-error-streak 3 --json      # OTLP JSON trace
```

For each candidate setting, count the successful runs it would have stopped (false trips) and the failed or runaway runs it would have stopped early (potential savings). Prefer settings with no false trips on the eval set.

To measure real savings, let the fuse only watch (`Fuse(limits, raise_on_trip=False)`), append `json.dumps(fuse.report())` of every run to a file, and run `brillq-fuse savings reports.jsonl`: it adds up what was spent after the trips. Never add a potential saving to a measured one.

## Gotchas

- Usage numbers differ by provider. Count cached input and reasoning tokens; reasoning tokens are billed as output. Fuse normalises this when it reads the response.
- Loops often look like progress. The same question in other words is another call for the fuse, and a result with a time stamp or a request id in it always looks new: leave such fields out of what you give to `after_tool`.
- Agents that share one fuse hide each other's loops. Give each its own child.
- The context grows every step, so cost per step rises. A run that is cheap at step 10 can be expensive at step 60; compact history (skill `brillq-agent-context`).
- A trip inside a sub-agent should end that sub-agent, not the whole task, unless the task budget itself is spent.
- Budgets set once and never revisited drift: models, prompts and prices change. Rerun step 1 after each such change.
