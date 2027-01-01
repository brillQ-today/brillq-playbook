# Contributing to brillQ Playbook

Problems, ideas, measurements and pull requests are welcome, in English or Polish.

## Tell us something

- **Something is wrong?** [Open an issue](https://github.com/brillQ-today/brillq-playbook/issues/new/choose) with the smallest example that shows it. For the validator, a small `SKILL.md` that shows the problem is enough; for a skill, the task you gave and what the agent did.
- **A security problem?** Not in an issue, please: [SECURITY.md](SECURITY.md) says how.
- **You measured it on your own data?** There is a form for that. Results that make us look bad are as useful as good ones.
- **A larger change?** Open an issue first, so that we agree on the direction before you spend time on it.

## Good places to start

- **A gotcha that cost you a day** and that a skill does not mention.
- **Results of the bundled test cases** with your agent and model, with and without the skill.
- **Skills that the validator judges wrongly**, in either direction (`validate.py`).

## Set up

You need Python 3.10 or newer and git.

```bash
git clone https://github.com/brillQ-today/brillq-playbook
cd brillq-playbook
python -m venv .venv
source .venv/bin/activate                    # on Windows: .venv\Scripts\activate
python -m pip install --upgrade pip          # dependency groups need pip 25.1 or newer
python -m pip install -e . --group dev
```

## Check your change

```bash
python -m pytest                             # about 20 seconds
ruff check .                                 # style
mypy --strict src                            # types
```

```bash
python -m coverage run -m pytest             # lines and branches that no test reaches
python -m coverage combine
python -m coverage report
```

GitHub runs the same checks for every pull request, on Linux with Python 3.10 to 3.15 and on Windows and macOS with Python 3.13, and runs the library [together with the nine others](https://github.com/brillQ-today/brillQ-today/tree/main/integration). The share of lines and branches that the tests run has to stay at 99% or more; the [coverage page](https://github.com/brillQ-today/brillq-playbook/tree/coverage) shows every file.

## What we look for

- **A test that fails without your change**, with data that you made up or that may be published.
- **No dependencies.** The library uses the standard library only. Tools for tests and style belong in the `dev` group of `pyproject.toml`.
- **Messages that a person can act on.** Wrong input gets one line that says what to do and exit code 2, not a traceback.
- **Honest figures.** A number in the README comes from a run that others can repeat, and it says on which data.
- **Plain words** in names, messages and documents.

## Where things are

| | |
|---|---|
| [`benchmark.py`](src/brillq_playbook/benchmark.py) | Aggregate graded eval runs of a skill into benchmark.json |
| [`cli.py`](src/brillq_playbook/cli.py) | Command line: brillq-playbook list | show | install | status | validate | benchmark |
| [`consistency.py`](src/brillq_playbook/consistency.py) | Instructions that stand in a skill twice, and instructions that contradict each other |
| [`frontmatter.py`](src/brillq_playbook/frontmatter.py) | Read the YAML front matter of a SKILL.md file |
| [`install.py`](src/brillq_playbook/install.py) | The bundled skills, and installing them where agents look for skills |
| [`tokens.py`](src/brillq_playbook/tokens.py) | How many tokens a text takes, estimated without a tokenizer |
| [`unseen.py`](src/brillq_playbook/unseen.py) | Characters that nobody sees when they read a skill, and that a model reads all the same |
| [`validate.py`](src/brillq_playbook/validate.py) | Check Agent Skills against the specification and for problems that make them work badly |
| [`visual.py`](src/brillq_playbook/visual.py) | The picture and the report of validated skills: the worst one marked with a red pen, all of them on a shelf |
| [`validation/`](validation) | measurements on data made by others |
| [`skills/`](skills) | the ten skills |
| [`tests/`](tests) | the tests; `test_console.py` and `test_report.py` are the same in every brillQ library |
| `_console.py`, `_stage.py` | terminal output and drawing, the same files in all ten brillQ libraries: please open an issue before you change them |

## Licence of contributions

What you contribute is published under the [Apache License 2.0](LICENSE), like the rest of the project (section 5 of the licence). Please send only work that you may give under it.
