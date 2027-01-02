"""Arm B: Zero-shared-code independent pure-stdlib candidate verifier.

Does NOT import generators.py, heuristics.py, or z3. Enforces strict Python
types (rejecting bool as int, float, NaN, Inf, strings, extra keys, and wrong
lengths) and includes a built-in negative-control self-check.
"""

from __future__ import annotations

import copy
import time
from typing import Any


def _is_strict_int(value: Any) -> bool:
    return type(value) is int


def _verify_f1(
    instance: dict[str, Any],
    candidate: Any,
    *,
    skip_overlap_check: bool = False,
) -> tuple[bool, str]:
    if type(candidate) is not dict:
        return False, "CANDIDATE_NOT_DICT"
    if set(candidate.keys()) != {"starts"}:
        return False, "UNEXPECTED_CANDIDATE_KEYS"
    starts = candidate["starts"]
    if type(starts) is not list:
        return False, "STARTS_NOT_LIST"

    n = instance.get("n")
    num_machines = instance.get("num_machines")
    horizon = instance.get("horizon")
    durations = instance.get("durations")
    releases = instance.get("releases")
    machines = instance.get("machines")
    precedences = instance.get("precedences")

    if not (_is_strict_int(n) and n > 0 and _is_strict_int(num_machines) and num_machines > 0 and _is_strict_int(horizon) and horizon >= 0):
        return False, "INVALID_INSTANCE_HEADER"
    if not (
        type(durations) is list
        and type(releases) is list
        and type(machines) is list
        and type(precedences) is list
        and len(durations) == n
        and len(releases) == n
        and len(machines) == n
    ):
        return False, "INVALID_INSTANCE_ARRAYS"
    if len(starts) != n:
        return False, "WRONG_STARTS_LENGTH"

    by_machine: dict[int, list[tuple[int, int, int]]] = {}
    for i in range(n):
        s = starts[i]
        d = durations[i]
        r = releases[i]
        m = machines[i]
        if not (_is_strict_int(s) and _is_strict_int(d) and _is_strict_int(r) and _is_strict_int(m)):
            return False, "NON_INT_VALUE"
        if d < 0 or r < 0 or m < 0 or m >= num_machines:
            return False, "INVALID_INSTANCE_PARAM"
        if s < 0:
            return False, "NEGATIVE_START"
        if s < r:
            return False, "BEFORE_RELEASE"
        end = s + d
        if end > horizon:
            return False, "PAST_HORIZON"
        by_machine.setdefault(m, []).append((s, end, i))

    for edge in precedences:
        if type(edge) is not list or len(edge) != 2:
            return False, "INVALID_PRECEDENCE"
        u, v = edge
        if not (_is_strict_int(u) and _is_strict_int(v)) or not (0 <= u < n and 0 <= v < n):
            return False, "INVALID_PRECEDENCE_INDEX"
        if starts[u] + durations[u] > starts[v]:
            return False, "PRECEDENCE_VIOLATION"

    if not skip_overlap_check:
        for intervals in by_machine.values():
            intervals.sort(key=lambda item: (item[0], item[1], item[2]))
            for k in range(1, len(intervals)):
                prev_end = intervals[k - 1][1]
                cur_start = intervals[k][0]
                if prev_end > cur_start:
                    return False, "MACHINE_OVERLAP"

    return True, "OK"


