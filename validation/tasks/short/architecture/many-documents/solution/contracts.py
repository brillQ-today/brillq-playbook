"""Asks a model about many contracts, ten at a time, and puts the answers together."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

Contract = dict[str, str]
Model = Callable[[str, list[Contract]], list[str]]
GROUP, AT_ONCE, TRIES = 10, 5, 3


def _ask(question: str, group: list[Contract], model: Model) -> set[str]:
    """The ids of this group that fit. When the model fails again and again, its error goes on."""
    known = {contract["id"] for contract in group}
    for number in range(1, TRIES + 1):
        try:
            return known & set(model(question, group))  # the model sometimes invents an id
        except Exception as error:
            if number == TRIES:
                raise RuntimeError(f"the contracts {group[0]['id']} to {group[-1]['id']} could not be read: {error!r}") from error
    return set()


def find(question: str, contracts: list[Contract], model: Model) -> list[str]:
    groups = [contracts[i:i + GROUP] for i in range(0, len(contracts), GROUP)]
    with ThreadPoolExecutor(AT_ONCE) as pool:
        return sorted(set().union(*pool.map(lambda group: _ask(question, group, model), groups)))
