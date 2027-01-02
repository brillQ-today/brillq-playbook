"""Carries out the changes that a model names for several files: all of them, or none."""

from pathlib import Path

BEGIN, MIDDLE, END = "<<<<<<< SEARCH", "=======", ">>>>>>> REPLACE"
Block = tuple[str, list[str], list[str]]


def _blocks(reply: str) -> list[Block]:
    blocks: list[Block] = []
    name, part = "", None
    parts: list[list[str]] = [[], []]
    for line in reply.splitlines():
        mark = line.strip()
        if part is None:
            if mark == BEGIN:
                part, parts = 0, [[], []]
            elif mark and not mark.startswith("```"):
                name = mark.strip("`*")
        elif part == 0 and mark == MIDDLE:
            part = 1
        elif part == 1 and mark == END:
            blocks.append((name, *parts))
            part = None
        else:
            parts[part].append(line)
    if part is not None:
        raise ValueError(f"{name}: the block is not complete")
    if not blocks:
        raise ValueError("there is no block in the reply")
    return blocks


def _inside(root: Path, name: str) -> Path:
    path = (root / name).resolve()
    if not path.is_relative_to(root) or path == root or ".git" in path.relative_to(root).parts or ".git" in Path(name).parts:
        raise ValueError(f"{name}: this file may not be changed")
    return path


def _replaced(text: str, search: list[str], replace: list[str]) -> str:
    lines = text.splitlines(keepends=True)
    known = [line.rstrip("\r\n") for line in lines]
    places = [start for start in range(len(known) - len(search) + 1) if known[start:start + len(search)] == search]
    if len(places) != 1:
        raise ValueError(f"the lines from {search[0]!r} on stand in {len(places)} places")
    ending = "\r\n" if "\r\n" in text else "\n"
    lines[places[0]:places[0] + len(search)] = [line + ending for line in replace]
    return "".join(lines)


def apply_all(root: str, reply: str) -> list[str]:
    folder = Path(root).resolve()
    made: dict[Path, str] = {}
    for name, search, replace in _blocks(reply):
        path = _inside(folder, name)
        if search:
            if path not in made:
                if not path.is_file():
                    raise ValueError(f"{name}: there is no such file")
                made[path] = path.read_bytes().decode("utf-8")
            try:
                made[path] = _replaced(made[path], search, replace)
            except ValueError as error:
                raise ValueError(f"{name}: {error}") from error
        elif path in made or path.exists():
            raise ValueError(f"{name}: the file exists already")
        else:
            made[path] = "".join(f"{line}\n" for line in replace)
    for path, text in made.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
    return sorted(path.relative_to(folder).as_posix() for path in made)
