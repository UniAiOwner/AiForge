"""Arm A: Pure-stdlib constructive + bounded randomized local-search heuristics.

Zero Z3 imports and zero shared code with benchmarks/verifier.py.
Default per-instance wall budget is 25 ms.
"""

from __future__ import annotations

from collections import deque
import heapq
import random
import time
from typing import Any


def _solve_f1(instance: dict[str, Any], rng: random.Random, deadline: float) -> dict[str, Any]:
    n = instance["n"]
    num_machines = instance["num_machines"]
    horizon = instance["horizon"]
    durations = instance["durations"]
    releases = instance["releases"]
    machines = instance["machines"]
    precedences = instance["precedences"]

    adj: list[list[int]] = [[] for _ in range(n)]
    indeg0 = [0] * n
    preds: list[list[int]] = [[] for _ in range(n)]
    for u, v in precedences:
        adj[u].append(v)
        preds[v].append(u)
        indeg0[v] += 1

    # Compute critical-path tail length in reverse topological order.
    indeg_tmp = list(indeg0)
    q = deque(i for i in range(n) if indeg_tmp[i] == 0)
    topo: list[int] = []
    while q:
        u = q.popleft()
        topo.append(u)
        for v in adj[u]:
            indeg_tmp[v] -= 1
            if indeg_tmp[v] == 0:
                q.append(v)
    tail = list(durations)
    for u in reversed(topo):
        if adj[u]:
            tail[u] = durations[u] + max(tail[v] for v in adj[u])

    def decode(noise: list[float] | None, use_slack: bool) -> tuple[list[int], int]:
        indeg = list(indeg0)
        heap: list[tuple[float, int]] = []
        for i in range(n):
            if indeg[i] == 0:
                base = (releases[i] - tail[i]) if use_slack else (releases[i] - 0.5 * durations[i])
                key = base + (noise[i] if noise is not None else 0.0)
                heapq.heappush(heap, (key, i))
        machine_ready = [0] * num_machines
        starts = [0] * n
        makespan = 0
        while heap:
            _, u = heapq.heappop(heap)
            p_ready = 0
            for p in preds[u]:
                end_p = starts[p] + durations[p]
                if end_p > p_ready:
                    p_ready = end_p
            m = machines[u]
            s = max(releases[u], machine_ready[m], p_ready)
            e = s + durations[u]
            starts[u] = s
            machine_ready[m] = e
            if e > makespan:
                makespan = e
            for v in adj[u]:
                indeg[v] -= 1
                if indeg[v] == 0:
                    base = (releases[v] - tail[v]) if use_slack else (releases[v] - 0.5 * durations[v])
                    key = base + (noise[v] if noise is not None else 0.0)
                    heapq.heappush(heap, (key, v))
        return starts, makespan

    best_starts, best_makespan = decode(None, True)
    iterations = 1
    if best_makespan > horizon:
        cand_starts, cand_ms = decode(None, False)
        iterations += 1
        if cand_ms < best_makespan:
            best_starts, best_makespan = cand_starts, cand_ms

    # Local search via perturbed priority list scheduling within budget.
    scale = max(1.0, float(horizon) * 0.25)
    while best_makespan > horizon and time.perf_counter() < deadline:
        noise = [rng.uniform(-scale, scale) for _ in range(n)]
        cand_starts, cand_ms = decode(noise, (iterations % 2 == 0))
        iterations += 1
        if cand_ms < best_makespan:
            best_starts, best_makespan = cand_starts, cand_ms

    gap = max(0.0, (best_makespan - horizon) / max(1, horizon))
    if best_makespan <= horizon:
        return {
            "status": "sat",
            "witness": {"starts": best_starts},
            "iterations": iterations,
            "best_objective": best_makespan,
            "gap": 0.0,
        }
    return {
        "status": "unknown",
        "witness": None,
        "iterations": iterations,
        "best_objective": best_makespan,
        "gap": round(gap, 6),
    }


