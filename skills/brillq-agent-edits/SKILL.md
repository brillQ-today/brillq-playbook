---
name: brillq-agent-edits
description: Gets reliable file changes out of a model. Chooses the edit format by file size, asks for edits that can be located by content, applies them all or nothing with brillq-patch, sends precise feedback when a change does not fit, and checks the result with formatters, tests and a reviewable diff. Use when building a coding or document agent, when model patches fail to apply or land in the wrong place, or when generated files lose content. Not needed to write or change a file yourself.
license: Apache-2.0
compatibility: The apply steps use brillq-patch (pip install git+https://github.com/brillQ-today/brillq-patch). Python 3.10 or newer.
metadata:
  author: brillQ
  version: "0.1.0"
---

# File edits from models

Models describe changes well and copy text badly: line numbers drift, context lines lose a space or gain typographic quotes, indentation shifts, and unchanged parts of a rewritten file go missing. The applier has to tolerate the noise that does not change the meaning and refuse everything else.

## Workflow

Work through the steps when you build a whole system. For a single function or a fix, take only the parts that apply to it, and write no documents that nobody asked for.

- [ ] 1. Pick the edit format
- [ ] 2. Ask for edits that can be found by content
- [ ] 3. Check, then apply all or nothing
- [ ] 4. Feed back what did not fit
- [ ] 5. Verify the result

### 1. Pick the edit format

| File | Format | Why |
|---|---|---|
| New file, or under about 100 lines | the whole file | nothing to locate; check that nothing was dropped |
| Larger file, few places | SEARCH/REPLACE blocks or a unified diff | small output, located by content |
| Many files in one change | one patch with a block per file | applied as one unit |

Never ask for edits addressed only by line numbers. Models miscount, and a correct line number for the wrong version of the file is worse than none.

### 2. Ask for edits that can be found by content

Put this in the instructions:

- Copy the lines being replaced exactly, with three unchanged lines around each change.
- Name the file exactly as it is called, on the line above each block or in the `---` and `+++` lines. `_config.yml` and `config.yml` are two files.
- One block per separate place; never merge distant changes into one block.
- When the same code appears twice in the file, include enough surrounding lines to tell the copies apart.
- In whole-file output, write the whole file. Never use placeholders such as `# ... rest unchanged`.

### 3. Check, then apply all or nothing

```bash
brillq-patch check change.diff --root .                      # reports only, writes nothing
brillq-patch apply change.diff --root . --backup back.json   # applies every change or none
brillq-patch undo back.json                                  # puts every file back
```

From code:

```python
from brillq_patch import apply_to_dir, apply_to_text

result = apply_to_dir("path/to/project", model_output)
if not result.ok:
    send_back_to_model(result.feedback())
elif not tests_pass():                        # your own checks, step 5
    result.undo()                             # every file as it was before the patch

one = apply_to_text(old_text, model_output)   # one file in memory
if one.ok:
    new_text = one.text
else:
    send_back_to_model(one.feedback())
```

It reads unified diffs, SEARCH/REPLACE blocks and `*** Begin Patch` blocks, with or without Markdown fences and prose around them. Each change is located by its content and applied only where it fits exactly one place; when it cannot be sure, it changes nothing. Exit code 0 means applied or already there, 1 rejected with nothing written, 2 no usable patch in the input. Writes into `.git` are refused unless `--allow-git-dir` is given.

Small damage, such as a lost space or curled quotes, is repaired. Every change says what was repaired and how certain its place is; `--min-confidence 0.95` (in Python `Options(min_confidence=0.95)`) sends the uncertain ones back. For a diff that a program made, such as the output of `git diff`, use `--exact` (`Options(mode="exact")`): then nothing is repaired.

### 4. Feed back what did not fit

Send `result.feedback()` to the model unchanged and ask for corrected blocks for the failed changes only. The feedback names each change that did not fit and why, so the model can copy the right lines instead of guessing again. Stop after two rounds and hand over to a person; a third attempt rarely succeeds where two failed.

### 5. Verify the result

- Run the formatter, linter and tests in that order, and send failures back as feedback like step 4. Take the patch back first if the next answer starts from the old files.
- For whole-file rewrites, compare the line counts and the list of functions or headings before and after. A file that lost a third of its lines in a "small fix" lost content. For Python, see below.
- Show the person the diff of what was applied, not the model's description of it.
- Commit each accepted change separately, so one bad edit can be reverted alone.

```python
import ast
import io
import re
import tokenize
from collections import Counter

def names(source: str) -> Counter[str]:
    """Functions, classes and methods with their place, such as Cart.add, and how often each stands there.
    (A set of names would not show what stands there twice.)"""
    found: Counter[str] = Counter()

    def look(nodes: list[ast.stmt], place: str = "") -> None:
        for node in nodes:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                found[place + node.name] += 1
                if isinstance(node, ast.ClassDef):
                    look(node.body, f"{place}{node.name}.")

    look(ast.parse(source).body)                     # SyntaxError: the new version is no Python at all
    return found

def comments(source: str) -> dict[int, str]:
    """Every comment with the number of its line."""
    tokens = tokenize.generate_tokens(io.StringIO(source).readline)
    return {token.start[0]: token.string for token in tokens if token.type == tokenize.COMMENT}

before, after, known = names(old), names(new), set(comments(old).values())
dropped = [name for name in before if name not in after]
pasted_twice = [name for name in after if after[name] > max(1, before[name])]
placeholders = [line for line, text in comments(new).items()
                if text not in known and re.search(r"\.\.\.|unchanged|existing code|rest of", text, re.I)]
```

## Gotchas

- A change can apply cleanly and still be wrong: a model that keeps the old function header as a context line and adds the new one below it leaves two definitions. Only step 5 catches this; linters report it as a redefinition.
- Placeholders such as `// ... existing code ...` in whole-file output delete everything they stand for when written to disk. Search the output for them before writing and reject it if any are found. No list of fixed sentences catches them, so look at every comment that the old file does not have, as `placeholders` above does.
- Line endings: a patch made from LF text applied to a CRLF file, or the reverse, fails in strict tools. Keep the file's line endings when writing.
- Typographic quotes and non-breaking spaces copied from chat interfaces break exact matching in context lines. Do not "fix" them in the file; let the applier match through them.
- A file that changed after the model read it: re-send the current version and ask again rather than forcing the old edit in.
- Generated, minified or lock files (`package-lock.json`, `*.min.js`) should be regenerated by their tool, not edited by a model.
- Binary files cannot be patched. Refuse such edits and say so.
