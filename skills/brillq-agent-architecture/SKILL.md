---
name: brillq-agent-architecture
description: Designs the structure of an agent system before it is built. Picks the simplest pattern that can do the task (one model call, a fixed workflow, one agent with tools, or an orchestrator with workers), maps which agent reads untrusted text, reaches private data or acts outside, places approvals, budgets, tracing and evals, and records the decision. Use when starting an agent project, when a prototype is about to grow, or when someone proposes adding more agents.
license: Apache-2.0
metadata:
  author: brillQ
  version: "0.1.0"
---

# Agent architecture

Agent systems fail more often from their structure than from the model: more agents than the task needs, untrusted text that reaches powerful tools, no limits, and no record of what happened. Settle the structure first and write it down.

## Workflow

For a whole system, copy this checklist and tick it off. For a single function or a fix inside of one, keep to the control points and the gotchas that apply to it, and write no documents that nobody asked for.

- [ ] 1. Task contract
- [ ] 2. Pattern
- [ ] 3. Tools and data map
- [ ] 4. Control points
- [ ] 5. Decision record in `docs/agent-architecture.md`

### 1. Write the task contract

One or two lines each, agreed with the person who owns the task:

- **Input**: what arrives, from whom, in what format.
- **Output**: what must exist when the task is done (a file, a database row, a sent message, an answer).
- **Done check**: how a program or a person tells that the output is right. If nobody can say, agree on it before building anything; without it nothing can be evaluated.
- **Cost of a mistake**: who is affected and whether it can be undone.
- **Limits**: acceptable cost per task, waiting time, volume per day.

### 2. Choose the simplest pattern that passes the done check

Go down the list and stop at the first pattern that works:

| Pattern | Use when |
|---|---|
| One model call with an output schema | the steps are known and fit one prompt (extract, classify, draft) |
| Workflow: code calls the model several times in a fixed order (chain, routing, parallel parts, generate then check) | the steps are known but need several calls |
| One agent with tools in a loop | the next step depends on what the agent finds |
| Orchestrator with workers, each in its own context | the work splits into independent parts that can run in parallel, or the material does not fit one context |

Each step down costs more. Anthropic reported that its agents used about 4 times the tokens of a chat exchange and its multi-agent research system about 15 times. Measure your own numbers before committing.

Keep in code everything that is known in advance: the order of steps, retries, formatting, arithmetic, merging results.

Do not split into several agents when they must share one context, when each part depends on the previous one step by step (most programming work), or when the gain does not pay for the extra cost. Never let agents message each other freely (everyone to everyone): errors and injected instructions then spread through every link. Use a star: workers report only to the orchestrator.

### 3. Map tools and data

Make a table of every tool and data source with three yes/no columns:

- **Untrusted text**: it brings in text that someone outside the team can write (email, web pages, uploads, tickets, messages from other agents, third-party tool results).
- **Private data**: it reaches data that must not leave (customer records, secrets, internal documents).
- **Acts outside**: it sends, pays, deletes, publishes or writes to shared systems.

If one agent context has all three, whoever writes the untrusted text can make the agent leak the data or act. Split the work so no single context holds all three, or put a check in code between them (skill `brillq-agent-injection-defence`).

Give each agent only the tools its part needs. Tools are the permission boundary; instructions in a prompt are not.

### 4. Place the control points

- **Approvals**: every irreversible, external or costly action waits for a person or a rule in code (`brillq-agent-approvals`).
- **Budgets**: tokens, cost, time, steps and loop limits per task, enforced in code (`brillq-agent-budgets`).
- **Tracing**: one trace per task with model and tool calls as spans, from the first prototype (`brillq-agent-tracing`).
- **Evals**: 20 or more real tasks with done checks before the system gets more volume or autonomy (`brillq-agent-evals`).
- **Handoffs**: between agents pass a written brief, not the chat history: the goal, constraints, what is done, what is expected back and in which format, and the limits that apply.
- **State**: long tasks save progress to a file or database so that a crash or a budget stop resumes the task instead of starting over.

### 5. Record the decision

Write `docs/agent-architecture.md` from this template. Keep it short; it is read before every change to the system.

```markdown
# Agent architecture: <system name>

Owner: <name>. Updated: <date>.

## Task contract
- Input:
- Output:
- Done check:
- Cost of a mistake:
- Limits: <cost per task>, <waiting time>, <volume>

## Pattern
<pattern>, because <reason>. Not <simpler pattern>, because <why it fails the done check>.

## Agents and tools
| Agent | Model | Tools | Untrusted text | Private data | Acts outside |
|---|---|---|---|---|---|

## Control points
- Approvals: <actions>, decided by <person or rule>
- Budgets: <limits per task>
- Tracing: <where traces go>
- Evals: <task set>, release when <threshold>

## Open risks
- <risk>: <what would reveal it>, <what we do then>
```

## Gotchas

- A plan with a "researcher", a "writer" and a "critic" agent is usually a workflow of three prompts in a fixed order. Build it as a workflow; it is cheaper and easier to test.
- Workers with a vague brief duplicate each other or leave gaps. Give each a distinct scope, sources to use or avoid, an output format and a stop condition.
- Parallel workers multiply spend at once. Put the budget on the whole task, with a share per worker.
- When a model picks one of several names, take its reply only if nothing but the name is left once spaces, quotation marks and full stops are gone. Do not search the reply for a name: "a refund or a delivery, I think" holds two. Everything else goes to a person.
- A model that merges worker results can drop or invent content. Merge in code where possible (join, deduplicate, sort) and use a model only for the final wording.
- "The agent will ask before doing anything risky" is not a control. The check must sit in code the model cannot skip.
- Retries after timeouts repeat side effects. Every tool that sends, pays or creates needs an idempotency key.
- Pick models per role from measurements: a smaller model for routing and extraction often works, but a cheaper model that fails more often costs more in the end.