def _solve_f2(instance: dict[str, Any], rng: random.Random, deadline: float) -> dict[str, Any]:
    n = instance["n"]
    num_colors = instance["num_colors"]
    edges = instance["edges"]

    adj: list[list[int]] = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    degrees = [len(adj[i]) for i in range(n)]

    def dsatur_init(jitter: bool) -> list[int]:
        colors = [-1] * n
        sat_sets = [set() for _ in range(n)]
        for _ in range(n):
            best_u = -1
            best_key = (-1, -1, -1.0)
            for u in range(n):
                if colors[u] != -1:
                    continue
                key = (len(sat_sets[u]), degrees[u], rng.random() if jitter else float(-u))
                if key > best_key:
                    best_key = key
                    best_u = u
            counts = [0] * num_colors
            for nb in adj[best_u]:
                c = colors[nb]
                if c != -1:
                    counts[c] += 1
            min_c = min(counts)
            choices = [c for c in range(num_colors) if counts[c] == min_c]
            chosen = rng.choice(choices) if jitter else choices[0]
            colors[best_u] = chosen
            for nb in adj[best_u]:
                if colors[nb] == -1:
                    sat_sets[nb].add(chosen)
        return colors

    def build_conflict_table(colors: list[int]) -> tuple[list[list[int]], int]:
        table = [[0] * num_colors for _ in range(n)]
        total_twice = 0
        for u, v in edges:
            table[u][colors[v]] += 1
            table[v][colors[u]] += 1
            if colors[u] == colors[v]:
                total_twice += 2
        return table, total_twice // 2

    colors = dsatur_init(False)
    table, conflicts = build_conflict_table(colors)
    best_conflicts = conflicts
    best_colors = list(colors)
    iterations = 1

    # TabuCol local search with restarts within budget.
    step = 0
    restart_at = max(150, n * 6)
    tabu: list[list[int]] = [[0] * num_colors for _ in range(n)]
    while best_conflicts > 0 and time.perf_counter() < deadline:
        if step >= restart_at:
            colors = dsatur_init(True)
            table, conflicts = build_conflict_table(colors)
            tabu = [[0] * num_colors for _ in range(n)]
            step = 0
            if conflicts < best_conflicts:
                best_conflicts = conflicts
                best_colors = list(colors)
            iterations += 1
            continue

        conf_nodes = [u for u in range(n) if table[u][colors[u]] > 0]
        if not conf_nodes:
            best_conflicts = 0
            best_colors = list(colors)
            break

        # Sample a small candidate subset for speed at N=200.
        if len(conf_nodes) > 16:
            sample_nodes = rng.sample(conf_nodes, 16)
        else:
            sample_nodes = conf_nodes

        best_move = None
        best_delta = 10**9
        for u in sample_nodes:
            cur_c = colors[u]
            cur_hit = table[u][cur_c]
            for new_c in range(num_colors):
                if new_c == cur_c:
                    continue
                delta = table[u][new_c] - cur_hit
                is_tabu = tabu[u][new_c] > step
                if is_tabu and conflicts + delta >= best_conflicts:
                    continue
                if delta < best_delta or (delta == best_delta and rng.random() < 0.25):
                    best_delta = delta
                    best_move = (u, cur_c, new_c)

        if best_move is None:
            u = rng.choice(conf_nodes)
            cur_c = colors[u]
            new_c = rng.choice([c for c in range(num_colors) if c != cur_c])
            best_delta = table[u][new_c] - table[u][cur_c]
            best_move = (u, cur_c, new_c)

        u, old_c, new_c = best_move
        colors[u] = new_c
        conflicts += best_delta
        for nb in adj[u]:
            table[nb][old_c] -= 1
            table[nb][new_c] += 1
        tabu[u][old_c] = step + 7 + rng.randrange(max(1, min(10, len(conf_nodes))))
        step += 1
        iterations += 1
        if conflicts < best_conflicts:
            best_conflicts = conflicts
            best_colors = list(colors)

    if best_conflicts == 0:
        return {
            "status": "sat",
            "witness": {"colors": best_colors},
            "iterations": iterations,
            "best_objective": 0,
            "gap": 0.0,
        }
    return {
        "status": "unknown",
        "witness": None,
        "iterations": iterations,
        "best_objective": best_conflicts,
        "gap": round(best_conflicts / max(1, len(edges)), 6),
    }


