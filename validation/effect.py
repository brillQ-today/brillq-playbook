"""What the runs in agents.csv and choices.csv say: do agents work better with the skills of this package?

``agents.py`` makes both tables. Each row of agents.csv is one run of one agent. ``run.py`` prints the figures of this
file and compares them with results.json. The tasks whose briefs name every requirement and the short requests, which do
not say everything, are two experiments, and each has its own figures. For the tables in another folder:

    python validation/effect.py FOLDER
"""

from __future__ import annotations

import csv
import random
import sys
from collections import defaultdict
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
RESAMPLES = 4000
SHORT = "short/"  # the folder of the requests that do not say everything
READ_AGAIN, WRITTEN = 0.1, 5  # what a token costs that a provider still has in its memory, or that the model writes; one that it reads costs 1

Run = dict[str, Any]
Pair = tuple[float, float]  # a sum and what it is divided by


def load(path: Path) -> list[dict[str, str]]:
    with open(path, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def runs(folder: Path) -> list[Run]:
    found = []
    for row in load(folder / "agents.csv"):
        run: Run = {key: float(row[key]) for key in ("replies", "read", "read_again", "written", "seconds", "waited", "checks", "asked", "lines", "findings", "complexity", "broken")}
        failed = row["failed"].split()
        found.append({**run, "model": row["model"], "task": row["task"], "skill": row["skill"] == "1", "run": int(row["run"]), "finished": row["finished"] == "1",
                      "failed": len(failed), "failed besides": sum(name.startswith("check_needed_") for name in failed)})
    return found


def cost(run: Run) -> float:
    """Tokens, each counted at its usual price: as many tokens that are read for the first time cost the same."""
    return float(run["read"] - run["read_again"] + READ_AGAIN * run["read_again"] + WRITTEN * run["written"])


def _mean(value: Callable[[Run], float]) -> Callable[[list[Run]], Pair]:
    return lambda cell: (sum(map(value, cell)) / len(cell), 1.0)


def _ratio(top: Callable[[Run], float], bottom: Callable[[Run], float]) -> Callable[[list[Run]], Pair]:
    return lambda cell: (sum(map(top, cell)) / len(cell), sum(map(bottom, cell)) / len(cell))


# What is measured. Every figure is a sum over all tasks and models, divided by another one.
MEASURES: dict[str, Callable[[list[Run]], Pair]] = {
    "requirements met": _mean(lambda run: 1 - run["failed"] / run["checks"]),
    "requirements met that the request does not name": _mean(lambda run: 1 - run["failed besides"] / (run["checks"] - run["asked"])),
    "requirements met that the request names": _mean(lambda run: 1 - (run["failed"] - run["failed besides"]) / run["asked"]),
    "tasks solved in full": _mean(lambda run: not run["failed"]),
    "tasks solved in all three runs": lambda cell: (float(not any(run["failed"] for run in cell)), 1.0),
    "errors in a task": _mean(lambda run: run["failed"]),
    "tokens read": _mean(lambda run: run["read"]),
    "tokens written": _mean(lambda run: run["written"]),
    "cost of a task": _mean(cost),
    "cost of a solved task": _ratio(cost, lambda run: not run["failed"]),
    "seconds for a task": _mean(lambda run: run["seconds"] + run["waited"]),
    "lines of code": _mean(lambda run: run["lines"]),
    "findings of Ruff in 100 lines": _ratio(lambda run: 100 * run["findings"], lambda run: run["lines"]),
    "branches of a function": _mean(lambda run: run["complexity"]),
    "files that Python cannot read": _mean(lambda run: run["broken"]),
}
BESIDES, NAMED = list(MEASURES)[1:3]  # only a short request has requirements that it does not name
RELATIVE = {"tokens read", "tokens written", "cost of a task", "cost of a solved task", "seconds for a task", "lines of code"}  # compared in percent

Cells = dict[tuple[str, str], tuple[Pair, Pair]]  # for a model and a task: with the skill, and without it


def cells(found: Iterable[Run], measure: str) -> Cells:
    grouped: dict[tuple[str, str], dict[bool, list[Run]]] = defaultdict(lambda: {True: [], False: []})
    for run in found:
        grouped[run["model"], run["task"]][run["skill"]].append(run)
    return {place: (MEASURES[measure](arms[True]), MEASURES[measure](arms[False])) for place, arms in grouped.items()}


def _compared(weighted: Iterable[tuple[tuple[Pair, Pair], int]], relative: bool) -> tuple[float, float, float] | None:
    """The figure with the skill, without it, and the difference between them."""
    sums = [[0.0, 0.0], [0.0, 0.0]]
    for arms, weight in weighted:
        for arm, (top, bottom) in zip(sums, arms, strict=True):
            arm[0] += weight * top
            arm[1] += weight * bottom
    if not sums[0][1] or not sums[1][1] or (relative and not sums[1][0]):
        return None  # nothing was solved, so there is no cost of a solved task
    having, without = (top / bottom for top, bottom in sums)
    return having, without, having / without - 1 if relative else having - without


def _drawn(names: list[str], chance: random.Random) -> dict[str, int]:
    drawn = chance.choices(names, k=len(names))
    return {name: drawn.count(name) for name in names}


def compare(found: list[Run], measure: str, others: bool = True) -> dict[str, Any]:
    """The measure with and without the skill. The 95% intervals say how much it would vary with other tasks and, if
    ``others``, with other models: both are drawn again and again with replacement (Owen, 2007)."""
    made = cells(found, measure)
    relative = measure in RELATIVE
    whole = _compared(((arms, 1) for arms in made.values()), relative)
    names = ("with", "without", "difference")
    if whole is None:
        return dict.fromkeys(names)
    chance = random.Random(measure)
    models, tasks = sorted({model for model, _ in made}), sorted({task for _, task in made})
    drawn = []
    for _ in range(RESAMPLES):
        of_model = _drawn(models, chance) if others else dict.fromkeys(models, 1)
        of_task = _drawn(tasks, chance)
        result = _compared(((arms, of_model[model] * of_task[task]) for (model, task), arms in made.items()), relative)
        if result is not None:
            drawn.append(result)
    sortedly = [sorted(values) for values in zip(*drawn, strict=True)]
    return {name: {"value": round(value, 4), "interval": [round(values[int(len(values) * share)], 4) for share in (0.025, 0.975)]}
            for name, value, values in zip(names, whole, sortedly, strict=True)}


def better_and_worse(found: list[Run], measure: str = "requirements met") -> dict[str, int]:
    """For how many pairs of a model and a task more requirements were met with the skill, and for how many fewer."""
    made = cells(found, measure).values()
    return {"better": sum(a[0] > b[0] + 1e-9 for a, b in made), "worse": sum(a[0] < b[0] - 1e-9 for a, b in made), "the same": sum(abs(a[0] - b[0]) <= 1e-9 for a, b in made)}


def chosen(folder: Path) -> dict[str, Any]:
    """Whether a model that sees the names and descriptions of the ten skills picks the one that the task was written for."""
    rows = load(folder / "choices.csv")
    for_a_skill = [row for row in rows if "/" in row["task"]]
    other = [row for row in rows if "/" not in row["task"]]

    def right(row: dict[str, str]) -> bool:
        return row["chosen"] == (f"brillq-agent-{row['task'].split('/')[0]}" if "/" in row["task"] else "NONE")

    def share(part: list[dict[str, str]]) -> dict[str, int]:
        return {"asked": len(part), "right": sum(map(right, part))}

    models = sorted({row["model"] for row in rows})
    return {"tasks for a skill": share(for_a_skill), "other tasks": share(other),
            "by model": {model: {"tasks for a skill": share([row for row in for_a_skill if row["model"] == model]),
                                 "other tasks": share([row for row in other if row["model"] == model])} for model in models}}


def finished(found: list[Run]) -> tuple[list[Run], dict[str, list[Run]]]:
    """The runs of the models that did every task as often as planned, and those of each other model. A machine is given six hours,
    and a model may be too slow for that. What it did finish are its shorter runs, so they do not count with the rest."""
    planned = 2 * len({run["task"] for run in found}) * len({run["run"] for run in found})
    own: dict[str, list[Run]] = defaultdict(list)
    for run in found:
        own[run["model"]].append(run)
    return [run for run in found if len(own[run["model"]]) == planned], {model: own[model] for model in sorted(own) if len(own[model]) < planned}


def unfinished(own: list[Run], planned: int, measure: str = "requirements met") -> dict[str, Any]:
    """How far a model got, and what it did in the tasks that it finished both with the skill and without it."""
    both = {(run["task"], run["run"]) for run in own if run["skill"]} & {(run["task"], run["run"]) for run in own if not run["skill"]}
    pairs = [run for run in own if (run["task"], run["run"]) in both]
    return {"runs": len(own), "planned": planned, "pairs of runs": len(both), "tasks": len({run["task"] for run in pairs}),
            **({measure: compare(pairs, measure, others=False)} if pairs else {})}


def experiment(everything: list[Run], measures: list[str]) -> dict[str, Any]:
    """The figures of one experiment. The first measure is the main one."""
    main = measures[0]
    found, slow = finished(everything)
    if not found:
        raise ValueError("agents.csv holds no model that did every task")
    models, tasks = sorted({run["model"] for run in found}), sorted({run["task"] for run in found})
    of_skill: dict[str, list[Run]] = defaultdict(list)
    for run in found:
        of_skill[run["task"].removeprefix(SHORT).split("/")[0]].append(run)
    repeated = len({run["run"] for run in found})
    once = [run for run in found if run["model"] == models[0] and run["run"] == 1 and run["skill"]]
    return {
        "tasks": len(tasks), "models": models, "runs of each": repeated, "runs": len(found), "requirements": int(sum(run["checks"] for run in once)),
        **({"requirements that the requests do not name": int(sum(run["checks"] - run["asked"] for run in once))} if main == BESIDES else {}),
        "all models": {measure: compare(found, measure) for measure in measures},
        "pairs of a model and a task": better_and_worse(found, main),
        "by model": {model: {measure: compare([run for run in found if run["model"] == model], measure, others=False) for measure in measures} for model in models},
        "by skill": {skill: {**{measure: compare(own, measure) for measure in (main, "tasks solved in full")}, **better_and_worse(own, main)} for skill, own in sorted(of_skill.items())},
        "by task": {task: {"with": whole[0], "without": whole[1]} for task in tasks
                    if (whole := [round(value, 4) for value in _compared(((arms, 1) for arms in cells([run for run in found if run["task"] == task], main).values()), False) or ()])},
        "models that did not get through": {model: unfinished(own, 2 * repeated * len(tasks), main) for model, own in slow.items()},
    }


def figures(folder: Path = HERE) -> dict[str, Any]:
    everything = runs(folder)
    if not everything:
        raise ValueError("agents.csv holds no runs")
    full, short = ([run for run in everything if run["task"].startswith(SHORT) == kind] for kind in (False, True))
    usual = [measure for measure in MEASURES if measure not in (BESIDES, NAMED)]
    return {**({"tasks that name every requirement": experiment(full, usual), "the right skill chosen": chosen(folder)} if full else {}),
            **({"requests that do not say everything": experiment(short, [BESIDES, NAMED, *usual])} if short else {})}


def text(measure: str, result: dict[str, Any]) -> list[str]:
    """One row of a table: with the skill, without it, the difference and its interval."""
    if result["difference"] is None:
        return ["-"] * 4
    share = measure.startswith(("requirements", "tasks"))
    percent = measure in RELATIVE or share

    def figure(value: float) -> str:
        return f"{100 * value:.1f}%" if share else f"{value:,.0f}" if abs(value) >= 100 else f"{value:.2f}"

    def signed(value: float) -> str:
        return f"{100 * value:+.1f}{'' if share else '%'}" if percent else f"{value:+.2f}"

    low, high = result["difference"]["interval"]
    return [figure(result["with"]["value"]), figure(result["without"]["value"]), signed(result["difference"]["value"]), f"{signed(low)} to {signed(high)}"]


COLUMNS = ["with", "without", "difference", "95% interval"]


def of_experiment(results: dict[str, Any], what: str) -> list[list[list[object]]]:
    main = next(iter(results["all models"]))
    made: list[list[list[object]]] = [[[f"{results['tasks']} {what}, {len(results['models'])} models, each {results['runs of each']} times with the skill and without", *COLUMNS],
                                       *([measure, *text(measure, own)] for measure, own in results["all models"].items())]]
    for measure in (main, "tasks solved in full", "cost of a task"):
        made.append([[f"{measure}, by model", *COLUMNS], *([model, *text(measure, own[measure])] for model, own in results["by model"].items())])
    made.append([[f"{main}, by skill", *COLUMNS, "better", "worse"], *([skill, *text(main, own[main]), own["better"], own["worse"]] for skill, own in results["by skill"].items())])
    if results["models that did not get through"]:
        made.append([[f"{main} by models that did not get through", "runs", "both ways", *COLUMNS], *(
            [model, f"{own['runs']} of {own['planned']}", own["pairs of runs"], *(text(main, own[main]) if own["pairs of runs"] else ["-"] * 4)]
            for model, own in results["models that did not get through"].items())])
    return made


def tables(results: dict[str, Any]) -> list[list[list[object]]]:
    """The figures as rows of cells, each table with a heading."""
    made: list[list[list[object]]] = []
    if "tasks that name every requirement" in results:
        made += of_experiment(results["tasks that name every requirement"], "tasks that name every requirement")
        made.append([["the right skill chosen from ten descriptions", "asked", "right"], *(
            [f"{who}, {kind}", own["asked"], own["right"]] for who, kinds in {"all models": results["the right skill chosen"], **results["the right skill chosen"]["by model"]}.items()
            for kind, own in kinds.items() if kind != "by model")])
    if "requests that do not say everything" in results:
        made += of_experiment(results["requests that do not say everything"], "requests that do not say everything")
    return made


def table(rows: list[list[object]]) -> str:
    width = [max(len(str(row[at])) for row in rows) for at in range(len(rows[0]))]
    return "\n".join("  ".join(str(cell).ljust(width[at]) if not at else str(cell).rjust(width[at])
                               for at, cell in enumerate(row)) for row in rows)


if __name__ == "__main__":
    print("\n\n".join(map(table, tables(figures(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)))))
