"""Pure-stdlib statistical helpers for AiForge v2.5 Phase 3 benchmarks.

Implements Wilson 95% score intervals, exact two-sided McNemar tests, and
seeded stratified paired percentile bootstrap confidence intervals.
"""

from __future__ import annotations

from fractions import Fraction
import math
import random
from typing import Sequence

Z_95 = 1.959963984540054


def percentile(values: Sequence[float], q: float) -> float:
    """Linearly interpolated percentile for q in [0.0, 1.0]."""
    if not values:
        raise ValueError("percentile requires non-empty values")
    if not 0.0 <= q <= 1.0:
        raise ValueError(f"q must be in [0, 1], got {q}")
    ordered = sorted(float(v) for v in values)
    if len(ordered) == 1:
        return ordered[0]
    pos = q * (len(ordered) - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return ordered[lo]
    weight = pos - lo
    return ordered[lo] * (1.0 - weight) + ordered[hi] * weight


def median(values: Sequence[float]) -> float:
    """Return sample median of non-empty values."""
    return percentile(values, 0.5)


def wilson_ci(k: int, n: int, z: float = Z_95) -> dict[str, float | int]:
    """Compute Wilson score confidence interval for binomial proportion k / n."""
    if type(k) is not int or type(n) is not int:
        raise TypeError("k and n must be strict integers")
    if n <= 0:
        raise ValueError(f"n must be > 0, got {n}")
    if k < 0 or k > n:
        raise ValueError(f"k must be in [0, {n}], got {k}")
    if z <= 0.0 or not math.isfinite(z):
        raise ValueError(f"z must be finite and > 0, got {z}")

    p_hat = k / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p_hat + z2 / (2.0 * n)) / denom
    margin = (z * math.sqrt((p_hat * (1.0 - p_hat) / n) + (z2 / (4.0 * n * n)))) / denom
    low = max(0.0, center - margin)
    high = min(1.0, center + margin)
    return {
        "k": k,
        "n": n,
        "p": round(p_hat, 6),
        "low": round(low, 6),
        "high": round(high, 6),
        "half_width": round((high - low) / 2.0, 6),
    }


def mcnemar_exact(b: int, c: int) -> dict[str, float | int]:
    """Exact two-sided McNemar test on discordant pair counts (b, c).

    b: Arm A solved (1), Arm C did not (0).
    c: Arm A did not (0), Arm C solved (1).
    """
    if type(b) is not int or type(c) is not int:
        raise TypeError("b and c must be strict integers")
    if b < 0 or c < 0:
        raise ValueError(f"b and c must be non-negative, got ({b}, {c})")
    n = b + c
    if n == 0:
        return {"b": b, "c": c, "n_discordant": 0, "p_value": 1.0}

    k = min(b, c)
    if n <= 2000:
        tail = sum(math.comb(n, i) for i in range(k + 1))
        exact_p = Fraction(2 * tail, 1 << n)
        p_val = min(1.0, float(exact_p))
    else:
        log_denom = n * math.log(2.0)
        log_n_fact = math.lgamma(n + 1)
        prob = sum(
            math.exp(log_n_fact - math.lgamma(i + 1) - math.lgamma(n - i + 1) - log_denom)
            for i in range(k + 1)
        )
        p_val = min(1.0, 2.0 * prob)
    return {
        "b": b,
        "c": c,
        "n_discordant": n,
        "p_value": round(p_val, 12),
    }


def stratified_paired_bootstrap(
    strata: dict[str, Sequence[tuple[float, float]]],
    *,
    statistic: str = "mean_diff",
    num_resamples: int = 10000,
    seed: int = 20270102,
    alpha: float = 0.05,
) -> dict[str, float | int | str]:
    """Stratified paired percentile bootstrap CI over (arm_a, arm_c) pairs.

    Each stratum key represents a cell (e.g., 'F1:10'). Resampling occurs
    independently with replacement inside every non-empty stratum.
    """
    if statistic not in ("mean_diff", "median_ratio"):
        raise ValueError(f"Unsupported statistic: {statistic}")
    if num_resamples < 100:
        raise ValueError(f"num_resamples must be >= 100, got {num_resamples}")
    if not 0.0 < alpha < 1.0:
        raise ValueError(f"alpha must be in (0, 1), got {alpha}")

    active_strata: list[list[float]] = []
    pooled_obs: list[float] = []
    for key in sorted(strata):
        pairs = strata[key]
        if not pairs:
            continue
        cell_vals: list[float] = []
        for a_val, c_val in pairs:
            if not (math.isfinite(a_val) and math.isfinite(c_val)):
                raise ValueError(f"Non-finite observation in stratum {key}")
            if statistic == "mean_diff":
                val = float(c_val) - float(a_val)
            else:
                if a_val <= 0.0:
                    raise ValueError(f"median_ratio requires positive arm_a values in {key}")
                val = float(c_val) / float(a_val)
            cell_vals.append(val)
        active_strata.append(cell_vals)
        pooled_obs.extend(cell_vals)

    total_n = len(pooled_obs)
    if total_n == 0:
        raise ValueError("stratified_paired_bootstrap requires at least one pair")

    if statistic == "mean_diff":
        point = sum(pooled_obs) / total_n
    else:
        point = median(pooled_obs)

    rng = random.Random(seed)
    replicates: list[float] = []
    if statistic == "mean_diff":
        for _ in range(num_resamples):
            acc = 0.0
            for cell in active_strata:
                m = len(cell)
                for _j in range(m):
                    acc += cell[rng.randrange(m)]
            replicates.append(acc / total_n)
    else:
        for _ in range(num_resamples):
            sample: list[float] = []
            for cell in active_strata:
                m = len(cell)
                sample.extend(cell[rng.randrange(m)] for _j in range(m))
            sample.sort()
            mid = total_n // 2
            if total_n % 2 == 1:
                replicates.append(sample[mid])
            else:
                replicates.append(0.5 * (sample[mid - 1] + sample[mid]))

    low = percentile(replicates, alpha / 2.0)
    high = percentile(replicates, 1.0 - alpha / 2.0)
    return {
        "statistic": statistic,
        "n_pairs": total_n,
        "n_strata": len(active_strata),
        "num_resamples": num_resamples,
        "seed": seed,
        "point": round(point, 6),
        "low": round(low, 6),
        "high": round(high, 6),
    }