def _verify_f2(
    instance: dict[str, Any],
    candidate: Any,
    *,
    skip_edge_check: bool = False,
) -> tuple[bool, str]:
    if type(candidate) is not dict:
        return False, "CANDIDATE_NOT_DICT"
    if set(candidate.keys()) != {"colors"}:
        return False, "UNEXPECTED_CANDIDATE_KEYS"
    colors = candidate["colors"]
    if type(colors) is not list:
        return False, "COLORS_NOT_LIST"

    n = instance.get("n")
    num_colors = instance.get("num_colors")
    edges = instance.get("edges")
    if not (_is_strict_int(n) and n > 0 and _is_strict_int(num_colors) and num_colors > 0 and type(edges) is list):
        return False, "INVALID_INSTANCE_HEADER"
    if len(colors) != n:
        return False, "WRONG_COLORS_LENGTH"

    for c in colors:
        if not _is_strict_int(c):
            return False, "NON_INT_COLOR"
        if c < 0 or c >= num_colors:
            return False, "COLOR_OUT_OF_RANGE"

    if not skip_edge_check:
        for edge in edges:
            if type(edge) is not list or len(edge) != 2:
                return False, "INVALID_EDGE"
            u, v = edge
            if not (_is_strict_int(u) and _is_strict_int(v)) or not (0 <= u < n and 0 <= v < n) or u == v:
                return False, "INVALID_EDGE_INDEX"
            if colors[u] == colors[v]:
                return False, "MONOCHROMATIC_EDGE"

    return True, "OK"


def _verify_f3(
    instance: dict[str, Any],
    candidate: Any,
    *,
    skip_last_dim_check: bool = False,
) -> tuple[bool, str]:
    if type(candidate) is not dict:
        return False, "CANDIDATE_NOT_DICT"
    if set(candidate.keys()) != {"selected", "claimed_value"}:
        return False, "UNEXPECTED_CANDIDATE_KEYS"
    selected = candidate["selected"]
    claimed_value = candidate["claimed_value"]
    if type(selected) is not list:
        return False, "SELECTED_NOT_LIST"
    if not _is_strict_int(claimed_value):
        return False, "CLAIMED_VALUE_NOT_INT"

    n = instance.get("n")
    num_dims = instance.get("num_dims")
    weights = instance.get("weights")
    values = instance.get("values")
    capacities = instance.get("capacities")
    target_value = instance.get("target_value")

    if not (
        _is_strict_int(n)
        and n > 0
        and _is_strict_int(num_dims)
        and num_dims > 0
        and _is_strict_int(target_value)
        and type(weights) is list
        and type(values) is list
        and type(capacities) is list
        and len(weights) == num_dims
        and len(values) == n
        and len(capacities) == num_dims
    ):
        return False, "INVALID_INSTANCE_HEADER"
    if len(selected) != n:
        return False, "WRONG_SELECTED_LENGTH"

    actual_value = 0
    for i in range(n):
        xi = selected[i]
        vi = values[i]
        if not (_is_strict_int(xi) and _is_strict_int(vi)):
            return False, "NON_INT_VALUE"
        if xi not in (0, 1):
            return False, "NON_BINARY_ITEM"
        if xi == 1:
            actual_value += vi

    if claimed_value != actual_value:
        return False, "CLAIMED_VALUE_MISMATCH"
    if actual_value < target_value:
        return False, "BELOW_TARGET_VALUE"

    dims_to_check = num_dims - 1 if (skip_last_dim_check and num_dims >= 1) else num_dims
    for d in range(num_dims):
        row = weights[d]
        cap = capacities[d]
        if type(row) is not list or len(row) != n or not _is_strict_int(cap) or cap < 0:
            return False, "INVALID_WEIGHT_ROW"
        used = 0
        for i in range(n):
            w = row[i]
            if not _is_strict_int(w) or w < 0:
                return False, "INVALID_WEIGHT_VALUE"
            if selected[i] == 1:
                used += w
        if d < dims_to_check and used > cap:
            return False, f"CAPACITY_EXCEEDED_D{d}"

    return True, "OK"


def verify_candidate(instance: dict[str, Any], candidate: Any) -> tuple[bool, str]:
    """Verify a candidate witness independently with strict type checks."""
    if type(instance) is not dict:
        return False, "INSTANCE_NOT_DICT"
    family = instance.get("family")
    if family == "F1_scheduling":
        return _verify_f1(instance, candidate)
    if family == "F2_coloring":
        return _verify_f2(instance, candidate)
    if family == "F3_mkp":
        return _verify_f3(instance, candidate)
    return False, "UNKNOWN_FAMILY"


