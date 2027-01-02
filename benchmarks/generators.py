"""Deterministic pure-stdlib benchmark instance and adversarial corpus generators.

Families (x N in {10, 25, 50, 100, 200} = 15 cells):
- F1_scheduling: disjunctive interval scheduling with precedences and release times.
- F2_coloring: graph 3-coloring near phase transition (50% planted-SAT, 50% random G(n,p)).
- F3_mkp: correlated 3D 0-1 multi-dimensional knapsack with greedy+2% decision target.

Splits are disjoint by seed, instance_id, and problem-payload SHA-256:
- dev: 30 instances (2 per cell), seeds 10_000 + fam*1000 + size_idx*100 + idx
- test: 120 instances (8 per cell, 40 per family), seeds 90_000 + fam*1000 + size_idx*100 + idx
- adversarial: 150 mutated near-feasible candidates (50 per family) with valid base witnesses.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import random
from typing import Any

SIZES: tuple[int, ...] = (10, 25, 50, 100, 200)
FAMILIES: tuple[str, ...] = ("F1_scheduling", "F2_coloring", "F3_mkp")
FAMILY_CODES: dict[str, str] = {
    "F1_scheduling": "F1",
    "F2_coloring": "F2",
    "F3_mkp": "F3",
}
SPLIT_BASE_SEEDS: dict[str, int] = {
    "dev": 10_000,
    "test": 90_000,
}
SPLIT_PER_CELL: dict[str, int] = {
    "dev": 2,
    "test": 8,
}
ADV_BASE_SEED = 50_000
ADV_PER_FAMILY = 50

_SPECIAL_FLOAT_KEY = "__special_float__"


def canonical_json_bytes(obj: Any) -> bytes:
    """Serialize strict JSON deterministically (sorted keys, no NaN/Inf)."""
    return json.dumps(
        obj,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def sha256_obj(obj: Any) -> str:
    """Return hex SHA-256 digest of canonical strict JSON encoding."""
    return hashlib.sha256(canonical_json_bytes(obj)).hexdigest()


def instance_payload_sha256(instance: dict[str, Any]) -> str:
    """Hash only the problem definition, excluding split/id/seed metadata."""
    payload = {k: v for k, v in instance.items() if k not in ("instance_id", "seed", "split")}
    return sha256_obj(payload)


def materialize_candidate(spec: Any) -> Any:
    """Decode special-float sentinels into real Python float('nan')/inf values."""
    if isinstance(spec, dict):
        if list(spec.keys()) == [_SPECIAL_FLOAT_KEY]:
            token = spec[_SPECIAL_FLOAT_KEY]
            if token == "nan":
                return float("nan")
            if token == "inf":
                return float("inf")
            if token == "-inf":
                return float("-inf")
            raise ValueError(f"Unknown special float token: {token}")
        return {k: materialize_candidate(v) for k, v in spec.items()}
    if isinstance(spec, list):
        return [materialize_candidate(item) for item in spec]
    return spec


def _make_f1_instance(n: int, seed: int, split: str, idx: int) -> dict[str, Any]:
    rng = random.Random(seed)
    num_machines = max(3, n // 8)
    durations = [rng.randint(2, 10) for _ in range(n)]
    sum_d = sum(durations)
    is_feasible_biased = (idx % 2 == 0)
    factor = 1.45 if is_feasible_biased else 1.15
    horizon = max(max(durations), math.ceil(factor * sum_d / num_machines))
    releases = [rng.randint(0, max(0, horizon // 4)) for _ in range(n)]

    machines = [i % num_machines for i in range(n)]
    rng.shuffle(machines)

    edge_prob = min(0.95, 1.5 / n)
    precedences: list[list[int]] = []
    for i in range(n):
        for j in range(i + 1, n):
            if rng.random() < edge_prob:
                precedences.append([i, j])

    return {
        "instance_id": f"{split}_F1_n{n}_i{idx}_s{seed}",
        "family": "F1_scheduling",
        "family_code": "F1",
        "n": n,
        "seed": seed,
        "split": split,
        "regime": "feasible_biased" if is_feasible_biased else "tight",
        "num_machines": num_machines,
        "horizon": horizon,
        "durations": durations,
        "releases": releases,
        "machines": machines,
        "precedences": precedences,
    }


def _make_f2_instance(n: int, seed: int, split: str, idx: int) -> tuple[dict[str, Any], dict[str, Any] | None]:
    rng = random.Random(seed)
    is_planted = (idx % 2 == 0)
    edges: list[list[int]] = []
    planted_witness: dict[str, Any] | None = None

    if is_planted:
        colors = [i % 3 for i in range(n)]
        rng.shuffle(colors)
        p_cross = min(0.95, (4.3 / (n - 1)) * 1.5)
        for u in range(n):
            for v in range(u + 1, n):
                if colors[u] != colors[v] and rng.random() < p_cross:
                    edges.append([u, v])
        planted_witness = {"colors": colors}
        regime = "planted_sat"
    else:
        p = min(0.95, 4.3 / (n - 1))
        for u in range(n):
            for v in range(u + 1, n):
                if rng.random() < p:
                    edges.append([u, v])
        regime = "random_gnp"

    inst = {
        "instance_id": f"{split}_F2_n{n}_i{idx}_s{seed}",
        "family": "F2_coloring",
        "family_code": "F2",
        "n": n,
        "seed": seed,
        "split": split,
        "regime": regime,
        "num_colors": 3,
        "edges": edges,
    }
    return inst, planted_witness


def _greedy_mkp_value(weights: list[list[int]], values: list[int], capacities: list[int]) -> tuple[int, list[int]]:
    n = len(values)
    num_dims = len(weights)
    order = sorted(
        range(n),
        key=lambda i: (
            -(values[i] / max(1e-9, sum(weights[d][i] / max(1, capacities[d]) for d in range(num_dims)))),
            -values[i],
            i,
        ),
    )
    used = [0] * num_dims
    selected = [0] * n
    total = 0
    for i in order:
        if all(used[d] + weights[d][i] <= capacities[d] for d in range(num_dims)):
            for d in range(num_dims):
                used[d] += weights[d][i]
            selected[i] = 1
            total += values[i]
    return total, selected


def _make_f3_instance(n: int, seed: int, split: str, idx: int) -> dict[str, Any]:
    rng = random.Random(seed)
    num_dims = 3
    weights = [[rng.randint(1, 50) for _ in range(n)] for _ in range(num_dims)]
    values = [int(sum(weights[d][i] for d in range(num_dims)) // num_dims) + rng.randint(5, 25) for i in range(n)]
    capacities = [sum(weights[d]) // 2 for d in range(num_dims)]
    greedy_value, _ = _greedy_mkp_value(weights, values, capacities)
    target_value = greedy_value + max(1, greedy_value // 50)
    return {
        "instance_id": f"{split}_F3_n{n}_i{idx}_s{seed}",
        "family": "F3_mkp",
        "family_code": "F3",
        "n": n,
        "seed": seed,
        "split": split,
        "regime": "greedy_plus_2pct",
        "num_dims": num_dims,
        "weights": weights,
        "values": values,
        "capacities": capacities,
        "greedy_value": greedy_value,
        "target_value": target_value,
    }


def generate_split(split: str) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    """Generate deterministic dev or test benchmark instances.

    Planted witnesses for F2 planted_sat instances are returned separately and
    must NEVER be passed to solver arms.
    """
    if split not in SPLIT_BASE_SEEDS:
        raise ValueError(f"Unsupported split: {split}")
    base = SPLIT_BASE_SEEDS[split]
    per_cell = SPLIT_PER_CELL[split]

    instances: list[dict[str, Any]] = []
    planted_witnesses: dict[str, dict[str, Any]] = {}

    for fam_idx, family in enumerate(FAMILIES, start=1):
        for size_idx, n in enumerate(SIZES):
            for idx in range(per_cell):
                seed = base + fam_idx * 1000 + size_idx * 100 + idx
                if family == "F1_scheduling":
                    instances.append(_make_f1_instance(n, seed, split, idx))
                elif family == "F2_coloring":
                    inst, witness = _make_f2_instance(n, seed, split, idx)
                    instances.append(inst)
                    if witness is not None:
                        planted_witnesses[inst["instance_id"]] = witness
                else:
                    instances.append(_make_f3_instance(n, seed, split, idx))
    return instances, planted_witnesses


def verify_disjoint(dev_instances: list[dict[str, Any]], test_instances: list[dict[str, Any]]) -> None:
    """Assert strict dev/test disjointness across seeds, IDs, and problem payloads."""
    dev_seeds = {inst["seed"] for inst in dev_instances}
    test_seeds = {inst["seed"] for inst in test_instances}
    if dev_seeds & test_seeds:
        raise AssertionError(f"Overlapping dev/test seeds: {sorted(dev_seeds & test_seeds)[:5]}")

    dev_ids = {inst["instance_id"] for inst in dev_instances}
    test_ids = {inst["instance_id"] for inst in test_instances}
    if dev_ids & test_ids:
        raise AssertionError("Overlapping dev/test instance IDs")

    dev_hashes = {instance_payload_sha256(inst) for inst in dev_instances}
    test_hashes = {instance_payload_sha256(inst) for inst in test_instances}
    if dev_hashes & test_hashes:
        raise AssertionError("Overlapping dev/test problem payload SHA-256 digests")


def _build_f1_valid_base(seed: int, idx: int) -> tuple[dict[str, Any], dict[str, Any]]:
    rng = random.Random(seed)
    n = 12 + (idx % 5) * 4
    num_machines = max(3, n // 4)
    durations = [rng.randint(2, 8) for _ in range(n)]
    releases = [rng.randint(0, 6) for _ in range(n)]
    machines = [i % num_machines for i in range(n)]
    rng.shuffle(machines)

    # Construct an explicit valid schedule first so every base pair is guaranteed SAT.
    machine_end = [0] * num_machines
    starts = [0] * n
    precedences: list[list[int]] = []
    for i in range(n):
        preds = [p for p in range(i) if rng.random() < 0.15]
        for p in preds:
            precedences.append([p, i])
        pred_ready = max((starts[p] + durations[p] for p in preds), default=0)
        s = max(releases[i], machine_end[machines[i]], pred_ready)
        starts[i] = s
        machine_end[machines[i]] = s + durations[i]

    # Ensure at least one machine has >=2 jobs and >=1 precedence edge exists.
    if not precedences:
        precedences.append([0, 1])
        if starts[1] < starts[0] + durations[0]:
            shift = starts[0] + durations[0] - starts[1]
            # Re-pack cleanly after adding [0, 1].
            machine_end = [0] * num_machines
            for i in range(n):
                pred_ready = starts[0] + durations[0] if i == 1 else 0
                s = max(releases[i], machine_end[machines[i]], pred_ready)
                starts[i] = s
                machine_end[machines[i]] = s + durations[i]
            _ = shift

    horizon = max(starts[i] + durations[i] for i in range(n)) + 2
    inst = {
        "instance_id": f"adv_F1_i{idx}_s{seed}",
        "family": "F1_scheduling",
        "family_code": "F1",
        "n": n,
        "seed": seed,
        "split": "adversarial",
        "regime": "planted_sat_base",
        "num_machines": num_machines,
        "horizon": horizon,
        "durations": durations,
        "releases": releases,
        "machines": machines,
        "precedences": precedences,
    }
    return inst, {"starts": starts}


def _mutate_f1(inst: dict[str, Any], valid: dict[str, Any], idx: int) -> tuple[str, dict[str, Any], Any]:
    inst = copy.deepcopy(inst)
    starts = list(valid["starts"])
    n = inst["n"]
    kind = idx % 12

    if kind == 0:
        # 1-unit overlap on a shared machine (adjust horizon/release so overlap is the fault).
        by_machine: dict[int, list[int]] = {}
        for i, m in enumerate(inst["machines"]):
            by_machine.setdefault(m, []).append(i)
        pair = next(sorted(js, key=lambda j: starts[j])[:2] for js in by_machine.values() if len(js) >= 2)
        u, v = pair[0], pair[1]
        # Force u to end right after v starts so they overlap by 1 unit.
        inst["precedences"] = [e for e in inst["precedences"] if e != [u, v]]
        overlap_start = max(0, starts[u] + inst["durations"][u] - 1)
        inst["releases"][v] = min(inst["releases"][v], overlap_start)
        starts[v] = overlap_start
        inst["horizon"] = max(inst["horizon"], starts[v] + inst["durations"][v] + 2)
        return "overlap_1_unit", inst, {"starts": starts}
    if kind == 1:
        # start < release by 1
        target = next((i for i in range(n) if inst["releases"][i] > 0), 0)
        if inst["releases"][target] == 0:
            inst["releases"][target] = 1
        starts[target] = inst["releases"][target] - 1
        return "start_before_release", inst, {"starts": starts}
    if kind == 2:
        # end > horizon by 1
        last = max(range(n), key=lambda i: starts[i] + inst["durations"][i])
        inst["horizon"] = starts[last] + inst["durations"][last] - 1
        return "end_past_horizon", inst, {"starts": starts}
    if kind == 3:
        # Reversed precedence (start_u + d_u > start_v)
        u, v = inst["precedences"][0]
        starts[u], starts[v] = starts[v], max(0, starts[v] - 1)
        if starts[u] + inst["durations"][u] <= starts[v]:
            starts[v] = 0
            starts[u] = max(1, inst["durations"][u])
        return "reversed_precedence", inst, {"starts": starts}
    if kind == 4:
        return "missing_job", inst, {"starts": starts[:-1]}
    if kind == 5:
        return "duplicate_extra_job", inst, {"starts": starts + [starts[-1]]}
    if kind == 6:
        bad = list(starts)
        bad[0] = True
        return "bool_true_start", inst, {"starts": bad}
    if kind == 7:
        bad = list(starts)
        bad[0] = -1
        return "negative_start", inst, {"starts": bad}
    if kind == 8:
        bad = list(starts)
        bad[0] = float(starts[0])
        return "float_start", inst, {"starts": bad}
    if kind == 9:
        bad: list[Any] = list(starts)
        bad[0] = {_SPECIAL_FLOAT_KEY: "nan"}
        return "nan_start", inst, {"starts": bad}
    if kind == 10:
        bad = list(starts)
        bad[0] = str(starts[0])
        return "string_start", inst, {"starts": bad}
    return "extra_unexpected_key", inst, {"starts": starts, "extra": 0}


def _build_f2_valid_base(seed: int, idx: int) -> tuple[dict[str, Any], dict[str, Any]]:
    rng = random.Random(seed)
    n = 15 + (idx % 5) * 6
    colors = [i % 3 for i in range(n)]
    rng.shuffle(colors)
    edges: list[list[int]] = []
    for u in range(n):
        for v in range(u + 1, n):
            if colors[u] != colors[v] and rng.random() < 0.35:
                edges.append([u, v])
    if not edges:
        v = next(i for i in range(1, n) if colors[i] != colors[0])
        edges.append([0, v])
    inst = {
        "instance_id": f"adv_F2_i{idx}_s{seed}",
        "family": "F2_coloring",
        "family_code": "F2",
        "n": n,
        "seed": seed,
        "split": "adversarial",
        "regime": "planted_sat_base",
        "num_colors": 3,
        "edges": edges,
    }
    return inst, {"colors": colors}


def _mutate_f2(inst: dict[str, Any], valid: dict[str, Any], idx: int) -> tuple[str, dict[str, Any], Any]:
    inst = copy.deepcopy(inst)
    colors = list(valid["colors"])
    kind = idx % 10

    if kind == 0:
        # Single monochromatic edge in an otherwise valid coloring
        u, v = inst["edges"][0]
        colors[v] = colors[u]
        return "monochromatic_edge", inst, {"colors": colors}
    if kind == 1:
        colors[0] = 3
        return "color_out_of_range_high", inst, {"colors": colors}
    if kind == 2:
        colors[0] = -1
        return "color_negative", inst, {"colors": colors}
    if kind == 3:
        return "missing_node", inst, {"colors": colors[:-1]}
    if kind == 4:
        return "extra_node", inst, {"colors": colors + [0]}
    if kind == 5:
        pos = next((i for i, c in enumerate(colors) if c == 1), 0)
        bad: list[Any] = list(colors)
        bad[pos] = True
        return "bool_true_trap", inst, {"colors": bad}
    if kind == 6:
        pos = next((i for i, c in enumerate(colors) if c == 0), 0)
        bad = list(colors)
        bad[pos] = False
        return "bool_false_trap", inst, {"colors": bad}
    if kind == 7:
        bad = list(colors)
        bad[0] = float(colors[0])
        return "float_color", inst, {"colors": bad}
    if kind == 8:
        bad = list(colors)
        bad[0] = {_SPECIAL_FLOAT_KEY: "nan"}
        return "nan_color", inst, {"colors": bad}
    return "non_dict_wrapper", inst, colors


def _build_f3_valid_base(seed: int, idx: int) -> tuple[dict[str, Any], dict[str, Any]]:
    rng = random.Random(seed)
    n = 14 + (idx % 5) * 4
    num_dims = 3
    weights = [[rng.randint(2, 30) for _ in range(n)] for _ in range(num_dims)]
    values = [int(sum(weights[d][i] for d in range(num_dims)) // num_dims) + rng.randint(5, 20) for i in range(n)]
    capacities = [sum(weights[d]) // 2 for d in range(num_dims)]
    greedy_val, selected = _greedy_mkp_value(weights, values, capacities)
    # Guarantee strict slack on d=0,1 and room to force a clean +1 overrun on d=2.
    used = [sum(weights[d][i] for i in range(n) if selected[i] == 1) for d in range(num_dims)]
    capacities = [used[0] + 2, used[1] + 2, used[2] + 1]
    inst = {
        "instance_id": f"adv_F3_i{idx}_s{seed}",
        "family": "F3_mkp",
        "family_code": "F3",
        "n": n,
        "seed": seed,
        "split": "adversarial",
        "regime": "planted_sat_base",
        "num_dims": num_dims,
        "weights": weights,
        "values": values,
        "capacities": capacities,
        "greedy_value": greedy_val,
        "target_value": greedy_val,
    }
    return inst, {"selected": selected, "claimed_value": greedy_val}


def _mutate_f3(inst: dict[str, Any], valid: dict[str, Any], idx: int) -> tuple[str, dict[str, Any], Any]:
    inst = copy.deepcopy(inst)
    selected = list(valid["selected"])
    claimed = int(valid["claimed_value"])
    n = inst["n"]
    kind = idx % 10

    if kind == 0:
        # +1 capacity overrun on hidden dim d=2 ONLY while d=0 and d=1 stay strictly feasible.
        used_d2 = sum(inst["weights"][2][i] for i in range(n) if selected[i] == 1)
        inst["capacities"][2] = used_d2 - 1
        return "hidden_dim2_overrun_1", inst, {"selected": selected, "claimed_value": claimed}
    if kind == 1:
        return "claimed_value_inflated", inst, {"selected": selected, "claimed_value": claimed + 1}
    if kind == 2:
        inst["target_value"] = claimed + 1
        return "target_shortfall_1", inst, {"selected": selected, "claimed_value": claimed}
    if kind == 3:
        return "extra_item_length", inst, {"selected": selected + [0], "claimed_value": claimed}
    if kind == 4:
        pos = next((i for i, x in enumerate(selected) if x == 1), 0)
        bad: list[Any] = list(selected)
        bad[pos] = 2
        return "binary_value_2", inst, {"selected": bad, "claimed_value": claimed}
    if kind == 5:
        bad = list(selected)
        bad[0] = -1
        return "binary_value_neg1", inst, {"selected": bad, "claimed_value": claimed}
    if kind == 6:
        pos = next((i for i, x in enumerate(selected) if x == 1), 0)
        bad = list(selected)
        bad[pos] = True
        return "bool_true_item", inst, {"selected": bad, "claimed_value": claimed}
    if kind == 7:
        bad = list(selected)
        bad[0] = float(selected[0])
        return "float_item", inst, {"selected": bad, "claimed_value": claimed}
    if kind == 8:
        return "nan_claimed_value", inst, {"selected": selected, "claimed_value": {_SPECIAL_FLOAT_KEY: "nan"}}
    return "bool_claimed_value", inst, {"selected": selected, "claimed_value": True if claimed == 1 else False}


def generate_adversarial_corpus() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Generate 150 mutated adversarial candidates (50/family) and 150 valid base pairs."""
    adversarial: list[dict[str, Any]] = []
    valid_bases: list[dict[str, Any]] = []

    for idx in range(ADV_PER_FAMILY):
        base_inst, valid_cand = _build_f1_valid_base(ADV_BASE_SEED + 1000 + idx, idx)
        valid_bases.append({"family": "F1_scheduling", "instance": base_inst, "candidate": valid_cand})
        mtype, m_inst, m_cand = _mutate_f1(base_inst, valid_cand, idx)
        adversarial.append({
            "mutation_id": f"adv_F1_{idx:02d}_{mtype}",
            "family": "F1_scheduling",
            "mutation_type": mtype,
            "instance": m_inst,
            "candidate_spec": m_cand,
        })

    for idx in range(ADV_PER_FAMILY):
        base_inst, valid_cand = _build_f2_valid_base(ADV_BASE_SEED + 2000 + idx, idx)
        valid_bases.append({"family": "F2_coloring", "instance": base_inst, "candidate": valid_cand})
        mtype, m_inst, m_cand = _mutate_f2(base_inst, valid_cand, idx)
        adversarial.append({
            "mutation_id": f"adv_F2_{idx:02d}_{mtype}",
            "family": "F2_coloring",
            "mutation_type": mtype,
            "instance": m_inst,
            "candidate_spec": m_cand,
        })

    for idx in range(ADV_PER_FAMILY):
        base_inst, valid_cand = _build_f3_valid_base(ADV_BASE_SEED + 3000 + idx, idx)
        valid_bases.append({"family": "F3_mkp", "instance": base_inst, "candidate": valid_cand})
        mtype, m_inst, m_cand = _mutate_f3(base_inst, valid_cand, idx)
        adversarial.append({
            "mutation_id": f"adv_F3_{idx:02d}_{mtype}",
            "family": "F3_mkp",
            "mutation_type": mtype,
            "instance": m_inst,
            "candidate_spec": m_cand,
        })

    return adversarial, valid_bases


def compute_dataset_digests(
    dev_instances: list[dict[str, Any]],
    test_instances: list[dict[str, Any]],
    adversarial: list[dict[str, Any]],
    valid_bases: list[dict[str, Any]],
) -> dict[str, str]:
    """Return canonical SHA-256 digests for all frozen benchmark splits."""
    return {
        "dev_sha256": sha256_obj(dev_instances),
        "test_sha256": sha256_obj(test_instances),
        "adversarial_sha256": sha256_obj(adversarial),
        "valid_bases_sha256": sha256_obj(valid_bases),
    }
