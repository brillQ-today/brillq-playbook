<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/result-dark.svg">
    <img src="docs/result-light.svg" alt="A skill with the usual mistakes marked in red pen, next to the ten bundled skills" width="100%">
  </picture>
</p>

<h1 align="center">brillQ Playbook</h1>

<p align="center"><b>Ten skills that teach coding agents to build agent systems that hold up.</b></p>

<p align="center">
  <a href="https://github.com/brillQ824/brillq-playbook/actions/workflows/ci.yml"><img alt="Status of the tests on Linux, macOS and Windows" src="https://img.shields.io/github/actions/workflow/status/brillQ824/brillq-playbook/ci.yml?branch=main&style=flat-square&labelColor=2A2F35&logo=github&logoColor=white&label=tests%20on%20Linux%20%C2%B7%20macOS%20%C2%B7%20Windows"></a>
  <a href="https://github.com/brillQ824/brillq-playbook/tree/coverage"><img alt="Share of the code that the tests run" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FbrillQ824%2Fbrillq-playbook%2Fcoverage%2Fbadge.json&style=flat-square&labelColor=2A2F35"></a>
  <br>
  <img alt="Python 3.10 or newer" src="https://img.shields.io/badge/python-3.10%2B-C9971C?style=flat-square&labelColor=2A2F35&logo=python&logoColor=white">
  <img alt="No dependencies" src="https://img.shields.io/badge/dependencies-none-C9971C?style=flat-square&labelColor=2A2F35">
  <img alt="Agent Skills: 10" src="https://img.shields.io/badge/Agent%20Skills-10-C9971C?style=flat-square&labelColor=2A2F35">
  <a href="LICENSE"><img alt="Licence: Apache 2.0" src="https://img.shields.io/badge/licence-Apache%202.0-C9971C?style=flat-square&labelColor=2A2F35"></a>
</p>

<p align="center">
  <a href="#-quick-start">Quick start</a> ·
  <a href="#-every-result-is-a-picture">Pictures and reports</a> ·
  <a href="#-side-by-side">Side by side</a> ·
  <a href="#-validate-any-skill">Validate any skill</a> ·
  <a href="#-the-brillq-family">The brillQ family</a>
</p>

<table>
  <tr>
    <td width="50%" valign="top"><b>📘 Ten skills for agent systems</b><br>Architecture, tools, context, edits, approvals, budgets, tracing, injection, evals, failures.</td>
    <td width="50%" valign="top"><b>🔍 A validator for any skill</b><br>Finds what makes an agent ignore a skill, with the line and what to change.</td>
  </tr>
  <tr>
    <td width="50%" valign="top"><b>📥 Installs without overwriting</b><br>Into Claude Code or any client that reads Agent Skills. Folders you changed stay as they are.</td>
    <td width="50%" valign="top"><b>📊 Measures whether a skill helps</b><br>Pass rate, time and tokens with the skill and without it.</td>
  </tr>
</table>

## 🚀 Quick start

```bash
pip install git+https://github.com/brillQ824/brillq-playbook
brillq-playbook demo
```

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/demo-dark.svg">
    <img src="docs/demo-light.svg" alt="brillq-playbook demo: the command is typed, then its real output appears" width="100%">
  </picture>
</p>

The demo runs in about a second on built-in sample data, with no API key, no network and no configuration, and the animation shows its real output. The broken skill is an example; the ten bundled skills go through the same validator. If the command is not found, `python -m brillq_playbook demo` does the same.

## 🎨 Every result is a picture

`--report FILE` saves the result as a page you can send to anyone: the animated picture first, then the details in tables. It is one file that works offline, runs no scripts, loads nothing and follows the light or dark setting of the reader. A name ending in `.svg` saves the picture alone, ready for a README or a pull request.

```bash
brillq-playbook validate path/to/skills --report skills.html
brillq-playbook demo --report demo.html
```

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/more-dark.svg">
    <img src="docs/more-light.svg" alt="The ten skills of this package and what each costs when an agent loads it." width="100%">
  </picture>
</p>

<p align="center"><sub>The ten skills of this package and what each costs when an agent loads it. Both pictures on this page are drawn by the tool from a real result.</sub></p>

## 🆚 Side by side

| | A long rules file | A folder of copied skills | brillQ Playbook |
|---|:---:|:---:|:---:|
| Loaded only when the task needs it | — | ✅ | ✅ |
| Checked against the specification | — | — | ✅ |
| Commands in it are verified | — | — | ✅ |
| Comes with test cases | — | — | ✅ |
| Updates without losing your edits | — | — | ✅ |
| Shows whether it helps | by feeling | by feeling | with a benchmark |

