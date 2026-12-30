"""Aggregate graded eval runs of a skill into benchmark.json.

Reads the workspace layout of the Agent Skills evaluation guide::

    iteration-1/
        eval-<name>/
            with_skill/      grading.json, timing.json   (or run-1/, run-2/, ... each with them)
            without_skill/   grading.json, timing.json

and reports pass rate, time and tokens per configuration, the difference the
skill makes, and which assertions tell the configurations apart.
"""

from __future__ import annotations

import json
import statistics
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

BASELINES = ("without_skill", "old_skill", "baseline")


@dataclass
class Run:
    eval: str
    config: str
    path: Path
    passed: int
    total: int
    seconds: float | None
    tokens: int | None
    assertions: dict[str, bool] = field(default_factory=dict)

    @property
    def pass_rate(self) -> float:
        return self.passed / self.total if self.total else 0.0


def _load(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise ValueError(f"{path}: {error}") from error
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected an object")
    return data


def _passed(value: object) -> bool:
    """Graders sometimes write "true" or "false" as text."""
    return value.strip().lower() in ("true", "yes", "pass", "passed") if isinstance(value, str) else bool(value)


def _run(eval_name: str, config: str, folder: Path) -> Run:
    path = folder / "grading.json"
    grading = _load(path)
    results = grading.get("assertion_results") or []
    if not isinstance(results, list) or not all(isinstance(r, dict) for r in results):
        raise ValueError(f"{path}: assertion_results must be a list of objects")
    assertions: dict[str, bool] = {}
    for i, result in enumerate(results, 1):
        text = label = str(result.get("text") or f"assertion {i}")
        number = 2
        while label in assertions:
            label, number = f"{text} ({number})", number + 1
        assertions[label] = _passed(result.get("passed"))
    summary = grading.get("summary") or {}
    passed, total = sum(assertions.values()), len(assertions)
    if not assertions and isinstance(summary, dict):
        passed, total = int(summary.get("passed") or 0), int(summary.get("total") or 0)
    if not 0 <= passed <= total or not total:
        raise ValueError(f"{path}: no graded assertions ({passed} passed of {total})")
    seconds = tokens = None
    if (folder / "timing.json").exists():
        timing = _load(folder / "timing.json")
        if timing.get("duration_ms") is not None:
            seconds = float(timing["duration_ms"]) / 1000
        elif timing.get("total_duration_seconds") is not None:
            seconds = float(timing["total_duration_seconds"])
        if timing.get("total_tokens") is not None:
            tokens = int(timing["total_tokens"])
    return Run(eval_name, config, folder, passed, total, seconds, tokens, assertions)


def collect(iteration: Path) -> list[Run]:
    """Every graded run under an iteration folder."""
    runs = []
    for eval_dir in sorted(p for p in Path(iteration).iterdir() if p.is_dir()):
        for config_dir in sorted(p for p in eval_dir.iterdir() if p.is_dir()):
            if (config_dir / "grading.json").exists():
                runs.append(_run(eval_dir.name, config_dir.name, config_dir))
            for run_dir in sorted(p for p in config_dir.iterdir() if p.is_dir() and (p / "grading.json").exists()):
                runs.append(_run(eval_dir.name, config_dir.name, run_dir))
    if not runs:
        raise ValueError(f"no grading.json files under {iteration}")
    return runs


def _stats(values: list[float]) -> dict[str, float | None]:
    return {"mean": round(statistics.fmean(values), 4) if values else None,
            "stddev": round(statistics.stdev(values), 4) if len(values) > 1 else None}


MEASURES: dict[str, Callable[[Run], float | None]] = {
    "pass_rate": lambda run: run.pass_rate, "time_seconds": lambda run: run.seconds, "tokens": lambda run: run.tokens}


def _values(runs: list[Run], key: str) -> list[float]:
    return [float(v) for v in map(MEASURES[key], runs) if v is not None]


def _difference(runs: list[Run], primary: str, baseline: str, key: str) -> float | None:
    """Mean difference within the tasks that both configurations ran, so that neither gains from
    easier tasks. A task counts as often as it was run by the configuration with fewer runs."""
    total, weights = 0.0, 0
    for name in sorted({r.eval for r in runs}):
        a, b = (_values([r for r in runs if r.eval == name and r.config == c], key) for c in (primary, baseline))
        if a and b:
            weight = min(len(a), len(b))
            total += weight * (statistics.fmean(a) - statistics.fmean(b))
            weights += weight
    return round(total / weights, 4) + 0.0 if weights else None


def summarize(runs: list[Run], primary: str | None = None, baseline: str | None = None) -> dict[str, Any]:
    """The benchmark.json content."""
    configs = sorted({r.config for r in runs}, key=lambda c: (c in BASELINES, c))
    for chosen in (primary, baseline):
        if chosen is not None and chosen not in configs:
            raise ValueError(f"no runs of the configuration '{chosen}'; there are {', '.join(configs)}")
    baseline = baseline or next((c for c in BASELINES if c in configs and c != primary), None)
    primary = primary or next((c for c in ("with_skill", *configs) if c in configs and c != baseline), None)
    if primary is not None and primary == baseline:
        raise ValueError(f"'{primary}' cannot be compared with itself")
    summary: dict[str, Any] = {}
    for config in configs:
        mine = [r for r in runs if r.config == config]
        summary[config] = {"runs": len(mine), **{key: _stats(_values(mine, key)) for key in MEASURES}}
    result: dict[str, Any] = {"run_summary": summary}
    if primary and baseline:
        summary["delta"] = {key: _difference(runs, primary, baseline, key) for key in MEASURES}
        ran = [{r.eval for r in runs if r.config == c} for c in (primary, baseline)]
        result["compared"] = {"primary": primary, "baseline": baseline, "evals": sorted(ran[0] & ran[1]),
                              "left_out": sorted(ran[0] ^ ran[1])}
        result["assertions"] = _assertions(runs, primary, baseline)
    result["evals"] = {
        name: {config: round(statistics.fmean([r.pass_rate for r in runs if r.eval == name and r.config == config]), 4)
               for config in configs if any(r.eval == name and r.config == config for r in runs)}
        for name in sorted({r.eval for r in runs})
    }
    return result


def _assertions(runs: list[Run], primary: str, baseline: str) -> dict[str, list[str]]:
    rates: dict[tuple[str, str], dict[str, list[bool]]] = {}
    for run in runs:
        for text, passed in run.assertions.items():
            rates.setdefault((run.eval, text), {}).setdefault(run.config, []).append(passed)
    groups: dict[str, list[str]] = {"skill_only": [], "baseline_only": [], "always_pass": [], "always_fail": [], "flaky": []}
    for (eval_name, text), by_config in sorted(rates.items()):
        if primary not in by_config or baseline not in by_config:
            continue
        a = sum(by_config[primary]) / len(by_config[primary])
        b = sum(by_config[baseline]) / len(by_config[baseline])
        label = f"{eval_name}: {text}"
        if 0 < a < 1 or 0 < b < 1:
            groups["flaky"].append(label)
        if a == 1 and b == 1:
            groups["always_pass"].append(label)
        elif a == 0 and b == 0:
            groups["always_fail"].append(label)
        elif b == 0:
            groups["skill_only"].append(label)
        elif a == 0:
            groups["baseline_only"].append(label)
    return groups


def to_text(result: dict[str, Any]) -> str:
    """A short summary for the terminal."""
    lines = []
    summary = result["run_summary"]
    for config, data in summary.items():
        if config == "delta":
            continue
        rate, secs, toks = data["pass_rate"], data["time_seconds"], data["tokens"]
        part = f"{config:<14} {data['runs']:>3} runs  pass rate {rate['mean']:.0%}"
        if rate["stddev"] is not None:
            part += f" (sd {rate['stddev']:.2f})"
        if secs["mean"] is not None:
            part += f"  time {secs['mean']:.1f} s"
        if toks["mean"] is not None:
            part += f"  tokens {toks['mean']:,.0f}"
        lines.append(part)
    compared = result.get("compared", {})
    if compared and not compared["evals"]:
        lines.append(f"difference: no task has runs of both {compared['primary']} and {compared['baseline']}")
    elif compared:
        d = summary["delta"]
        part = f"{'difference':<14}           pass rate {d['pass_rate'] * 100:+.0f} points"
        if d["time_seconds"] is not None:
            part += f"  time {d['time_seconds']:+.1f} s"
        if d["tokens"] is not None:
            part += f"  tokens {d['tokens']:+,.0f}"
        lines.append(part)
        if compared["left_out"]:
            lines.append(f"not in the difference, run by one of them only: {', '.join(compared['left_out'])}")
    names = {"skill_only": "passed only with the skill", "baseline_only": "passed only without the skill (check these)",
             "always_pass": "always pass in both (they do not measure the skill)", "always_fail": "always fail in both (check the assertion or the task)",
             "flaky": "flaky (results differ between runs)"}
    for key, title in names.items():
        items = result.get("assertions", {}).get(key) or []
        if items:
            lines.append(f"\n{title}:")
            lines.extend(f"  {item}" for item in items)
    return "\n".join(lines)
