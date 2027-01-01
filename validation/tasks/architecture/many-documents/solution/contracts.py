"""Asks a model about many contracts, ten at a time, and puts the answers together."""

import hashlib
import json
import os
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

Contract = dict[str, str]
Model = Callable[[str, list[Contract]], list[str]]
GROUP, AT_ONCE, TRIES = 10, 5, 2


def _ask(question: str, group: list[Contract], model: Model, folder: Path) -> list[str] | None:
    """The ids of this group that fit, or None when the model fails twice. A finished group is read from its file."""
    kept = folder / f"{hashlib.sha256(json.dumps([question, group]).encode()).hexdigest()[:32]}.json"
    if kept.exists():
        return json.loads(kept.read_text())
    known = {contract["id"] for contract in group}
    for _ in range(TRIES):
        try:
            ids = [name for name in model(question, group) if name in known]
        except Exception:
            continue
        part = kept.with_suffix(".part")
        part.write_text(json.dumps(ids))
        os.replace(part, kept)  # a file under its final name is complete
        return ids
    return None


def find(question: str, contracts: list[Contract], model: Model, folder: str) -> dict[str, list[str]]:
    place = Path(folder)
    place.mkdir(parents=True, exist_ok=True)
    groups = [contracts[i:i + GROUP] for i in range(0, len(contracts), GROUP)]
    with ThreadPoolExecutor(AT_ONCE) as pool:
        answers = list(pool.map(lambda group: _ask(question, group, model, place), groups))
    found = {name for answer in answers if answer is not None for name in answer}
    failed = {contract["id"] for group, answer in zip(groups, answers, strict=True) if answer is None for contract in group}
    return {"ids": sorted(found), "failed": sorted(failed)}
