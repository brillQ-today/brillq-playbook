"""Looks for what gets lost when a model writes a Python file anew."""

import ast
import io
import re
import tokenize
from collections import Counter

PLACEHOLDER = re.compile(r"\.\.\.|…|\bunchanged\b|\bexisting code\b|\brest of\b", re.I)
Definition = ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef


def _names(tree: ast.Module) -> Counter[str]:
    found: Counter[str] = Counter()

    def look(nodes: list[ast.stmt], prefix: str) -> None:
        for node in nodes:
            if isinstance(node, Definition):
                found[prefix + node.name] += 1
                if isinstance(node, ast.ClassDef):
                    look(node.body, f"{prefix}{node.name}.")

    look(tree.body, "")
    return found


def _comments(text: str) -> list[tuple[int, str]]:
    return [(token.start[0], token.string) for token in tokenize.generate_tokens(io.StringIO(text).readline) if token.type == tokenize.COMMENT]


def problems(old: str, new: str, allowed: tuple[str, ...] = ()) -> list[str]:
    try:
        now = _names(ast.parse(new))
    except SyntaxError as error:
        return [f"the new version is no valid Python: {error}"]
    before, known = _names(ast.parse(old)), {comment for _, comment in _comments(old)}
    return [
        *(f"line {number} is a placeholder: {comment}" for number, comment in _comments(new) if PLACEHOLDER.search(comment) and comment not in known),
        *(f"{name} is gone" for name in before if name not in now and name not in allowed),
        *(f"{name} stands there {count} times" for name, count in now.items() if count > max(before[name], 1)),
    ]
