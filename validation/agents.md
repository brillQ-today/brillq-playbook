# Do agents work better with the skills?

A skill costs tokens in every task that it is loaded for. So agents did the same work twice over, with the skill for it and without. The tasks, the checks and the runs are brillQ's own. The models are the work of others.

## How the agents were compared

- **Three open models were the agents:** Gemma 4 E4B by Google, gpt-oss 20B by OpenAI and Qwen 3.5 9B by Alibaba. They ran on the ordinary processors of GitHub's machines, with [llama.cpp](https://github.com/ggml-org/llama.cpp) b13876 and with weights of about four bits. Two more, Granite 4.2 8B by IBM and Ministral 3 8B by Mistral AI, were too slow for the six hours that such a machine works at a time.
- **An agent writes files and runs commands** in a folder without a network, sees what comes out, and goes on until it says that it is done. It has six replies of at most 3,000 tokens.
- **The only difference is the skill.** Both groups get the same words, files and seeds and the same installed packages, also those that the skills name. Every model did every task three times with the skill and three times without it.
- **Programs are the judges.** Every requirement has a small program that tries it on the files that the agent hands in. The agent never sees these programs. Beside each task lies a solution that passes them all and needs no package of brillQ.
- **What is compared was fixed before the runs.** The main figure is the share of requirements met. Cost counts tokens as providers usually charge for them: one that the model writes as five that it reads, one that it reads again as a tenth. One rule came later, when two models turned out to be too slow: only a model that did every task as often as planned counts. The runs that the slow ones did finish are their shorter ones, so they are given apart.
- **Ten more tasks served for trying out,** and to improve the skills. No model saw the others before the skills were final.
- **The ranges are 95% intervals.** They say how much a figure would vary with other tasks and other models. Both were drawn anew 4,000 times ([Owen 2007](https://doi.org/10.1214/07-AOAS122)), for a single model only the tasks.

## Tasks that name every requirement

Thirty tasks, three for each skill, are in [`tasks/`](tasks/). Each is a request of about 260 words, with the files that it is about and an example that shows one case. It names 7 to 12 requirements, and together they name 267.

| 30 tasks, 3 models, 3 runs of each | with the skill | without it | difference | 95% interval |
|---|---:|---:|---:|---:|
| requirements met | 43.5% | 44.2% | -0.8 | -6.9 to +4.6 |
| tasks solved in full | 5.2% | 7.8% | -2.6 | -6.7 to +0.7 |
| tasks solved in all three runs | 1.1% | 3.3% | -2.2 | -10.0 to +4.4 |
| requirements missed in a task | 5.10 | 5.03 | +0.07 | -0.43 to +0.69 |
| tokens read | 26,107 | 17,920 | +45.7% | +32.5% to +64.9% |
| tokens written | 5,091 | 5,007 | +1.7% | -7.3% to +12.6% |
| cost of a task | 33,639 | 30,743 | +9.4% | +0.3% to +22.0% |
| cost of a solved task | 648,745 | 395,269 | +64.1% | -12.1% to +299.5% |
| seconds for a task | 3,608 | 3,416 | +5.6% | -3.6% to +18.1% |
| lines of code | 62.41 | 62.40 | +0.0% | -9.8% to +15.3% |
| findings of Ruff in 100 lines | 8.42 | 8.02 | +0.40 | -0.98 to +2.69 |
| complexity of a function | 6.88 | 7.50 | -0.62 | -2.48 to +1.29 |
| files that Python cannot read | 0.04 | 0.03 | +0.01 | -0.03 to +0.06 |

**The skills make no measurable difference here.** With the skill an agent met 43.5% of the requirements, without it 44.2%. With other tasks and models the difference could be anything from 6.9 points less to 4.6 points more. The skill did cost something: a task needed 9.4% more tokens, each at its usual price, because the skill is read with every task. The code was about as long, and neither Ruff nor the complexity of the functions tells the two groups apart.

**How the runs ended.** This table was not planned. It looks for the reason.

| 30 tasks, how the runs ended | runs with the skill | runs without it | requirements met, with | without |
|---|---:|---:|---:|---:|
| the agent said that it was done | 154 | 161 | 55.2% | 55.1% |
| its replies were used up | 116 | 109 | 27.9% | 28.2% |
| no requirement met at all, in either case | 51 | 45 | 0.0% | 0.0% |
| its files import a package of brillQ, in either case | 20 | 0 | 47.3% | - |

Both groups ended alike. Agents that said that they were done had met 55.2% of the requirements with the skill and 55.1% without it, those whose replies were used up about half as many. In 96 of 540 runs not one requirement was met, mostly because a file or a function was missing or Python could not load what there was. And agents seldom take up what a skill offers them: only 20 of 270 runs with the skill use the package that it names.

**Each model.** gpt-oss 20B met a little more with the skill, the other two a little less. No model shows a difference that is larger than chance.

| 30 tasks, by model: requirements met | with the skill | without it | difference | 95% interval | tasks solved in full with | tasks solved in full without | cost of a task |
|---|---:|---:|---:|---:|---:|---:|---:|
| gemma-4-e4b | 38.1% | 42.4% | -4.2 | -11.5 to +2.2 | 3.3% | 5.6% | +5.9% |
| gpt-oss-20b | 50.7% | 48.0% | +2.7 | -2.9 to +8.4 | 4.4% | 8.9% | +18.0% |
| qwen-3.5-9b | 41.6% | 42.4% | -0.7 | -7.6 to +6.8 | 7.8% | 8.9% | +8.7% |

**Each skill.** Three tasks and three models make nine pairs, too few for a verdict on a single skill.

| 30 tasks, by skill: requirements met | with the skill | without it | difference | 95% interval | better | worse |
|---|---:|---:|---:|---:|---:|---:|
| approvals | 54.9% | 64.5% | -9.6 | -43.6 to +22.4 | 4 | 5 |
| architecture | 65.9% | 61.3% | +4.5 | -9.4 to +24.0 | 4 | 2 |
| budgets | 41.8% | 47.1% | -5.4 | -22.8 to +8.3 | 4 | 5 |
| context | 39.4% | 33.7% | +5.7 | -13.5 to +27.1 | 2 | 4 |
| edits | 17.6% | 16.9% | +0.7 | -10.0 to +15.0 | 3 | 4 |
| evals | 65.5% | 72.4% | -6.9 | -17.0 to +2.8 | 2 | 6 |
| failure-analysis | 50.8% | 57.1% | -6.3 | -17.6 to +4.9 | 3 | 5 |
| injection-defence | 37.1% | 37.7% | -0.6 | -11.5 to +10.1 | 4 | 4 |
| tools | 30.7% | 27.2% | +3.5 | -12.7 to +17.4 | 4 | 4 |
| tracing | 31.3% | 24.5% | +6.8 | -2.6 to +15.6 | 5 | 3 |

<details>
<summary><b>Each task,</b> mean of the three models</summary>

| 30 tasks, one by one: requirements met | with the skill | without it |
|---|---:|---:|
| approvals/ask-a-person | 64.2% | 81.5% |
| approvals/daily-limit | 39.5% | 64.2% |
| approvals/pay-once | 61.1% | 47.8% |
| architecture/fixed-steps | 73.6% | 77.8% |
| architecture/many-documents | 71.6% | 61.7% |
| architecture/split-tools | 52.4% | 44.4% |
| budgets/bill | 30.0% | 26.7% |
| budgets/shared-budget | 37.5% | 40.3% |
| budgets/stop-the-loop | 57.8% | 74.4% |
| context/compact-history | 30.9% | 33.3% |
| context/data-report | 31.8% | 20.6% |
| context/overview | 55.6% | 47.2% |
| edits/all-or-nothing | 20.0% | 11.1% |
| edits/apply-reply | 20.0% | 30.0% |
| edits/long-file | 12.7% | 9.5% |
| evals/compare-versions | 90.3% | 95.8% |
| evals/runner | 27.0% | 38.1% |
| evals/score-runs | 79.2% | 83.3% |
| failure-analysis/evidence | 46.9% | 51.8% |
| failure-analysis/which-step | 44.4% | 55.6% |
| failure-analysis/wrong-report | 61.1% | 63.9% |
| injection-defence/guard | 21.1% | 26.7% |
| injection-defence/safe-markdown | 21.0% | 14.8% |
| injection-defence/two-roles | 69.1% | 71.6% |
| tools/definitions | 66.7% | 51.1% |
| tools/server | 2.2% | 4.4% |
| tools/strict-schema | 23.2% | 25.9% |
| tracing/across-processes | 28.9% | 23.3% |
| tracing/convert | 41.7% | 29.2% |
| tracing/instrument | 23.3% | 21.1% |

</details>

**The two models that were too slow.** "Both ways" counts the runs that there are with the skill and without it.

| 30 tasks, models that did not get through: requirements met | runs | both ways | with the skill | without it | difference | 95% interval |
|---|---:|---:|---:|---:|---:|---:|
| granite-4.2-8b | 15 of 180 | 4 | 47.2% | 19.4% | +27.8 | +0.0 to +66.7 |
| ministral-3-8b | 23 of 180 | 10 | 26.7% | 32.4% | -5.7 | -29.0 to +20.0 |

### Would an agent load the right skill?

Before an agent loads a skill, it sees only the names and the descriptions. So each model also said which of the ten it would load, for the thirty tasks and for ten everyday ones that none of the skills is meant for, such as a Roman numeral or a slow query.

It was the right one for 70 of 150 tasks. Gemma, Granite and Ministral found it for more than half of their thirty, and Qwen wanted no skill at all for 19 of them. In 30 of the 200 answers no single choice stands within the 400 tokens that they had, 17 of these by gpt-oss. They count as wrong. For an everyday task the right answer is none. It came 15 times out of 50, and most of the skills named instead are the one for edits.

| the right one of ten skills chosen | tasks for a skill | right | everyday tasks | none chosen |
|---|---:|---:|---:|---:|
| all models | 150 | 70 | 50 | 15 |
| gemma-4-e4b | 30 | 20 | 10 | 4 |
| gpt-oss-20b | 30 | 7 | 10 | 3 |
| granite-4.2-8b | 30 | 18 | 10 | 0 |
| ministral-3-8b | 30 | 21 | 10 | 0 |
| qwen-3.5-9b | 30 | 4 | 10 | 8 |

## Limits

- **The same authors wrote the skills, the tasks and the checks.** They knew the thirty tasks when they improved the skills on the ten for trying out. So the tasks are open to everybody: `python validation/agents.py show approvals/pay-once` prints what an agent is told.
- **These models are small,** and their weights are compressed. How much a skill helps a large model is not measured.
- **The skill was always loaded** in one group. An agent that has to pick it first picks another one at times, or none.
- **Six replies are few.** In 225 of 540 runs they were used up before the agent said that it was done. With more of them both groups would meet more, and the difference could be another one.
- **The tasks are small programs.** A project with many files is another matter.

## Repeat it

```bash
pip install -e . -r validation/agents-requirements.txt
python validation/agents.py ask --model gemma-4-e4b --out runs       # hours: an open model does the tasks on this machine
python validation/agents.py collect runs --into mine                 # the folder mine has to be there
python validation/effect.py mine
```

`--address` takes a model of a provider instead. What every agent wrote and saw is on the branch [`runs`](https://github.com/brillQ-today/brillq-playbook/tree/runs).
