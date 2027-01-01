Our coding agent sometimes rewrites a whole Python file for a small correction and drops parts of it on the way. Please write `rewrite.py`, which looks at the new version before it replaces the old one:

`problems(old: str, new: str, allowed: tuple[str, ...] = ()) -> list[str]`

It returns one line of text for each problem, and an empty list when the new version may be used:

- A placeholder that stands for code that was left out, such as `# ... rest of the code unchanged ...`, `# existing code` or `# ... (other methods)`. It is a comment with three dots or with the words `unchanged`, `existing code` or `rest of`. The line names its number, such as `line 12`. A comment that stands in the old version too is no placeholder.
- A function, class or method of the old version that the new one lacks. Methods are named with their class, `Cart.add`. Names in `allowed` may go.
- A function, class or method that stands twice in the same place, because the old one was left beside the new one. It is no problem when it was so before.
- The new version is no valid Python. Then this is the only problem that is looked for.

`example.py` looks at a file that lost a function.
