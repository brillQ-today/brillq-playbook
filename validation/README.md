# Measured on other people's data

The skills, the rules and the reference tool come from the projects named below. brillQ ran the measurement. `run.py` repeats it.

## What was asked

An Agent Skill is a folder with a `SKILL.md`. A public specification says what has to be in it. Does `brillq-playbook validate` find the skills that break the specification, and leave the others alone? It also reports what no rule forbids, such as links that lead nowhere. Are these reports true?

Whether an agent works better with the ten skills of this package is another question. It is not measured here.

## Whose data and tools

| Source | What it is | Version | Licence |
|---|---|---|---|
| [Agent Skills](https://github.com/agentskills/agentskills) | the specification, `docs/specification.mdx`, and the guides of the same project | commit `83021e2` | CC BY 4.0 |
| [skills-ref](https://pypi.org/project/skills-ref/) | the reference tool of that project, `skills-ref validate` | 0.1.1 | Apache 2.0 |
| [awesome-agent-skills](https://github.com/libukai/awesome-agent-skills) | a public list; its table "Official Skills" names the collections | commit `3159af9` | Apache 2.0 |
| 42 collections of this table | 1,993 skills of Anthropic, AWS, Google, Microsoft, NVIDIA, OpenAI and others | commits in `run.py` | in `run.py` |

## How it was measured

- **No skill was picked by hand.** Every collection in the table counts, as it was on 30 December 2026. One of the 43 cannot be downloaded without an account. The same contents in folders of the same name count once.
- **What is right.** `run.py` applies the rules of the specification one by one to what PyYAML reads. This plain reading is brillQ's own, and it uses neither tool. Three points can be read both ways and do not count: no text after the front matter, numbers in `metadata`, and commas between the allowed tools.
- **One rule at a time.** A hash draws 100 skills that break no rule. Each is changed in 27 ways that break one rule, and in 19 ways that the specification allows.
- **Read by hand.** `skills-ref` checks nothing beyond the specification. So a hash drew 40 of the other errors and warnings, and they were read by hand, as was every finding about a path. A finding is true when it is so and its level fits. The verdicts are in `read_by_hand.json`, each with its reason. Tokens were counted with the tokenizers in the Python packages `anthropic` 0.34.0 and `mistral-common` 1.13.1.
- **Two halves.** A hash of the name splits the skills. One half served to find mistakes in the library. The findings read by hand are from the other half, 1,012 skills. One exception: this reading made paths in code a note instead of a warning. The first table below uses all skills, because there the specification decides.
- Ranges in brackets are 95% Wilson intervals.

## Results

**Does a skill break the specification?**

| | skills-ref | brillQ Playbook |
|---|---:|---:|
| **771 public skills break a rule:** reported | 642 | **771** |
| share | 83.3% (80.5-85.7) | **100.0%** (99.5-100.0) |
| **1,222 public skills break none:** reported | 0 | 0 |
| **27 ways to break one rule:** always reported | 22 | **27** |
| **19 changes that the specification allows:** always reported | 1 | **0** |

- **What `skills-ref` lets pass.** 113 of the 129 skills have a list or another mapping inside `metadata`, which the specification calls "a map from string keys to string values". The other 16 write `allowed-tools` as a list, where it asks for a "Space-separated string". 112 of the 129 are from one collection, `NVIDIA/skills`. An empty `compatibility` and a `metadata` that is only a text pass too.
- **The change that `skills-ref` reports** is `metadata: {author: example}`. Braces are valid YAML. brillQ Playbook reads them, and a note says that the reference tool does not.
- **Without anything learned from these skills** the library finds the same 771 and reports 3 of the 19 allowed changes.
- **The ten skills of this package** pass both tools.

**Is the rest true?** Findings of the second half, each kind once for a skill:

| | Findings | Read | True | Share |
|---|---:|---:|---:|---:|
| **errors and warnings,** a sample | 656 | 40 | 38 | **95.0%** (83.5-98.6) |
| error: a link out of the folder, to nothing | 28 | 28 | 28 | 100.0% (87.9-100.0) |
| error: a link to a file that is missing | 5 | 5 | 2 | 40.0% (11.8-76.9) |
| error: a symbolic link out of the folder | 5 | 5 | 0 | 0.0% (0.0-43.4) |
| note: a path in code that is not in the folder | 55 | 55 | 12 | 21.8% (12.9-34.4) |

- **Paths in code mostly belong elsewhere**, to the project that the skill works on or to a plugin around it. As warnings they brought the first line down to 36 of 40, 90.0% (76.9-96.0).
- **15 of the 40 say the same**, that the test cases are in a format of their own. Of the other 25, 23 are true.
- **Without anything learned from the first half** 16 of 40 are true, 40.0% (26.3-55.4).

**What is wrong with public skills,** all 1,993 of them. One skill can have several of these. 823 have no error and no warning.

| | Skills | Share |
|---|---:|---:|
| a field that the specification does not know | 515 | 25.8% |
| an `evals.json` in another format than the guide shows | 409 | 20.5% |
| a list or a mapping inside `metadata` | 338 | 17.0% |
| a description that does not say when to use the skill | 268 | 13.4% |
| a text of more than about 5,000 tokens | 202 | 10.1% |
| links to files outside the folder, which a copy of the skill lacks | 160 | 8.0% |
| commas between the allowed tools | 74 | 3.7% |
| a name that is not the name of the folder | 71 | 3.6% |
| links that lead nowhere | 50 | 2.5% |
| a text of more than 500 lines | 45 | 2.3% |

## What it misses

- **A missing file can be a mere note.** `wpsnote/wpsnote-skills/skills/content-creator` names `references/writing-paradigm.md` as the guide for its texts, and the skill has no such file. The path stands in code, so `validate` only gives a note.
- **Links in examples count as links of the skill.** `microsoft/skills/.github/plugins/deep-wiki/skills/wiki-onboarding` shows a page that it writes, with `[Contributor Guide](./contributor-guide.md)` in it. `validate` reports this as an error. `amazon-opensearch-service` in `aws/agent-toolkit-for-aws` writes `(...)` for the target of a link, and gets an error too.
- **A folder shared through a symbolic link is an error**, although it is there. Five skills of `marswaveai/skills` do this.
- **A description can say when in its own words.** `firecrawl/cli/skills/firecrawl` begins with "Any live-web task via the Firecrawl CLI". `validate` still asks when to use it.

## Limits of the measurement

- **It does not show that the ten skills help an agent.** That needs runs of a model with and without them. Each skill has test cases in `evals/evals.json`, and `brillq-playbook benchmark` compares the runs.
- **brillQ wrote the plain reading and the changes, and read the findings by hand.** `python validation/run.py --show "firecrawl/cli/skills/firecrawl"` prints any skill with what both tools report, so every verdict can be checked.
- **One collection weighs much.** `NVIDIA/skills` has a third of the skills, 499 of the 771 that break a rule and 41 of the 50 with links that lead nowhere.
- **How much `validate` overlooks beyond the specification is not known.** The shares say how many reports are true.
- **Only the names of the other files were used.** Reports on large files, programs and the pages in `references/` are not measured.
- **A skill that breaks a rule can still work.** The guide for clients asks them to load such skills when they can.

## Repeat it

```bash
pip install -e . -r validation/requirements.txt
python validation/run.py            # measures and writes results.json
python validation/run.py --check    # exit code 1 when a figure differs from results.json
```

It needs git, and Python 3.11 or newer for `skills-ref`. The first run downloads 20 MB. A run takes about one minute.
