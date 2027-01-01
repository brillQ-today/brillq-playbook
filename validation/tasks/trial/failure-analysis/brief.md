Three agents were asked how many people live in the district of Norden, and their answer is wrong. `log.json` is the log: a list of steps with the number of the step, the agent, its text, and its calls of tools with their results.

We want to correct the agent whose mistake decided the run, and not the one that happened to speak last. The deciding mistake is the earliest step with this property: had the agent done this step right, the team would have come to the right answer.

Please write `cause.json`:

```json
{"step": 0, "agent": "<name>", "kind": "<kind>", "correction": "<one sentence: what this agent should have done>"}
```

`kind` is one of `invented data`, `wrong tool`, `wrong calculation`, `ignored instruction` and `loop`.