def verify_timed(instance: dict[str, Any], candidate: Any) -> dict[str, Any]:
    """Run verify_candidate and measure elapsed wall milliseconds."""
    t0 = time.perf_counter()
    ok, reason = verify_candidate(instance, candidate)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return {"ok": ok, "reason": reason, "verify_ms": round(elapsed_ms, 4)}


def run_negative_control_self_check(valid_bases: list[dict[str, Any]]) -> dict[str, Any]:
    """Prove the verifier is non-vacuous by dropping 1 constraint per family.

    For each family, constructs a single-fault candidate from a valid base,
    asserts the real verifier rejects it, and asserts a weakened verifier
    (missing that single constraint) falsely accepts it.
    """
    checks: dict[str, dict[str, Any]] = {}

    f1_base = next((b for b in valid_bases if b["family"] == "F1_scheduling"), None)
    if f1_base is not None:
        inst = copy.deepcopy(f1_base["instance"])
        starts = list(f1_base["candidate"]["starts"])
        by_m: dict[int, list[int]] = {}
        for i, m in enumerate(inst["machines"]):
            by_m.setdefault(m, []).append(i)
        u, v = next(sorted(js, key=lambda j: starts[j])[:2] for js in by_m.values() if len(js) >= 2)
        inst["precedences"] = [e for e in inst["precedences"] if e != [u, v]]
        overlap_start = max(0, starts[u] + inst["durations"][u] - 1)
        inst["releases"][v] = min(inst["releases"][v], overlap_start)
        starts[v] = overlap_start
        inst["horizon"] = max(inst["horizon"], starts[v] + inst["durations"][v] + 2)
        bad = {"starts": starts}
        strict_ok, strict_reason = _verify_f1(inst, bad, skip_overlap_check=False)
        weak_ok, _ = _verify_f1(inst, bad, skip_overlap_check=True)
        checks["F1_drop_overlap"] = {
            "strict_rejected": (not strict_ok),
            "strict_reason": strict_reason,
            "weak_falsely_accepted": weak_ok,
            "passed": (not strict_ok) and weak_ok,
        }

    f2_base = next((b for b in valid_bases if b["family"] == "F2_coloring"), None)
    if f2_base is not None:
        inst = copy.deepcopy(f2_base["instance"])
        colors = list(f2_base["candidate"]["colors"])
        u, v = inst["edges"][0]
        colors[v] = colors[u]
        bad = {"colors": colors}
        strict_ok, strict_reason = _verify_f2(inst, bad, skip_edge_check=False)
        weak_ok, _ = _verify_f2(inst, bad, skip_edge_check=True)
        checks["F2_drop_edge"] = {
            "strict_rejected": (not strict_ok),
            "strict_reason": strict_reason,
            "weak_falsely_accepted": weak_ok,
            "passed": (not strict_ok) and weak_ok,
        }

    f3_base = next((b for b in valid_bases if b["family"] == "F3_mkp"), None)
    if f3_base is not None:
        inst = copy.deepcopy(f3_base["instance"])
        selected = list(f3_base["candidate"]["selected"])
        used_d2 = sum(inst["weights"][2][i] for i in range(inst["n"]) if selected[i] == 1)
        inst["capacities"][2] = used_d2 - 1
        bad = {"selected": selected, "claimed_value": f3_base["candidate"]["claimed_value"]}
        strict_ok, strict_reason = _verify_f3(inst, bad, skip_last_dim_check=False)
        weak_ok, _ = _verify_f3(inst, bad, skip_last_dim_check=True)
        checks["F3_drop_dim2_capacity"] = {
            "strict_rejected": (not strict_ok),
            "strict_reason": strict_reason,
            "weak_falsely_accepted": weak_ok,
            "passed": (not strict_ok) and weak_ok,
        }

    all_passed = len(checks) == 3 and all(item["passed"] for item in checks.values())
    return {"passed": all_passed, "checks": checks}
