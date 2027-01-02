"""Arm C persistent JSONL Z3 worker subprocess (optional z3-solver==5.5.0.0).

Must ONLY be invoked as an optional subprocess by benchmarks/runner.py.
Never imported by src/aiforge/. Uses z3.Bool one-hot for F2 and native z3.Bool
in PbLe/PbGe for F3, reporting encode_ms, solve_ms, wall_ms, and VmHWM KB.
"""

from __future__ import annotations

import json
import os
import resource
import sys
import time
from typing import Any

import z3


def _read_vmhwm_kb() -> int:
    """Read Linux peak RSS (VmHWM) in KiB, falling back to getrusage ru_maxrss."""
    try:
        with open("/proc/self/status", "r", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("VmHWM:"):
                    parts = line.split()
                    if len(parts) >= 2:
                        return int(parts[1])
    except OSError:
        pass
    return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


def _solve_f1(instance: dict[str, Any], budget_ms: int) -> dict[str, Any]:
    t0 = time.perf_counter()
    n = instance["n"]
    horizon = instance["horizon"]
    durations = instance["durations"]
    releases = instance["releases"]
    machines = instance["machines"]
    precedences = instance["precedences"]

    solver = z3.Solver()
    starts = [z3.Int(f"s_{i}") for i in range(n)]
    by_machine: dict[int, list[int]] = {}
    for i in range(n):
        solver.add(starts[i] >= releases[i])
        solver.add(starts[i] + durations[i] <= horizon)
        by_machine.setdefault(machines[i], []).append(i)

    for u, v in precedences:
        solver.add(starts[u] + durations[u] <= starts[v])

    for jobs in by_machine.values():
        m = len(jobs)
        for a in range(m):
            i = jobs[a]
            di = durations[i]
            si = starts[i]
            for b in range(a + 1, m):
                j = jobs[b]
                solver.add(z3.Or(si + di <= starts[j], starts[j] + durations[j] <= si))

    t_enc = time.perf_counter()
    solver.set("timeout", int(budget_ms))
    if "seed" in instance:
        solver.set("random_seed", int(instance["seed"]))
    res = solver.check()
    t_chk = time.perf_counter()

    witness = None
    reason = ""
    if res == z3.sat:
        model = solver.model()
        witness = {"starts": [model.eval(starts[i], model_completion=True).as_long() for i in range(n)]}
        status = "sat"
    elif res == z3.unsat:
        status = "unsat"
    else:
        status = "unknown"
        reason = str(solver.reason_unknown())
    t_end = time.perf_counter()

    return {
        "status": status,
        "witness": witness,
        "encode_ms": round((t_enc - t0) * 1000.0, 4),
        "solve_ms": round((t_chk - t_enc) * 1000.0, 4),
        "wall_ms": round((t_end - t0) * 1000.0, 4),
        "z3_reason_unknown": reason,
    }


def _solve_f2(instance: dict[str, Any], budget_ms: int) -> dict[str, Any]:
    t0 = time.perf_counter()
    n = instance["n"]
    k = instance["num_colors"]
    edges = instance["edges"]

    solver = z3.Solver()
    vars_bool = [[z3.Bool(f"x_{i}_{c}") for c in range(k)] for i in range(n)]
    for i in range(n):
        solver.add(z3.Or(vars_bool[i]))
        for c1 in range(k):
            for c2 in range(c1 + 1, k):
                solver.add(z3.Or(z3.Not(vars_bool[i][c1]), z3.Not(vars_bool[i][c2])))

    for u, v in edges:
        for c in range(k):
            solver.add(z3.Or(z3.Not(vars_bool[u][c]), z3.Not(vars_bool[v][c])))

    t_enc = time.perf_counter()
    solver.set("timeout", int(budget_ms))
    if "seed" in instance:
        solver.set("random_seed", int(instance["seed"]))
    res = solver.check()
    t_chk = time.perf_counter()

    witness = None
    reason = ""
    if res == z3.sat:
        model = solver.model()
        assigned: list[int] = []
        for i in range(n):
            chosen = -1
            for c in range(k):
                if z3.is_true(model.eval(vars_bool[i][c], model_completion=True)):
                    chosen = c
                    break
            assigned.append(chosen)
        witness = {"colors": assigned}
        status = "sat"
    elif res == z3.unsat:
        status = "unsat"
    else:
        status = "unknown"
        reason = str(solver.reason_unknown())
    t_end = time.perf_counter()

    return {
        "status": status,
        "witness": witness,
        "encode_ms": round((t_enc - t0) * 1000.0, 4),
        "solve_ms": round((t_chk - t_enc) * 1000.0, 4),
        "wall_ms": round((t_end - t0) * 1000.0, 4),
        "z3_reason_unknown": reason,
    }


def _solve_f3(instance: dict[str, Any], budget_ms: int) -> dict[str, Any]:
    t0 = time.perf_counter()
    n = instance["n"]
    num_dims = instance["num_dims"]
    weights = instance["weights"]
    values = instance["values"]
    capacities = instance["capacities"]
    target = instance["target_value"]

    solver = z3.Solver()
    xs = [z3.Bool(f"x_{i}") for i in range(n)]
    for d in range(num_dims):
        solver.add(z3.PbLe([(xs[i], weights[d][i]) for i in range(n)], capacities[d]))
    solver.add(z3.PbGe([(xs[i], values[i]) for i in range(n)], target))

    t_enc = time.perf_counter()
    solver.set("timeout", int(budget_ms))
    if "seed" in instance:
        solver.set("random_seed", int(instance["seed"]))
    res = solver.check()
    t_chk = time.perf_counter()

    witness = None
    reason = ""
    if res == z3.sat:
        model = solver.model()
        selected = [1 if z3.is_true(model.eval(xs[i], model_completion=True)) else 0 for i in range(n)]
        claimed = sum(values[i] for i in range(n) if selected[i] == 1)
        witness = {"selected": selected, "claimed_value": claimed}
        status = "sat"
    elif res == z3.unsat:
        status = "unsat"
    else:
        status = "unknown"
        reason = str(solver.reason_unknown())
    t_end = time.perf_counter()

    return {
        "status": status,
        "witness": witness,
        "encode_ms": round((t_enc - t0) * 1000.0, 4),
        "solve_ms": round((t_chk - t_enc) * 1000.0, 4),
        "wall_ms": round((t_end - t0) * 1000.0, 4),
        "z3_reason_unknown": reason,
    }


def _handle_request(req: dict[str, Any]) -> dict[str, Any]:
    op = req.get("op")
    if op == "ping":
        return {
            "ok": True,
            "pid": os.getpid(),
            "z3_version": z3.get_version_string(),
            "z3_file": z3.__file__,
            "vmhwm_kb": _read_vmhwm_kb(),
        }
    if op == "shutdown":
        return {"ok": True, "shutdown": True, "vmhwm_kb": _read_vmhwm_kb()}
    if op != "solve":
        return {"ok": False, "status": "error", "error": f"Unknown op: {op}", "vmhwm_kb": _read_vmhwm_kb()}

    instance = req.get("instance")
    budget_ms = int(req.get("budget_ms", 250))
    if not isinstance(instance, dict) or budget_ms <= 0:
        return {"ok": False, "status": "error", "error": "Invalid solve request", "vmhwm_kb": _read_vmhwm_kb()}

    family = instance.get("family")
    try:
        if family == "F1_scheduling":
            out = _solve_f1(instance, budget_ms)
        elif family == "F2_coloring":
            out = _solve_f2(instance, budget_ms)
        elif family == "F3_mkp":
            out = _solve_f3(instance, budget_ms)
        else:
            return {"ok": False, "status": "error", "error": f"Unknown family: {family}", "vmhwm_kb": _read_vmhwm_kb()}
        out["ok"] = True
        out["vmhwm_kb"] = _read_vmhwm_kb()
        out["error"] = None
        return out
    except Exception as exc:
        return {
            "ok": False,
            "status": "error",
            "witness": None,
            "encode_ms": 0.0,
            "solve_ms": 0.0,
            "wall_ms": 0.0,
            "vmhwm_kb": _read_vmhwm_kb(),
            "z3_reason_unknown": "",
            "error": f"{type(exc).__name__}: {exc}",
        }


def main() -> int:
    for line in sys.stdin:
        stripped = line.strip()
        if not stripped:
            continue
        try:
            req = json.loads(stripped)
            if not isinstance(req, dict):
                resp = {"ok": False, "status": "error", "error": "Request must be JSON object", "vmhwm_kb": _read_vmhwm_kb()}
            else:
                resp = _handle_request(req)
        except Exception as exc:
            resp = {"ok": False, "status": "error", "error": f"Bad request: {exc}", "vmhwm_kb": _read_vmhwm_kb()}

        sys.stdout.write(json.dumps(resp, ensure_ascii=False, allow_nan=False) + "\n")
        sys.stdout.flush()
        if resp.get("shutdown"):
            break
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
