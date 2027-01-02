"""Deterministic CPU-first experiment harness for AiForge (pure stdlib).

Runs multi-seed trials, records real environment metadata, mechanically checks
the pre-registered threshold/direction, logs tamper-evident entries through
experiments.py, and optionally links PRIMARY_EXPERIMENT evidence in ledger.py.
"""

from __future__ import annotations

import argparse
import math
import os
import platform
import resource
import statistics
import sys
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from aiforge.experiments import log_run
from aiforge.ledger import add_evidence

DIRECTIONS = ("higher_is_better", "lower_is_better")


@dataclass(frozen=True)
class ExperimentSpec:
    experiment_id: str
    hypothesis: str
    falsification_criterion: str
    seeds: tuple[int, ...]
    metric_name: str
    direction: str
    threshold: float
    claim_id: str | None = None
    scope_condition: str = "local_cpu_only"

    def validate(self) -> None:
        if not self.experiment_id.strip():
            raise ValueError("experiment_id must be non-empty")
        if not self.hypothesis.strip():
            raise ValueError("hypothesis must be non-empty")
        if not self.falsification_criterion.strip():
            raise ValueError("falsification_criterion must be non-empty")
        if not self.seeds or not all(isinstance(s, int) and not isinstance(s, bool) for s in self.seeds):
            raise ValueError("seeds must be a non-empty tuple of ints")
        if not self.metric_name.strip():
            raise ValueError("metric_name must be non-empty")
        if self.direction not in DIRECTIONS:
            raise ValueError(f"direction must be one of {DIRECTIONS}")
        if isinstance(self.threshold, bool) or not isinstance(self.threshold, (int, float)):
            raise ValueError("threshold must be a finite number")
        if not math.isfinite(float(self.threshold)):
            raise ValueError("threshold must be finite (no NaN/Infinity)")


def _extract_metric(result: Any, metric_name: str) -> float:
    raw = result[metric_name] if isinstance(result, dict) else result
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise TypeError(f"Trial metric {metric_name!r} must be numeric, got {type(raw).__name__}")
    val = float(raw)
    if not math.isfinite(val):
        raise ValueError(f"Trial metric {metric_name!r} must be finite, got {val!r}")
    return val


def evaluate_threshold(mean_value: float, direction: str, threshold: float) -> bool:
    if direction == "higher_is_better":
        return mean_value >= threshold
    if direction == "lower_is_better":
        return mean_value <= threshold
    raise ValueError(f"Unsupported direction: {direction!r}")


def _env_snapshot() -> dict[str, Any]:
    rss_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return {
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "cpu_count": os.cpu_count(),
        "max_rss_kb": rss_kb,
    }


def run_experiment(
    spec: ExperimentSpec,
    trial_fn: Callable[[int], Any],
    *,
    runs_path: Path,
    ledger_path: Path | None = None,
    actor: str = "aiforge-harness",
    source_ref: str | None = None,
    uncertainty: str = "single local CPU run; not independently reproduced",
) -> dict[str, Any]:
    """Execute spec across seeds, log hash-chained run, and optionally attach ledger evidence."""
    spec.validate()
    per_seed: dict[str, Any] = {}
    values: list[float] = []
    errors: list[dict[str, str]] = []

    t0 = time.perf_counter()
    for seed in spec.seeds:
        st = time.perf_counter()
        try:
            value = _extract_metric(trial_fn(seed), spec.metric_name)
            elapsed_ms = round((time.perf_counter() - st) * 1000.0, 3)
            values.append(value)
            per_seed[str(seed)] = {"value": value, "elapsed_ms": elapsed_ms, "status": "OK"}
        except Exception as exc:  # record failures honestly instead of dropping seeds
            elapsed_ms = round((time.perf_counter() - st) * 1000.0, 3)
            msg = f"{type(exc).__name__}: {exc}"
            errors.append({"seed": str(seed), "error": msg})
            per_seed[str(seed)] = {"error": msg, "elapsed_ms": elapsed_ms, "status": "ERROR"}
    total_ms = round((time.perf_counter() - t0) * 1000.0, 3)

    if errors or not values:
        verdict = "ERROR"
        passed = False
    else:
        mean_val = statistics.fmean(values)
        passed = evaluate_threshold(mean_val, spec.direction, float(spec.threshold))
        verdict = "SUPPORTED_LOCAL" if passed else "FALSIFIED"

    metrics: dict[str, Any] = {
        "metric_name": spec.metric_name,
        "direction": spec.direction,
        "threshold": float(spec.threshold),
        "n_seeds": len(spec.seeds),
        "n_ok": len(values),
        "n_failed": len(errors),
        "passed_threshold": passed,
        "wall_ms": total_ms,
        "per_seed": per_seed,
        "environment": _env_snapshot(),
    }
    if values:
        metrics["mean"] = round(statistics.fmean(values), 6)
        metrics["min"] = round(min(values), 6)
        metrics["max"] = round(max(values), 6)
        metrics["std"] = round(statistics.stdev(values), 6) if len(values) > 1 else 0.0
    if errors:
        metrics["errors"] = errors

    run_record = log_run(
        runs_path,
        experiment_id=spec.experiment_id,
        hypothesis=spec.hypothesis,
        falsification_criterion=spec.falsification_criterion,
        seeds=list(spec.seeds),
        metrics=metrics,
        scope_condition=spec.scope_condition,
        verdict=verdict,
        notes=uncertainty,
    )

    evidence_record = None
    if ledger_path is not None and spec.claim_id is not None:
        ev_direction = {
            "SUPPORTED_LOCAL": "SUPPORT",
            "FALSIFIED": "COUNTER",
            "ERROR": "METHOD_LIMITATION",
        }[verdict]
        summary_val = metrics.get("mean", "no valid trials")
        evidence_record = add_evidence(
            ledger_path,
            claim_id=spec.claim_id,
            direction=ev_direction,
            source_tier="PRIMARY_EXPERIMENT",
            source_ref=source_ref or f"runs:{spec.experiment_id}",
            summary=(
                f"{spec.metric_name} mean={summary_val} vs threshold={spec.threshold} "
                f"({spec.direction}), verdict={verdict}, seeds={len(spec.seeds)}, failed={len(errors)}"
            ),
            uncertainty=uncertainty,
            added_by=actor,
            experiment_run_sha256=run_record["record_sha256"],
            runs_path=runs_path,
        )

    return {"run": run_record, "evidence": evidence_record}


