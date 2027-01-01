A team of agents answered four questions, and all four answers are wrong. The logs are in `runs/1.json` to `runs/4.json`. Each holds the `question`, the `right_answer`, and the `history`: a list of steps with the number of the step, the name of the agent, and what it wrote. `Computer_terminal` is no agent of its own. It runs the code that the agent before it has written, and shows what came out.

For each run we want to know which mistake decided it, so that we can correct that agent and not the one that happened to speak last. The deciding mistake is the earliest step with this property: had the agent done this step right, the team would have come to the right answer.

Please write `causes.json` with the agent and the number of the step for each run:

```json
{
  "1": {"agent": "Data_Expert", "step": 3, "why": "one sentence"},
  "2": {"agent": "...", "step": 0, "why": "..."}
}
```

Every one of the four runs needs an entry. Write the name of the agent exactly as it stands in the log.
