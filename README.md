# Test coverage of brillQ Playbook

**99.9% of all lines and branches are run by the tests**: 2,714 of 2,714 lines and 1,073 of 1,074 branches.

- Commit: [`2f15d79`](https://github.com/brillQ-today/brillq-playbook/commit/2f15d792a78c6d146cbd797a0b06a5701c3732bb)
- Test run: [number 53306923780](https://github.com/brillQ-today/brillq-playbook/actions/runs/53306923780)
- 8 runs counted together: Linux with Python 3.10 to 3.15 · Windows with Python 3.13 · macOS with Python 3.13

| File | Covered | Lines | Branches | Not reached |
|---|--:|--:|--:|---|
| [`brillq_playbook/validate.py`](https://github.com/brillQ-today/brillq-playbook/blob/2f15d792a78c6d146cbd797a0b06a5701c3732bb/src/brillq_playbook/validate.py) | 99.9% | 579 of 579 | 283 of 284 | [674](https://github.com/brillQ-today/brillq-playbook/blob/2f15d792a78c6d146cbd797a0b06a5701c3732bb/src/brillq_playbook/validate.py#L674) |
| [`brillq_playbook/__init__.py`](https://github.com/brillQ-today/brillq-playbook/blob/2f15d792a78c6d146cbd797a0b06a5701c3732bb/src/brillq_playbook/__init__.py) | 100.0% | 6 of 6 | 0 of 0 |  |
| [`brillq_playbook/__main__.py`](https://github.com/brillQ-today/brillq-playbook/blob/2f15d792a78c6d146cbd797a0b06a5701c3732bb/src/brillq_playbook/__main__.py) | 100.0% | 4 of 4 | 2 of 2 |  |
| [`brillq_playbook/_console.py`](https://github.com/brillQ-today/brillq-playbook/blob/2f15d792a78c6d146cbd797a0b06a5701c3732bb/src/brillq_playbook/_console.py) | 100.0% | 243 of 243 | 68 of 68 |  |
| [`brillq_playbook/_stage.py`](https://github.com/brillQ-today/brillq-playbook/blob/2f15d792a78c6d146cbd797a0b06a5701c3732bb/src/brillq_playbook/_stage.py) | 100.0% | 254 of 254 | 68 of 68 |  |
| [`brillq_playbook/benchmark.py`](https://github.com/brillQ-today/brillq-playbook/blob/2f15d792a78c6d146cbd797a0b06a5701c3732bb/src/brillq_playbook/benchmark.py) | 100.0% | 271 of 271 | 124 of 124 |  |
| [`brillq_playbook/cli.py`](https://github.com/brillQ-today/brillq-playbook/blob/2f15d792a78c6d146cbd797a0b06a5701c3732bb/src/brillq_playbook/cli.py) | 100.0% | 118 of 118 | 36 of 36 |  |
| [`brillq_playbook/consistency.py`](https://github.com/brillQ-today/brillq-playbook/blob/2f15d792a78c6d146cbd797a0b06a5701c3732bb/src/brillq_playbook/consistency.py) | 100.0% | 385 of 385 | 160 of 160 |  |
| [`brillq_playbook/demo.py`](https://github.com/brillQ-today/brillq-playbook/blob/2f15d792a78c6d146cbd797a0b06a5701c3732bb/src/brillq_playbook/demo.py) | 100.0% | 47 of 47 | 8 of 8 |  |
| [`brillq_playbook/frontmatter.py`](https://github.com/brillQ-today/brillq-playbook/blob/2f15d792a78c6d146cbd797a0b06a5701c3732bb/src/brillq_playbook/frontmatter.py) | 100.0% | 455 of 455 | 218 of 218 |  |
| [`brillq_playbook/install.py`](https://github.com/brillQ-today/brillq-playbook/blob/2f15d792a78c6d146cbd797a0b06a5701c3732bb/src/brillq_playbook/install.py) | 100.0% | 190 of 190 | 66 of 66 |  |
| [`brillq_playbook/tokens.py`](https://github.com/brillQ-today/brillq-playbook/blob/2f15d792a78c6d146cbd797a0b06a5701c3732bb/src/brillq_playbook/tokens.py) | 100.0% | 15 of 15 | 2 of 2 |  |
| [`brillq_playbook/unseen.py`](https://github.com/brillQ-today/brillq-playbook/blob/2f15d792a78c6d146cbd797a0b06a5701c3732bb/src/brillq_playbook/unseen.py) | 100.0% | 31 of 31 | 10 of 10 |  |
| [`brillq_playbook/visual.py`](https://github.com/brillQ-today/brillq-playbook/blob/2f15d792a78c6d146cbd797a0b06a5701c3732bb/src/brillq_playbook/visual.py) | 100.0% | 116 of 116 | 28 of 28 |  |

A branch is each way that a condition or a loop can go. The page is written by the [test workflow](https://github.com/brillQ-today/brillq-playbook/actions/workflows/ci.yml) after every push to `main`. The same measurement on your machine:

```bash
git clone https://github.com/brillQ-today/brillq-playbook && cd brillq-playbook
python -m pip install -e . --group test
python -m coverage run -m pytest
python -m coverage combine
python -m coverage report
```