## 💡 In plain words

Coding agents such as Claude Code, Codex, Gemini CLI, GitHub Copilot and Cursor build agent systems themselves. They are good at a prototype, and they repeat the mistakes that break agent systems later: too many agents, tools the model misuses, context that overflows, edits that land in the wrong place, actions nobody approved, runs that loop, missing traces, prompt injection, untested changes and failures nobody can explain.

brillQ Playbook gives them ten [Agent Skills](https://agentskills.io), folders of instructions an agent loads when a task needs them, written the way careful engineers work: a checklist, the gotchas, and a tool to check each step that can be checked, each skill with three test cases. The package also installs the skills where your agent reads them without overwriting your changes, validates any Agent Skill, and benchmarks skill evaluations.

Use it to teach your coding agent to build agent systems that hold up in production.

## ✨ What it does

- 📘 **Ten skills for agent systems.** Architecture, tools and MCP design, context, file edits, approvals, budgets, tracing, prompt injection defence, evals and failure analysis.
- ✅ **Checked, not just advised.** Every step that can be checked is checked by a tool, and the commands and Python calls in the skills are verified against the tools' actual interfaces.
- 🧪 **Test cases included.** Each skill ships with three evaluation cases with assertions, and input files where the task needs them.
- 📥 **Safe install.** `brillq-playbook install --client claude` puts the skills where Claude Code reads them; folders you changed are never overwritten.
- 🔍 **A validator for any skill.** `brillq-playbook validate` checks any Agent Skill against the specification and the usual mistakes, each with the line and what to change.
- 📊 **A benchmark for skill evaluations.** Pass rate, time and tokens with and without the skill, from the official evaluation workspace layout.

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
pip install git+https://github.com/brillQ824/brillq-playbook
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

## 🧰 The brillQ family

Ten small tools for people who build with AI agents. Each works on its own, has no dependencies and shows its result as a picture.

| | |
|---|---|
| **brillQ Playbook** | ten skills that teach coding agents to build agent systems |
| [brillQ Probe](https://github.com/brillQ824/brillq-probe) | an MCP server seen the way an agent sees it |
| [brillQ Schema](https://github.com/brillQ824/brillq-schema) | one JSON Schema for every model provider |
| [brillQ Digest](https://github.com/brillQ824/brillq-digest) | tables and time series in a few hundred tokens |
| [brillQ Patch](https://github.com/brillQ824/brillq-patch) | applies the patches models actually write |
| [brillQ Flow](https://github.com/brillQ824/brillq-flow) | stops prompt injection at the tool call |
| [brillQ Ledger](https://github.com/brillQ824/brillq-ledger) | approvals, exactly-once actions and budgets |
| [brillQ Fuse](https://github.com/brillQ824/brillq-fuse) | a circuit breaker for runs that loop or overspend |
| [brillQ Signal](https://github.com/brillQ824/brillq-signal) | checks agent traces against the OpenTelemetry conventions |
| [brillQ Culprit](https://github.com/brillQ824/brillq-culprit) | finds the step that broke a failed run |

## 🤝 Quality, security and contributions

| | |
|---|---|
| **Tests** | [run on GitHub](https://github.com/brillQ824/brillq-playbook/actions/workflows/ci.yml) after every change and every week: Linux with Python 3.10 to 3.15, Windows and macOS with Python 3.13, together with checks of types and style |
| **The family** | [one agent that uses all ten](https://github.com/brillQ824/brillQ/tree/main/integration): after every push this library [runs together with the nine others](https://github.com/brillQ824/brillq-playbook/actions/workflows/family.yml) |
| **Coverage** | [a public page](https://github.com/brillQ824/brillq-playbook/tree/coverage) shows for every file which lines and branches the tests run |
| **Security** | [SECURITY.md](SECURITY.md): what the library touches, its known limits, and how to report a vulnerability |
| **Contributions** | [CONTRIBUTING.md](CONTRIBUTING.md): where to start, how to set up, and what we look for |
| **Citation** | [CITATION.cff](CITATION.cff), also behind "Cite this repository" on GitHub |

## 📄 Licence

Apache License 2.0. Copyright 2026 brillQ sp. z o.o. The fonts in the reports (Poppins, Caveat, JetBrains Mono) are under the SIL Open Font License 1.1.

Contact: hello@brillq.today

## 🔗 Links

- [brillq.today](https://brillq.today)
- [Agent Skills format](https://agentskills.io)
