<p align="center">
  <img src="docs/banner.png" alt="brillQ Playbook" width="100%">
</p>

<p align="center">
  <b>Ten skills that teach coding agents to build agent systems that hold up.</b>
</p>

<p align="center">
  <img alt="Python 3.10 or newer" src="https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white">
  <a href="LICENSE"><img alt="Licence: Apache 2.0" src="https://img.shields.io/badge/licence-Apache%202.0-D22128?logo=apache&logoColor=white"></a>
  <img alt="No dependencies" src="https://img.shields.io/badge/dependencies-none-2EA043">
  <img alt="Tested on Linux, macOS and Windows" src="https://img.shields.io/badge/tested%20on-Linux%20%C2%B7%20macOS%20%C2%B7%20Windows-0969DA?logo=githubactions&logoColor=white">
  <img alt="Agent Skills: 10" src="https://img.shields.io/badge/Agent%20Skills-10-1B9AAA">
</p>

<p align="center">
  <a href="#-what-it-does">What it does</a> ·
  <a href="#-quick-start">Quick start</a> ·
  <a href="#-the-skills">The skills</a> ·
  <a href="#-validate-any-skill">Validate any skill</a> ·
  <a href="#-benchmark-skill-evaluations">Benchmark</a>
</p>

<p align="center">
  <sub>Python library and command line tool by <a href="https://brillq.today">brillQ</a></sub>
</p>

## 💡 In plain words

Coding agents such as Claude Code, Codex, Gemini CLI, GitHub Copilot and Cursor now build agent systems themselves. They are good at a prototype, and they repeat the mistakes that break agent systems later: too many agents, tools the model misuses, context that overflows, edits that land in the wrong place, actions nobody approved, runs that loop, missing traces, prompt injection, untested changes and failures nobody can explain.

