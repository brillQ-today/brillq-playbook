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
from dataclasses import dataclass, field
from pathlib import Path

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


def _load(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"{path}: {error}") from error


def _run(eval_name: str, config: str, folder: Path) -> Run:
    grading = _load(folder / "grading.json")
    results = grading.get("assertion_results") or []
    assertions = {str(r.get("text", f"assertion {i}")): bool(r.get("passed")) for i, r in enumerate(results, 1)}
    summary = grading.get("summary") or {}
    passed = int(summary.get("passed", sum(assertions.values())))
    total = int(summary.get("total", len(assertions)))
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


def _stats(values: list[float]) -> dict:
    if not values:
        return {"mean": None, "stddev": None}
    return {"mean": round(statistics.fmean(values), 4),
            "stddev": round(statistics.stdev(values), 4) if len(values) > 1 else 0.0}


def summarize(runs: list[Run], primary: str | None = None, baseline: str | None = None) -> dict:
    """The benchmark.json content."""
    configs = sorted({r.config for r in runs}, key=lambda c: (c in BASELINES, c))
    baseline = baseline or next((c for c in configs if c in BASELINES), None)
    primary = primary or next((c for c in configs if c != baseline), None)
    summary: dict = {}
    for config in configs:
        mine = [r for r in runs if r.config == config]
        summary[config] = {
            "runs": len(mine),
            "pass_rate": _stats([r.pass_rate for r in mine]),
            "time_seconds": _stats([r.seconds for r in mine if r.seconds is not None]),
            "tokens": _stats([float(r.tokens) for r in mine if r.tokens is not None]),
        }
    result: dict = {"run_summary": summary}
    if primary and baseline and primary in summary and baseline in summary:
        delta = {}
        for key in ("pass_rate", "time_seconds", "tokens"):
            a, b = summary[primary][key]["mean"], summary[baseline][key]["mean"]
            delta[key] = round(a - b, 4) if a is not None and b is not None else None
        summary["delta"] = delta
        result["compared"] = {"primary": primary, "baseline": baseline}
        result["assertions"] = _assertions(runs, primary, baseline)
    result["evals"] = {
        name: {config: round(statistics.fmean([r.pass_rate for r in runs if r.eval == name and r.config == config]), 4)
               for config in configs if any(r.eval == name and r.config == config for r in runs)}
        for name in sorted({r.eval for r in runs})
    }
    return result


def _assertions(runs: list[Run], primary: str, baseline: str) -> dict:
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
        elif a > b:
            groups["skill_only"].append(label)
        elif b > a:
            groups["baseline_only"].append(label)
    return groups


def to_text(result: dict) -> str:
    """A short summary for the terminal."""
    lines = []
    summary = result["run_summary"]
    for config, data in summary.items():
        if config == "delta":
            continue
        rate, secs, toks = data["pass_rate"], data["time_seconds"], data["tokens"]
        part = f"{config:<14} {data['runs']:>3} runs  pass rate {rate['mean']:.0%} (sd {rate['stddev']:.2f})"
        if secs["mean"] is not None:
            part += f"  time {secs['mean']:.1f} s"
        if toks["mean"] is not None:
            part += f"  tokens {toks['mean']:,.0f}"
        lines.append(part)
    if "delta" in summary:
        d = summary["delta"]
        part = f"{'difference':<14}           pass rate {d['pass_rate'] * 100:+.0f} points"
        if d["time_seconds"] is not None:
            part += f"  time {d['time_seconds']:+.1f} s"
        if d["tokens"] is not None:
            part += f"  tokens {d['tokens']:+,.0f}"
        lines.append(part)
    names = {"skill_only": "passed only with the skill", "baseline_only": "passed only without the skill (check these)",
             "always_pass": "always pass in both (they do not measure the skill)", "always_fail": "always fail in both (check the assertion or the task)",
             "flaky": "flaky (results differ between runs)"}
    for key, title in names.items():
        items = result.get("assertions", {}).get(key) or []
        if items:
            lines.append(f"\n{title}:")
            lines.extend(f"  {item}" for item in items)
    return "\n".join(lines)