def _solve_f3(instance: dict[str, Any], rng: random.Random, deadline: float) -> dict[str, Any]:
    n = instance["n"]
    num_dims = instance["num_dims"]
    weights = instance["weights"]
    values = instance["values"]
    capacities = instance["capacities"]
    target = instance["target_value"]

    # Deterministic normalized density greedy initialization.
    ratios = [
        values[i] / max(1e-9, sum(weights[d][i] / max(1, capacities[d]) for d in range(num_dims)))
        for i in range(n)
    ]
    order = sorted(range(n), key=lambda i: (-ratios[i], -values[i], i))

    def pack_greedy(item_order: list[int]) -> tuple[list[int], list[int], int]:
        used = [0] * num_dims
        sel = [0] * n
        val = 0
        for i in item_order:
            if all(used[d] + weights[d][i] <= capacities[d] for d in range(num_dims)):
                for d in range(num_dims):
                    used[d] += weights[d][i]
                sel[i] = 1
                val += values[i]
        return sel, used, val

    def greedy_fill(sel: list[int], used: list[int], val: int, item_order: list[int]) -> int:
        for i in item_order:
            if sel[i] == 0 and all(used[d] + weights[d][i] <= capacities[d] for d in range(num_dims)):
                for d in range(num_dims):
                    used[d] += weights[d][i]
                sel[i] = 1
                val += values[i]
        return val

    sel, used, cur_val = pack_greedy(order)
    best_sel = list(sel)
    best_val = cur_val
    iterations = 1

    # Steepest/randomized 1-1 swap + add moves with ruin-and-recreate restarts.
    stagnant = 0
    while best_val < target and time.perf_counter() < deadline:
        in_items = [i for i in range(n) if sel[i] == 1]
        out_items = [i for i in range(n) if sel[i] == 0]
        improved = False

        if in_items and out_items:
            rng.shuffle(in_items)
            rng.shuffle(out_items)
            # Sample bounded pairs so N=200 runs many restarts inside 25 ms.
            best_swap = None
            best_gain = 0
            cap_in = min(len(in_items), 20)
            cap_out = min(len(out_items), 20)
            for idx_i in range(cap_in):
                rm = in_items[idx_i]
                for idx_j in range(cap_out):
                    add = out_items[idx_j]
                    gain = values[add] - values[rm]
                    if gain <= best_gain:
                        continue
                    if all(used[d] - weights[d][rm] + weights[d][add] <= capacities[d] for d in range(num_dims)):
                        best_gain = gain
                        best_swap = (rm, add)
            if best_swap is not None:
                rm, add = best_swap
                sel[rm] = 0
                sel[add] = 1
                for d in range(num_dims):
                    used[d] += weights[d][add] - weights[d][rm]
                cur_val += best_gain
                cur_val = greedy_fill(sel, used, cur_val, order)
                improved = True

        # Try 1-out / 2-in upgrade when 1-1 swap stalls.
        if not improved and in_items and len(out_items) >= 2:
            rm = rng.choice(in_items)
            rem_cap = [capacities[d] - (used[d] - weights[d][rm]) for d in range(num_dims)]
            cand_out = [i for i in out_items if all(weights[d][i] <= rem_cap[d] for d in range(num_dims))]
            if len(cand_out) >= 2:
                a, b = rng.sample(cand_out, 2)
                if values[a] + values[b] > values[rm] and all(
                    weights[d][a] + weights[d][b] <= rem_cap[d] for d in range(num_dims)
                ):
                    sel[rm] = 0
                    sel[a] = 1
                    sel[b] = 1
                    for d in range(num_dims):
                        used[d] += weights[d][a] + weights[d][b] - weights[d][rm]
                    cur_val += values[a] + values[b] - values[rm]
                    cur_val = greedy_fill(sel, used, cur_val, order)
                    improved = True

        iterations += 1
        if cur_val > best_val:
            best_val = cur_val
            best_sel = list(sel)
            stagnant = 0
        else:
            stagnant += 1

        if stagnant >= 8:
            # Perturb by dropping a random subset of packed items and refilling in noisy ratio order.
            if in_items:
                drop_k = max(1, min(len(in_items), rng.randint(1, max(2, len(in_items) // 4))))
                for rm in rng.sample(in_items, drop_k):
                    sel[rm] = 0
                    for d in range(num_dims):
                        used[d] -= weights[d][rm]
                    cur_val -= values[rm]
            noisy_order = sorted(range(n), key=lambda i: -(ratios[i] * rng.uniform(0.75, 1.25)))
            cur_val = greedy_fill(sel, used, cur_val, noisy_order)
            if cur_val > best_val:
                best_val = cur_val
                best_sel = list(sel)
            stagnant = 0

    gap = max(0.0, (target - best_val) / max(1, target))
    if best_val >= target:
        return {
            "status": "sat",
            "witness": {"selected": best_sel, "claimed_value": best_val},
            "iterations": iterations,
            "best_objective": best_val,
            "gap": 0.0,
        }
    return {
        "status": "unknown",
        "witness": None,
        "iterations": iterations,
        "best_objective": best_val,
        "gap": round(gap, 6),
    }


def solve_heuristic(instance: dict[str, Any], *, budget_ms: float = 25.0) -> dict[str, Any]:
    """Run Arm A pure-stdlib heuristic with a bounded per-instance wall budget."""
    if budget_ms <= 0.0:
        raise ValueError(f"budget_ms must be > 0, got {budget_ms}")
    start = time.perf_counter()
    deadline = start + (budget_ms / 1000.0)
    rng = random.Random(int(instance["seed"]) ^ 0xA1F046E)
    family = instance["family"]

    if family == "F1_scheduling":
        out = _solve_f1(instance, rng, deadline)
    elif family == "F2_coloring":
        out = _solve_f2(instance, rng, deadline)
    elif family == "F3_mkp":
        out = _solve_f3(instance, rng, deadline)
    else:
        raise ValueError(f"Unknown benchmark family: {family}")

    out["wall_ms"] = round((time.perf_counter() - start) * 1000.0, 4)
    return out