brillQ Playbook gives them ten [Agent Skills](https://agentskills.io), folders of instructions an agent loads when a task needs them, written the way careful engineers work: a checklist, the gotchas, and a tool to check each step that can be checked, each skill with three test cases. The package also installs the skills where your agent reads them without overwriting your changes, validates any Agent Skill, and benchmarks skill evaluations.

Use it to teach your coding agent to build agent systems that hold up in production.

## ✨ What it does

- 📘 **Ten skills for agent systems.** Architecture, tools and MCP design, context, file edits, approvals, budgets, tracing, prompt injection defence, evals and failure analysis.
- ✅ **Checked, not just advised.** Every step that can be checked is checked by a tool, and the commands and Python calls in the skills are verified against the tools' actual interfaces.
- 🧪 **Test cases included.** Each skill ships with three evaluation cases with assertions, and input files where the task needs them.
- 📥 **Safe install.** `brillq-playbook install --client claude` puts the skills where Claude Code reads them; folders you changed are never overwritten.
- 🔍 **A validator for any skill.** `brillq-playbook validate` checks any Agent Skill against the specification and the usual mistakes, each with the line and what to change.
- 📊 **A benchmark for skill evaluations.** Pass rate, time and tokens with and without the skill, from the official evaluation workspace layout.

## 🚀 Quick start

<p align="center">
  <img src="docs/demo.gif" alt="brillq-playbook demo: the command is typed, then its real output appears" width="100%">
</p>

```bash
pip install brillq-playbook
brillq-playbook demo
```

That is all it takes to see it work. The demo runs in about a second on built-in sample data, with no API key, no network and no configuration, and the animation above shows its real output. The broken skill is an example; the ten bundled skills go through the same validator. If the command is not found, `python -m brillq_playbook demo` does the same.

## 🧰 The skills

| Skill | What the agent learns | Checked with |
|---|---|---|
| `brillq-agent-architecture` | pick the simplest pattern that does the task, map untrusted text, private data and outward actions, place approvals, budgets, tracing and evals, record the decision | |
| `brillq-agent-tools` | tools from tasks, names, descriptions, parameters, results, errors, side effects, one schema for every provider | `brillq-probe`, `brillq-schema` |
| `brillq-agent-context` | token budget, data as digests plus a query tool, passages with source ids, notes files and compaction for long tasks | `brillq-digest` |
| `brillq-agent-edits` | edit formats by file size, edits located by content, all-or-nothing apply, feedback, verification | `brillq-patch` |
| `brillq-agent-approvals` | allow, approve or deny in code, exact arguments for approvers, exactly-once execution, period budgets, unknown outcomes | `brillq-ledger` |
| `brillq-agent-budgets` | limits from measured runs, loop rules, shared budgets for sub-agents, what to do on a trip, replay to tune | `brillq-fuse` |
| `brillq-agent-tracing` | OpenTelemetry GenAI spans and attributes, content decisions, context propagation, checks in CI | `brillq-signal` |
| `brillq-agent-injection-defence` | the six design patterns against prompt injection, flow policies, checks before every tool call, replay, attack tests | `brillq-flow` |
| `brillq-agent-evals` | real tasks, outcome checks, pass@k and pass^k, comparing versions, release gates, evaluating skills | `brillq-playbook benchmark` |
| `brillq-agent-failure-analysis` | the decisive step of a failed run, confirmation by replay, fixes at the level of the cause | `brillq-culprit` |

What sets them apart:

- **Procedures, not essays.** Each skill is a checklist with defaults, a validation loop and a list of gotchas: the mistakes an agent makes when nobody tells it otherwise.
- **Every step that can be checked is checked by a tool.** The commands and Python calls in the skills are verified against the tools' actual interfaces.
- **Small.** About 1,000 to 1,500 tokens each, loaded only when the task needs them.
- **Measurable.** Every skill ships with three test cases in `evals/evals.json`, in the format of the Agent Skills evaluation guide, with input files where the task needs them.

## 📦 Install

```bash
pip install brillq-playbook
brillq-playbook install                          # all skills into ./.agents/skills
brillq-playbook install --client claude          # into ./.claude/skills, read by Claude Code
brillq-playbook install --client claude --user   # into ~/.claude/skills, for every project
brillq-playbook install brillq-agent-tools brillq-agent-evals
brillq-playbook status                           # what is installed, changed or outdated
```

```text
$ brillq-playbook install brillq-agent-evals brillq-agent-tools
installing into /tmp/pb-demo/.agents/skills
  brillq-agent-evals                 skipped: changed locally (SKILL.md); use --force to replace it (the old folder is kept as a backup)
  brillq-agent-tools                 up to date
```

Installing never deletes your work. Folders it installed and you did not change are updated in place; a folder you changed, or one with the same name that this package did not install, is skipped, and so is a newer version. Each skill is copied completely before it takes its place, so an interrupted install leaves the folder as it was. With `--force` the old folder is moved to `.skill-backups` next to the skills folder, outside the place where agents look for skills. `--dry-run` shows what would happen.

Without Python, copy the folders from [`skills/`](skills) into your agent's skills folder.

Run `brillq-playbook` without arguments for an overview and `brillq-playbook --help` for every option. Output is coloured on a terminal (set `NO_COLOR=1` to switch that off). Wrong input gets a one-line message and exit code 2, not a traceback.

## 🔍 Validate any skill

```bash
brillq-playbook validate path/to/skills          # one skill folder or a folder of skills
brillq-playbook validate .claude/skills --fail-on warning --json
```

It checks the specification (front matter, name rules, the name matching the folder, field lengths, allowed fields) and what makes skills work badly in practice:

- front matter that strict YAML parsers reject or read differently (an unquoted `: `, a ` #` that turns the rest into a comment, numbers where text is expected);
- descriptions too short to choose by, or that never say when to use the skill;
- bodies over 500 lines or about 5,000 tokens;
- links and paths to files that do not exist, absolute paths, paths and links that leave the skill folder;
- files in `scripts/`, `references/` and `assets/` that nothing mentions, references that link on to further files;
- compiled programs, very large files;
- `evals/evals.json` structure, missing input files and assertions;
- two skills with the same name in the folders checked together.

On the 19 skills in the `skills` folder of the public `anthropics/skills` repository (checked on 16 December 2026) it reported one specification error (a description over 1,024 characters), six warnings (three bodies over 5,000 tokens, one over 500 lines, two descriptions that do not say when to use the skill) and eight notes about unmentioned helper files.

## 📊 Benchmark skill evaluations

Run every test case with the skill and without it, each in a fresh session, and save the grading and timing of each run as the [evaluation guide](https://agentskills.io) describes:

```text
my-skill-workspace/iteration-1/eval-<name>/with_skill/run-1/       grading.json, timing.json
my-skill-workspace/iteration-1/eval-<name>/without_skill/run-1/    grading.json, timing.json
```

```bash
brillq-playbook benchmark my-skill-workspace/iteration-1
```

Output for an example workspace with made-up grading files (three tasks, three runs each):

```text
with_skill       9 runs  pass rate 86% (sd 0.13)  time 42.8 s  tokens 9,700
without_skill    9 runs  pass rate 50% (sd 0.12)  time 36.8 s  tokens 7,900
difference               pass rate +36 points  time +6.0 s  tokens +1,800

passed only with the skill:
  eval-breaking-change: gives the replacement
  ...
passed only without the skill (check these):
  eval-weekly-release: fits in 200 words

always pass in both (they do not measure the skill):
  eval-breaking-change: has an upgrade section
  ...
always fail in both (check the assertion or the task):
  eval-empty-changelog: asks for missing information
```

It writes `benchmark.json` with mean and standard deviation of pass rate, time and tokens per configuration, the difference over the tasks both configurations ran, and the assertion groups. `--baseline old_skill` compares against a previous version of the skill.

## 🐍 In Python

```python
from brillq_playbook import bundled, install, target_dir, validate

reports = validate(["path/to/skills"])
for report in reports:
    print(report.name, report.ok, [str(issue) for issue in report.issues])

install(bundled(), target_dir("claude"), version="0.1.0")
```

## ⚠️ Limitations

- The skills are checked for format, commands and references. How much they help depends on your agent and model; measure it with the included test cases. Results of such runs are not part of this release.
- The validator reads the subset of YAML that skill front matter uses and reports anything else as a problem instead of guessing.
- Token counts are estimates (about four characters per token).
- Skills that name a brillQ tool assume it is installed; each skill says which one in its `compatibility` field.

## 📄 Licence

Apache License 2.0. Copyright 2026 brillQ sp. z o.o.

Contact: hello@brillq.today

## 🔗 Links

- [brillq.today](https://brillq.today)
- [PyPI](https://pypi.org/project/brillq-playbook/)
- [Agent Skills format](https://agentskills.io)
