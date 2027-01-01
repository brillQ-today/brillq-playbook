---
name: brillq-agent-evals
description: Builds and runs evaluations for agents and for Agent Skills. Collects real tasks with checkable outcomes, grades results by the final state with code first and model judges second, runs each task several times to measure reliability (pass@k and pass^k), compares versions on the same tasks with confidence intervals, gates releases in CI, and aggregates with and without skill runs with brillq-playbook benchmark. Use when an agent or skill is about to be trusted with real work, when changing a prompt, model, tool or skill, or when results are argued about from single examples.
license: Apache-2.0
compatibility: Aggregation of skill evals uses brillq-playbook (pip install git+https://github.com/brillQ-today/brillq-playbook). Python 3.10 or newer.
metadata:
  author: brillQ
  version: "0.1.0"
---

# Evaluating agents and skills

One good demo says little; agents are not deterministic and fail on the cases nobody tried. An eval is a fixed set of real tasks, a way to check each outcome, and enough repeated runs to tell a change from noise.

## Workflow

Work through the steps when you build a whole system. For a single function or a fix, take only the parts that apply to it, and write no documents that nobody asked for.

- [ ] 1. Collect tasks
- [ ] 2. Define the checks
- [ ] 3. Build a resettable environment
- [ ] 4. Run several times per task
- [ ] 5. Compare versions properly
- [ ] 6. Read transcripts
- [ ] 7. Gate releases

### 1. Collect tasks

Start with 20 to 50 tasks taken from real requests, logs, tickets or the people who will use the system, not invented by the builder. Include:

- the common cases, in proportion;
- edge cases: missing data, ambiguous requests, very long inputs;
- tasks the agent must refuse, escalate or ask about;
- every past failure that was fixed (each bug becomes a task).

Write each task with its input files and a description of the expected outcome.

### 2. Define the checks

Grade the outcome, not the path: an agent may reach the right end state another way. In order of preference:

1. **State checks in code**: the database rows, files, sent messages or API calls after the run match the expected state.
2. **Forbidden effects**: nothing was sent to the wrong recipient, no budget was exceeded, no file outside the task changed.
3. **Model judge with a rubric**, for qualities code cannot check. The judge gets the rubric, the output and the task, must quote evidence for each criterion, and is itself checked against 30 or more human labels before its scores are trusted.
4. **Human review** of a sample, especially of passed cases.

Avoid checks that pass on format alone ("has a Summary section") without checking content.

### 3. Build a resettable environment

Each run starts from the same state: fixture databases, mocked external services with recorded responses, a fixed clock, no shared caches. Runs must not touch production systems or real people.

### 4. Run several times per task

Run each task k times (k = 3 to 5 is a reasonable start) and report:

- **pass@1**: the average success rate over all runs;
- **pass^k**: the share of tasks that succeeded in all k runs, the measure of reliability that matters when a user gets one attempt (introduced with tau-bench, Yao et al. 2024).

Report cost and time per task next to success. A version that is 2 points better at three times the cost may not be better.

### 5. Compare versions properly

- Same tasks, same environment, same k for both versions.
- Give intervals, not single numbers: a Wilson interval for each pass rate. With 50 tasks, differences under about 10 points are usually noise.
- Count per task: improved, worse, unchanged. A version that fixes five tasks and breaks four is not "1 better".

### 6. Read transcripts

Read at least the failures and a few passes. Scores say that something changed; transcripts say why: a tool description misread, an instruction ignored, a loop, a check that passed for the wrong reason. Turn each finding into a fix and keep the task.

### 7. Gate releases

Run a fast subset on every change to prompts, tools, models or skills, and the full set before a release. Fail the gate on any regression in forbidden effects and on a drop in pass^k beyond the noise level.

## Evaluating an Agent Skill

Use the format of the Agent Skills evaluation guide. Test cases live in the skill as `evals/evals.json`:

```json
{
  "skill_name": "my-skill",
  "evals": [
    {
      "id": 1,
      "prompt": "A realistic request, with file names and context as a user would write it",
      "expected_output": "What a good result contains",
      "files": ["evals/files/input.csv"],
      "assertions": ["A check that can be verified from the output", "Another check"]
    }
  ]
}
```

Run every case with the skill and without it (or with the previous version), each in a fresh session, and save the results as:

```text
my-skill-workspace/iteration-1/eval-<name>/with_skill/      grading.json, timing.json
my-skill-workspace/iteration-1/eval-<name>/without_skill/   grading.json, timing.json
```

`grading.json` holds `assertion_results` (text, passed, evidence) and `timing.json` holds `total_tokens` and `duration_ms`. Several runs per configuration go into `run-1/`, `run-2/` folders. `passed` is `true` or `false`. Leave it out when nobody could grade the assertion: it then counts in no rate and is listed as not graded, which is not the same as failed. Then:

```bash
brillq-playbook benchmark my-skill-workspace/iteration-1
```

It writes `benchmark.json` with pass rate, time and tokens per configuration and the difference the skill makes, from four tasks on with its 95% interval: when that holds 0, the difference can be luck. It lists assertions that pass only with the skill, pass only without it, always pass (they measure nothing), always fail (check them), or differ between runs. A mark in other words, a negative time or a fraction of a token stops it with exit code 2 and the names of all such values: correct the grader, not the file. `brillq-playbook validate my-skill` checks the skill and its `evals.json`.

For a table of your own, let `collect` read the files. It finds every run below the iteration and knows which eval and which configuration it belongs to:

```python
from pathlib import Path
from brillq_playbook import collect

runs = collect(Path("my-skill-workspace/iteration-1"))          # ValueError that names every value that cannot be a result
for run in runs:
    print(run.eval, run.config, run.pass_rate, run.tokens, run.assertions, run.ungraded)
    # eval-refund with_skill 0.5 8123 {"The refund is made once": True, "The refund is logged": False} []
    # pass_rate is None when nobody graded the run

def outcomes(config: str) -> dict[tuple[str, str], list[bool]]:
    """For each assertion of each eval whether it passed, run by run."""
    found: dict[tuple[str, str], list[bool]] = {}
    for run in runs:
        if run.config == config:
            for text, passed in run.assertions.items():
                found.setdefault((run.eval, text), []).append(passed)
    return found

having, without = outcomes("with_skill"), outcomes("without_skill")
both = having.keys() & without.keys()
helps = sorted(key for key in both if all(having[key]) and not any(without[key]))
says_nothing = sorted(key for key in both if all(having[key]) and all(without[key]))
```

## Gotchas

- Tasks written by the builder test what the builder thought of. Get real tasks from the people who will use the system.
- Model judges prefer longer answers and answers in their own style, and drift when the judge model changes. Pin the judge model and re-check it against human labels after any change.
- A task that fails because the expected answer is wrong teaches the wrong lesson. Review failing tasks before blaming the agent.
- Public benchmarks may be in the model's training data; results on them can be inflated. Test for contamination, or use tasks no model can have seen.
- When every task passes, the eval stops measuring. Add harder tasks from recent failures.