def _builtin_retrieval_trial(seed: int) -> float:
    """Self-contained synthetic Hinglish + exact-ID retrieval eval (MRR)."""
    import json
    import random

    from aiforge.search import build_index, search

    rng = random.Random(seed)
    docs = [
        {"doc_id": "p1", "project_scope": "bench", "title": "Audit", "text": "samajh nahi kyaa galti drift"},
        {"doc_id": "p2", "project_scope": "bench", "title": "Paper", "text": "10.48550/arxiv.2608.05179 verification gap"},
        {"doc_id": "p3", "project_scope": "bench", "title": "Noise", "text": "unrelated quantum lattice geometry"},
        {"doc_id": "p4", "project_scope": "bench", "title": "Memory", "text": "episodic causal state persistence"},
    ]
    rng.shuffle(docs)
    queries = [
        ("smjh nhi drift", "p1"),
        ("2608.05179", "p2"),
        ("kya galati", "p1"),
        ("episodic state", "p4"),
    ]
    with tempfile.TemporaryDirectory() as td:
        corpus = Path(td) / "corpus.jsonl"
        db = Path(td) / "search.db"
        corpus.write_text("\n".join(json.dumps(d) for d in docs) + "\n", encoding="utf-8")
        build_index(corpus, db)
        rr_total = 0.0
        for query, expected_id in queries:
            hits = search(query, project_scope="bench", db_path=db, limit=4)
            ids = [h["doc_id"] for h in hits]
            rr_total += (1.0 / (ids.index(expected_id) + 1)) if expected_id in ids else 0.0
        return rr_total / len(queries)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AiForge deterministic experiment harness")
    parser.add_argument("--builtin-smoke", action="store_true", help="Run built-in synthetic retrieval MRR eval")
    parser.add_argument("--runs", type=Path, default=None, help="Output JSONL runs file (defaults to temp dir)")
    args = parser.parse_args(argv)
    if not args.builtin_smoke:
        parser.error("Pass --builtin-smoke to run the built-in self-contained check.")

    spec = ExperimentSpec(
        experiment_id="exp-builtin-search-mrr",
        hypothesis="Pure-stdlib FTS5 + Hinglish normalizer achieves MRR >= 0.9 on synthetic variant/ID queries",
        falsification_criterion="Mean MRR across seeds [11, 22, 33] < 0.9 or any seed raises",
        seeds=(11, 22, 33),
        metric_name="mrr",
        direction="higher_is_better",
        threshold=0.9,
    )
    if args.runs is not None:
        result = run_experiment(spec, _builtin_retrieval_trial, runs_path=args.runs)
    else:
        with tempfile.TemporaryDirectory() as td:
            result = run_experiment(spec, _builtin_retrieval_trial, runs_path=Path(td) / "runs.jsonl")
    run = result["run"]
    m = run["metrics"]
    print(
        f"{run['verdict']} | {run['experiment_id']} | mean={m.get('mean')} std={m.get('std')} "
        f"| seeds={m['n_ok']}/{m['n_seeds']} | wall_ms={m['wall_ms']} | sha={run['record_sha256'][:12]}"
    )
    return 0 if run["verdict"] == "SUPPORTED_LOCAL" else 1


if __name__ == "__main__":
    raise SystemExit(main())
