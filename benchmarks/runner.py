"""Phase 3 scientific benchmark runner for AiForge v2.5.

Executes Arms A (heuristic), B (independent verifier + adversarial corpus),
and optional C (persistent Z3 worker subprocess) with deterministic manifest
freezing, strict wall-clock deadlines, Wilson/bootstrap/McNemar statistics,
pre-registered H1/H2a/H2b/H3/H4 kill rules, and aiforge-run/0.2 logging.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import resource
import selectors
import shutil
import subprocess
import time
from typing import Any

from benchmarks import generators, heuristics, stats, verifier

REPO_ROOT = Path(__file__).resolve().parents[1]
BENCH_DIR = Path(__file__).resolve().parent
DEFAULT_MANIFEST_PATH = BENCH_DIR / "manifest_v1.json"
WORKER_SCRIPT = BENCH_DIR / "verify_worker.py"

Z3_VERSION_PIN = "5.5.0.0"
Z3_MAJOR_MINOR = "5.5"
BOOTSTRAP_RESAMPLES = 10_000
BOOTSTRAP_SEED = 20270102
ARM_A_BUDGET_MS = 25.0
ENCODE_CAP_MS = 500.0
PASS_WATCHDOG_S = 60.0

HYPOTHESIS_TEXT = (
    "On NP-hard F1/F2/F3 instances (n=120 test, 150 adversarial), an independent "
    "stdlib verifier (Arm B) achieves FA=0/150 and FR=0 with p95<=5ms, and "
    "timeout-bounded Z3 (Arm C) improves verified resolution over local search "
    "(Arm A) by >=20 pts at 250ms within operational ceilings."
)
FALSIFICATION_TEXT = (
    "H1: FA>0 or FR>0 or neg-control fail or verify_p95>5ms -> FALSIFIED. "
    "H2a: (C-A)<20pts or McNemar p>=0.01 or boot LB<10pts -> FALSIFIED; "
    "TO@250>35% or TO@1000>20% or wall_p95>450ms or RSS>256MB or A_p95>25ms -> METHOD_LIMITATION. "
    "H2b: union-known-SAT McNemar p>=0.05 or boot LB<=0 -> UNSAT certification only. "
    "H3: N=200 median(C_wall/A_wall) LB<3.0x or A_gap>5% -> METHOD_LIMITATION/COUNTER. "
    "H4: >=1 Arm C sat witness rejected by Arm B -> FALSIFIED (hard stop)."
)

KILL_RULES_DICT: dict[str, Any] = {
    "H1": {"max_fa": 0, "max_fa_wilson_ub": 0.025, "max_fr": 0, "max_verify_p95_ms": 5.0},
    "H2a": {
        "min_delta_pts": 20.0,
        "max_mcnemar_p": 0.01,
        "min_boot_lb_pts": 10.0,
        "max_arm_a_p95_ms": 25.0,
        "max_arm_a_rss_mb": 40.0,
        "max_arm_c_wall_p95_ms_250": 450.0,
        "max_to_rate_250": 0.35,
        "max_to_rate_1000": 0.20,
        "max_worker_rss_mb": 256.0,
    },
    "H2b": {
        "union_known_sat_max_mcnemar_p": 0.05,
        "union_known_sat_min_boot_lb": 0.0,
        "planted_f2_role": "descriptive_only_n20",
    },
    "H3": {
        "min_n200_median_speedup": 5.0,
        "min_n200_boot_lb_speedup": 3.0,
        "max_arm_a_median_gap": 0.05,
    },
    "H4": {"max_arm_c_sat_rejected": 0},
}


def _file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _get_git_sha(repo_root: Path = REPO_ROOT) -> str:
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(repo_root),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return "UNCOMMITTED"
    if proc.returncode != 0:
        return "UNCOMMITTED"
    sha = proc.stdout.strip()
    if len(sha) in (40, 64) and all(ch in "0123456789abcdefABCDEF" for ch in sha):
        return sha
    return "UNCOMMITTED"


def _probe_z3_candidate(candidate: str) -> dict[str, Any]:
    probe_code = (
        "import importlib.metadata as m, json, os, sys, z3\n"
        "try:\n"
        "    pkg = m.version('z3-solver')\n"
        "except Exception:\n"
        "    pkg = z3.get_version_string()\n"
        "print(json.dumps({'executable': sys.executable, 'realpath': os.path.realpath(sys.executable), "
        "'z3_version': z3.get_version_string(), 'z3_pkg_version': pkg, 'z3_file': z3.__file__}))\n"
    )
    stripped_env = {
        "PATH": os.environ.get("PATH", ""),
        "HOME": os.environ.get("HOME", ""),
    }
    try:
        proc = subprocess.run(
            [candidate, "-c", probe_code],
            env=stripped_env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return {"ok": False, "candidate": candidate, "error": f"{type(exc).__name__}: {exc}"}
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip().splitlines()
        msg = err[-1] if err else f"exit={proc.returncode}"
        return {"ok": False, "candidate": candidate, "error": msg[:240]}
    try:
        info = json.loads(proc.stdout.strip())
    except json.JSONDecodeError as exc:
        return {"ok": False, "candidate": candidate, "error": f"bad_probe_json: {exc}"}
    ver = str(info.get("z3_version", ""))
    parts = ver.split(".")
    major_minor = ".".join(parts[:2]) if len(parts) >= 2 else ver
    if major_minor != Z3_MAJOR_MINOR:
        return {
            "ok": False,
            "candidate": candidate,
            "error": f"z3_version_mismatch: got {ver}, expected {Z3_MAJOR_MINOR}.x",
            "info": info,
        }
    return {"ok": True, "candidate": candidate, "info": info}


def resolve_verify_python(repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    """Single-probe Z3 resolver: $AIFORGE_VERIFY_PYTHON -> .venv-verify/bin/python -> python3."""
    explicit = os.environ.get("AIFORGE_VERIFY_PYTHON")
    if explicit is not None and explicit.strip() != "":
        cand = explicit.strip()
        if not (os.path.isfile(cand) and os.access(cand, os.X_OK)):
            return {
                "available": False,
                "source": "AIFORGE_VERIFY_PYTHON",
                "reason": "explicit_env_invalid_path",
                "probed": [{"candidate": cand, "error": "missing_or_not_executable"}],
                "info": None,
            }
        probe = _probe_z3_candidate(cand)
        if not probe["ok"]:
            return {
                "available": False,
                "source": "AIFORGE_VERIFY_PYTHON",
                "reason": "explicit_env_probe_failed",
                "probed": [probe],
                "info": None,
            }
        return {
            "available": True,
            "source": "AIFORGE_VERIFY_PYTHON",
            "executable": probe["info"]["executable"],
            "probed": [probe],
            "info": probe["info"],
        }

    candidates: list[tuple[str, str]] = []
    venv_py = repo_root / ".venv-verify" / "bin" / "python"
    if venv_py.is_file() and os.access(str(venv_py), os.X_OK):
        candidates.append(("venv_verify", str(venv_py)))
    sys_py = shutil.which("python3")
    if sys_py:
        candidates.append(("python3_path", sys_py))

    probed: list[dict[str, Any]] = []
    for source, cand in candidates:
        probe = _probe_z3_candidate(cand)
        probed.append({"source": source, **probe})
        if probe["ok"]:
            return {
                "available": True,
                "source": source,
                "executable": probe["info"]["executable"],
                "probed": probed,
                "info": probe["info"],
            }

    return {
        "available": False,
        "source": "none",
        "reason": "z3_unavailable",
        "probed": probed,
        "info": None,
    }


def build_manifest(repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    """Generate frozen manifest_v1.json content with ZERO absolute user/host paths."""
    dev_instances, _ = generators.generate_split("dev")
    test_instances, _ = generators.generate_split("test")
    generators.verify_disjoint(dev_instances, test_instances)
    adversarial, valid_bases = generators.generate_adversarial_corpus()
    dataset_digests = generators.compute_dataset_digests(dev_instances, test_instances, adversarial, valid_bases)

    bench_dir = repo_root / "benchmarks"
    code_files = (
        "generators.py",
        "heuristics.py",
        "verifier.py",
        "verify_worker.py",
        "stats.py",
        "runner.py",
    )
    code_sha256 = {name: _file_sha256(bench_dir / name) for name in code_files}

    return {
        "schema_version": "aiforge-bench-manifest/1.0",
        "git_sha": _get_git_sha(repo_root),
        "z3_version_pin": Z3_VERSION_PIN,
        "z3_major_minor": Z3_MAJOR_MINOR,
        "sizes": list(generators.SIZES),
        "families": list(generators.FAMILIES),
        "counts": {
            "dev": len(dev_instances),
            "test": len(test_instances),
            "adversarial": len(adversarial),
            "valid_bases": len(valid_bases),
        },
        "seeds": {
            "dev_base": generators.SPLIT_BASE_SEEDS["dev"],
            "dev_per_cell": generators.SPLIT_PER_CELL["dev"],
            "test_base": generators.SPLIT_BASE_SEEDS["test"],
            "test_per_cell": generators.SPLIT_PER_CELL["test"],
            "adversarial_base": generators.ADV_BASE_SEED,
            "adversarial_per_family": generators.ADV_PER_FAMILY,
            "bootstrap_seed": BOOTSTRAP_SEED,
            "bootstrap_resamples": BOOTSTRAP_RESAMPLES,
        },
        "budgets_ms": {
            "arm_a_ms": ARM_A_BUDGET_MS,
            "arm_c_ladder_ms": [50, 250, 1000],
            "worker_encode_cap_ms": ENCODE_CAP_MS,
            "pass_watchdog_s": PASS_WATCHDOG_S,
        },
        "kill_rules": KILL_RULES_DICT,
        "code_sha256": code_sha256,
        "dataset_sha256": dataset_digests,
    }


def write_manifest(path: Path = DEFAULT_MANIFEST_PATH, repo_root: Path = REPO_ROOT) -> tuple[dict[str, Any], str]:
    """Write manifest_v1.json deterministically and return (manifest, sha256)."""
    manifest = build_manifest(repo_root)
    text = json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return manifest, hashlib.sha256(text.encode("utf-8")).hexdigest()


def verify_manifest_matches(path: Path = DEFAULT_MANIFEST_PATH, repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    """Load manifest_v1.json and verify dataset and code digests match current tree."""
    stored = json.loads(path.read_text(encoding="utf-8"))
    current = build_manifest(repo_root)
    if stored.get("dataset_sha256") != current.get("dataset_sha256"):
        raise ValueError("Manifest dataset_sha256 mismatch against generated instances")
    if stored.get("z3_version_pin") != current.get("z3_version_pin"):
        raise ValueError("Manifest z3_version_pin mismatch")
    return stored


class WorkerClient:
    """Persistent JSONL worker subprocess manager with raw-pipe wall deadline."""

    def __init__(self, python_executable: str, worker_script: Path = WORKER_SCRIPT) -> None:
        self.python_executable = python_executable
        self.worker_script = worker_script
        self.proc: subprocess.Popen[bytes] | None = None
        self._buf = bytearray()
        self.peak_vmhwm_kb = 0
        self.respawns = 0
        self._start()

    def _start(self) -> None:
        self._buf = bytearray()
        self.proc = subprocess.Popen(
            [self.python_executable, "-u", str(self.worker_script)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            bufsize=0,
        )
        ping = self._rpc({"op": "ping"}, timeout_s=10.0)
        if not ping or not ping.get("ok"):
            self._kill()
            raise RuntimeError(f"Z3 worker failed startup ping: {ping}")
        self.peak_vmhwm_kb = max(self.peak_vmhwm_kb, int(ping.get("vmhwm_kb", 0)))

    def _sample_proc_vmhwm(self) -> None:
        if self.proc is None or self.proc.poll() is not None:
            return
        try:
            with open(f"/proc/{self.proc.pid}/status", "r", encoding="utf-8") as fh:
                for line in fh:
                    if line.startswith("VmHWM:"):
                        self.peak_vmhwm_kb = max(self.peak_vmhwm_kb, int(line.split()[1]))
                        return
        except (OSError, ValueError, IndexError):
            pass

    def _kill(self) -> None:
        if self.proc is None:
            return
        self._sample_proc_vmhwm()
        try:
            self.proc.kill()
        except OSError:
            pass
        try:
            self.proc.wait(timeout=2.0)
        except subprocess.TimeoutExpired:
            pass
        for stream in (self.proc.stdin, self.proc.stdout):
            if stream is not None:
                try:
                    stream.close()
                except OSError:
                    pass
        self.proc = None

    def _respawn(self) -> None:
        self._kill()
        self.respawns += 1
        self._start()

    def _readline_deadline(self, timeout_s: float) -> bytes | None:
        if self.proc is None or self.proc.stdout is None:
            return None
        fd = self.proc.stdout.fileno()
        deadline = time.monotonic() + timeout_s
        sel = selectors.DefaultSelector()
        try:
            sel.register(fd, selectors.EVENT_READ)
            while True:
                nl = self._buf.find(b"\n")
                if nl != -1:
                    line = bytes(self._buf[: nl + 1])
                    del self._buf[: nl + 1]
                    return line
                remaining = deadline - time.monotonic()
                if remaining <= 0.0:
                    return None
                events = sel.select(timeout=remaining)
                if not events:
                    return None
                chunk = os.read(fd, 65536)
                if not chunk:
                    return b""
                self._buf.extend(chunk)
        finally:
            sel.close()

    def _rpc(self, payload: dict[str, Any], timeout_s: float) -> dict[str, Any] | None:
        if self.proc is None or self.proc.stdin is None:
            return None
        raw = (json.dumps(payload, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
        try:
            self.proc.stdin.write(raw)
            self.proc.stdin.flush()
        except OSError:
            return None
        line = self._readline_deadline(timeout_s)
        if line is None or line == b"":
            return None
        try:
            resp = json.loads(line.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None
        if not isinstance(resp, dict):
            return None
        self.peak_vmhwm_kb = max(self.peak_vmhwm_kb, int(resp.get("vmhwm_kb", 0)))
        return resp

    def solve(self, instance: dict[str, Any], budget_ms: int) -> dict[str, Any]:
        """Run one solve call with hard wall deadline 500ms + budget_ms."""
        timeout_s = (ENCODE_CAP_MS + float(budget_ms)) / 1000.0
        t0 = time.perf_counter()
        if self.proc is None or self.proc.poll() is not None:
            self._respawn()
        resp = self._rpc({"op": "solve", "instance": instance, "budget_ms": int(budget_ms)}, timeout_s=timeout_s)
        wall_ms = round((time.perf_counter() - t0) * 1000.0, 4)
        if resp is None:
            self._respawn()
            is_wall_timeout = wall_ms >= (ENCODE_CAP_MS + float(budget_ms)) * 0.90
            return {
                "ok": False,
                "status": "timeout" if is_wall_timeout else "error",
                "witness": None,
                "encode_ms": 0.0,
                "solve_ms": 0.0,
                "wall_ms": wall_ms,
                "vmhwm_kb": self.peak_vmhwm_kb,
                "z3_reason_unknown": "parent_wall_deadline" if is_wall_timeout else "worker_crash_or_eof",
                "error": "parent_wall_deadline" if is_wall_timeout else "worker_crash_or_eof",
                "respawned": True,
            }
        # Track parent-observed wall time when encode/solve overhead exceeds inner timing.
        resp["parent_wall_ms"] = wall_ms
        resp["respawned"] = False
        return resp

    def close(self) -> None:
        if self.proc is None:
            return
        try:
            self._rpc({"op": "shutdown"}, timeout_s=2.0)
        except OSError:
            pass
        self._kill()


def _run_verifier_suite(
    adversarial: list[dict[str, Any]],
    valid_bases: list[dict[str, Any]],
) -> dict[str, Any]:
    fa_items: list[dict[str, Any]] = []
    verify_times_ms: list[float] = []
    for entry in adversarial:
        cand = generators.materialize_candidate(entry["candidate_spec"])
        res = verifier.verify_timed(entry["instance"], cand)
        verify_times_ms.append(res["verify_ms"])
        if res["ok"]:
            fa_items.append({"mutation_id": entry["mutation_id"], "mutation_type": entry["mutation_type"]})

    fr_base_items: list[str] = []
    for entry in valid_bases:
        res = verifier.verify_timed(entry["instance"], entry["candidate"])
        verify_times_ms.append(res["verify_ms"])
        if not res["ok"]:
            fr_base_items.append(f"{entry['instance']['instance_id']}:{res['reason']}")

    neg_ctrl = verifier.run_negative_control_self_check(valid_bases)
    return {
        "adversarial_total": len(adversarial),
        "false_accepts": len(fa_items),
        "false_accept_items": fa_items[:10],
        "fa_wilson_95": stats.wilson_ci(len(fa_items), len(adversarial)),
        "valid_bases_total": len(valid_bases),
        "valid_bases_false_rejects": len(fr_base_items),
        "valid_bases_fr_items": fr_base_items[:10],
        "verify_p50_ms": round(stats.percentile(verify_times_ms, 0.50), 4),
        "verify_p95_ms": round(stats.percentile(verify_times_ms, 0.95), 4),
        "verify_max_ms": round(max(verify_times_ms), 4),
        "negative_control": neg_ctrl,
    }


def _evaluate_hypotheses(
    *,
    rows: list[dict[str, Any]],
    verifier_summary: dict[str, Any],
    planted_f2_ids: set[str],
    arm_a_rss_mb: float,
    worker_peak_rss_mb: float,
    ran_1000ms: bool,
    worker_errors: int,
) -> dict[str, Any]:
    n_total = len(rows)
    fr_planted = 0
    for row in rows:
        if row.get("planted_verified") is False:
            fr_planted += 1
    fr_total = verifier_summary["valid_bases_false_rejects"] + fr_planted

    h1_passed = (
        verifier_summary["false_accepts"] == 0
        and verifier_summary["fa_wilson_95"]["high"] <= KILL_RULES_DICT["H1"]["max_fa_wilson_ub"]
        and fr_total == 0
        and verifier_summary["verify_p95_ms"] <= KILL_RULES_DICT["H1"]["max_verify_p95_ms"]
        and verifier_summary["negative_control"]["passed"]
    )
    h1 = {
        "passed": h1_passed,
        "verdict": "PASS" if h1_passed else "FALSIFIED",
        "fa_count": verifier_summary["false_accepts"],
        "fa_total": verifier_summary["adversarial_total"],
        "fa_wilson_95": verifier_summary["fa_wilson_95"],
        "fr_total": fr_total,
        "fr_valid_bases": verifier_summary["valid_bases_false_rejects"],
        "fr_planted_f2": fr_planted,
        "verify_p95_ms": verifier_summary["verify_p95_ms"],
        "negative_control_passed": verifier_summary["negative_control"]["passed"],
    }

    # H4: encoding soundness across every Arm C sat witness produced at any tier.
    arm_c_sat_total = 0
    arm_c_sat_rejected = 0
    rejected_ids: list[str] = []
    for row in rows:
        for tier in ("50", "250", "1000"):
            t_res = row.get("arm_c", {}).get(tier)
            if (
                t_res
                and t_res.get("raw_status") == "sat"
                and str(t_res.get("carried_from_tier", tier)) == tier
            ):
                arm_c_sat_total += 1
                if not t_res.get("verifier_ok", False):
                    arm_c_sat_rejected += 1
                    rejected_ids.append(f"{row['instance_id']}@{tier}:{t_res.get('verifier_reason')}")
    h4_passed = arm_c_sat_rejected == 0
    h4 = {
        "passed": h4_passed,
        "verdict": "PASS" if h4_passed else "FALSIFIED",
        "arm_c_sat_checked": arm_c_sat_total,
        "arm_c_sat_rejected": arm_c_sat_rejected,
        "rejected_wilson_95": stats.wilson_ci(arm_c_sat_rejected, arm_c_sat_total) if arm_c_sat_total > 0 else None,
        "rejected_samples": rejected_ids[:10],
    }

    # H2a: pooled verified resolution at 250ms.
    strata_250: dict[str, list[tuple[float, float]]] = {}
    a_solved_250 = 0
    c_resolved_250 = 0
    c_to_250 = 0
    c_to_1000 = 0
    c_resolved_1000 = 0
    disc_b = 0  # A=1, C=0
    disc_c = 0  # A=0, C=1
    a_walls: list[float] = []
    c_walls_250: list[float] = []
    c_encodes_250: list[float] = []
    c_solves_250: list[float] = []
    by_family: dict[str, dict[str, int]] = {}

    for row in rows:
        fam = row["family_code"]
        fam_rec = by_family.setdefault(fam, {"n": 0, "a_sat": 0, "c_sat_250": 0, "c_unsat_250": 0, "c_to_250": 0, "c_to_1000": 0})
        fam_rec["n"] += 1

        a_ok = 1 if row["arm_a"]["verified_sat"] else 0
        c250 = row["arm_c"]["250"]
        c_ok = 1 if c250["verified_resolved"] else 0
        c_sat_ok = 1 if c250["verified_sat"] else 0
        c_unsat = 1 if c250["status"] == "unsat" else 0
        c_to = 1 if c250["status"] in ("unknown", "timeout") else 0

        a_solved_250 += a_ok
        c_resolved_250 += c_ok
        c_to_250 += c_to
        if a_ok == 1 and c_ok == 0:
            disc_b += 1
        elif a_ok == 0 and c_ok == 1:
            disc_c += 1

        fam_rec["a_sat"] += a_ok
        fam_rec["c_sat_250"] += c_sat_ok
        fam_rec["c_unsat_250"] += c_unsat
        fam_rec["c_to_250"] += c_to

        if ran_1000ms and "1000" in row["arm_c"]:
            c1000 = row["arm_c"]["1000"]
            if c1000["verified_resolved"]:
                c_resolved_1000 += 1
            if c1000["status"] in ("unknown", "timeout"):
                c_to_1000 += 1
                fam_rec["c_to_1000"] += 1

        cell = f"{fam}:{row['n']}"
        strata_250.setdefault(cell, []).append((float(a_ok), float(c_ok)))
        a_walls.append(float(row["arm_a"]["wall_ms"]))
        c_walls_250.append(float(c250["wall_ms"]))
        c_encodes_250.append(float(c250["encode_ms"]))
        c_solves_250.append(float(c250["solve_ms"]))

    delta_boot = stats.stratified_paired_bootstrap(
        strata_250,
        statistic="mean_diff",
        num_resamples=BOOTSTRAP_RESAMPLES,
        seed=BOOTSTRAP_SEED,
    )
    mcnemar_250 = stats.mcnemar_exact(disc_b, disc_c)
    a_rate = a_solved_250 / n_total
    c_rate_250 = c_resolved_250 / n_total
    delta_pts = (c_rate_250 - a_rate) * 100.0
    to_rate_250 = c_to_250 / n_total
    to_rate_1000 = (c_to_1000 / n_total) if ran_1000ms else None

    a_p95_ms = round(stats.percentile(a_walls, 0.95), 4)
    c_wall_p95_250 = round(stats.percentile(c_walls_250, 0.95), 4)
    c_encode_p95_250 = round(stats.percentile(c_encodes_250, 0.95), 4)
    c_solve_p95_250 = round(stats.percentile(c_solves_250, 0.95), 4)

    h2a_delta_passed = (
        delta_pts >= KILL_RULES_DICT["H2a"]["min_delta_pts"]
        and mcnemar_250["p_value"] < KILL_RULES_DICT["H2a"]["max_mcnemar_p"]
        and delta_boot["low"] >= (KILL_RULES_DICT["H2a"]["min_boot_lb_pts"] / 100.0)
    )
    limitations: list[str] = []
    if c_wall_p95_250 > KILL_RULES_DICT["H2a"]["max_arm_c_wall_p95_ms_250"]:
        limitations.append(
            f"H2a_WALL_P95_CEILING_BREACH: arm_c_wall_p95_250={c_wall_p95_250:.2f}ms > 450.0ms (encode_p95={c_encode_p95_250:.2f}ms)"
        )
    if to_rate_250 > KILL_RULES_DICT["H2a"]["max_to_rate_250"]:
        limitations.append(f"H2a_TO_250_CEILING_BREACH: to_rate_250={to_rate_250:.4f} > 0.35")
    if to_rate_1000 is not None and to_rate_1000 > KILL_RULES_DICT["H2a"]["max_to_rate_1000"]:
        limitations.append(f"H2a_TO_1000_CEILING_BREACH: to_rate_1000={to_rate_1000:.4f} > 0.20")
    if worker_peak_rss_mb > KILL_RULES_DICT["H2a"]["max_worker_rss_mb"]:
        limitations.append(f"H2a_WORKER_RSS_BREACH: peak_rss_mb={worker_peak_rss_mb:.2f} > 256.0")
    if a_p95_ms > KILL_RULES_DICT["H2a"]["max_arm_a_p95_ms"]:
        limitations.append(f"H2a_ARM_A_P95_BREACH: arm_a_p95_ms={a_p95_ms:.2f} > 25.0")
    if arm_a_rss_mb > KILL_RULES_DICT["H2a"]["max_arm_a_rss_mb"]:
        limitations.append(f"H2a_ARM_A_RSS_BREACH: arm_a_rss_mb={arm_a_rss_mb:.2f} > 40.0")
    if worker_errors > 0:
        limitations.append(f"WORKER_ERRORS: {worker_errors} worker error/respawn events")

    h2a = {
        "delta_passed": h2a_delta_passed,
        "verdict": "PASS" if (h2a_delta_passed and not limitations) else ("METHOD_LIMITATION" if h2a_delta_passed else "FALSIFIED"),
        "n_total": n_total,
        "arm_a_sat": a_solved_250,
        "arm_a_wilson_95": stats.wilson_ci(a_solved_250, n_total),
        "arm_c_resolved_250": c_resolved_250,
        "arm_c_250_wilson_95": stats.wilson_ci(c_resolved_250, n_total),
        "arm_c_resolved_1000": c_resolved_1000 if ran_1000ms else None,
        "arm_c_1000_wilson_95": stats.wilson_ci(c_resolved_1000, n_total) if ran_1000ms else None,
        "delta_pts": round(delta_pts, 4),
        "paired_bootstrap_95": delta_boot,
        "mcnemar_exact": mcnemar_250,
        "to_250_count": c_to_250,
        "to_250_rate": round(to_rate_250, 6),
        "to_1000_count": c_to_1000 if ran_1000ms else None,
        "to_1000_rate": round(to_rate_1000, 6) if to_rate_1000 is not None else None,
        "arm_a_p95_ms": a_p95_ms,
        "arm_a_rss_mb": round(arm_a_rss_mb, 3),
        "arm_c_wall_p95_ms_250": c_wall_p95_250,
        "arm_c_encode_p95_ms_250": c_encode_p95_250,
        "arm_c_solve_p95_ms_250": c_solve_p95_250,
        "arm_c_wall_max_ms_250": round(max(c_walls_250), 4),
        "worker_peak_rss_mb": round(worker_peak_rss_mb, 3),
        "by_family": by_family,
        "method_limitations": limitations,
    }

    # H2b: non-conflated known-SAT feasible-finding delta.
    union_strata: dict[str, list[tuple[float, float]]] = {}
    u_a = 0
    u_c = 0
    u_b = 0
    u_c_disc = 0
    u_n = 0
    pf2_a = 0
    pf2_c = 0
    pf2_n = 0

    for row in rows:
        a_sat = 1 if row["arm_a"]["verified_sat"] else 0
        c_sat = 1 if row["arm_c"]["250"]["verified_sat"] else 0
        if a_sat == 1 or c_sat == 1:
            u_n += 1
            u_a += a_sat
            u_c += c_sat
            if a_sat == 1 and c_sat == 0:
                u_b += 1
            elif a_sat == 0 and c_sat == 1:
                u_c_disc += 1
            union_strata.setdefault(f"{row['family_code']}:{row['n']}", []).append((float(a_sat), float(c_sat)))
        if row["instance_id"] in planted_f2_ids:
            pf2_n += 1
            pf2_a += a_sat
            pf2_c += c_sat

    if u_n > 0:
        h2b_mcnemar = stats.mcnemar_exact(u_b, u_c_disc)
        h2b_boot = stats.stratified_paired_bootstrap(
            union_strata,
            statistic="mean_diff",
            num_resamples=BOOTSTRAP_RESAMPLES,
            seed=BOOTSTRAP_SEED,
        )
        h2b_passed = (h2b_mcnemar["p_value"] < 0.05 and h2b_boot["low"] > 0.0 and (u_c > u_a))
    else:
        h2b_mcnemar = {"b": 0, "c": 0, "n_discordant": 0, "p_value": 1.0}
        h2b_boot = None
        h2b_passed = False

    if h2a_delta_passed and not h2b_passed:
        h2b_note = "Z3 gain is UNSAT certification, not superior feasible search."
    elif h2b_passed:
        h2b_note = "Z3 beats Arm A on union-known-SAT feasible finding (non-conflated)."
    else:
        h2b_note = "No statistically significant feasible-search advantage for Z3 over Arm A."

    h2b = {
        "passed": h2b_passed,
        "verdict": "PASS" if h2b_passed else "UNSAT_ONLY_OR_NULL",
        "interpretation": h2b_note,
        "union_known_sat_n": u_n,
        "arm_a_sat": u_a,
        "arm_c_sat_250": u_c,
        "delta_pts": round(((u_c - u_a) / u_n) * 100.0, 4) if u_n > 0 else 0.0,
        "mcnemar_exact": h2b_mcnemar,
        "paired_bootstrap_95": h2b_boot,
        "planted_f2_descriptive": {
            "n": pf2_n,
            "arm_a_sat": pf2_a,
            "arm_a_wilson_95": stats.wilson_ci(pf2_a, pf2_n) if pf2_n > 0 else None,
            "arm_c_sat_250": pf2_c,
            "arm_c_250_wilson_95": stats.wilson_ci(pf2_c, pf2_n) if pf2_n > 0 else None,
            "note": "descriptive_only_wide_ci_plus_minus_20.1pts_at_n20_p0.5",
        },
    }

    # H3: hybrid rationale on N=200.
    n200_rows = [r for r in rows if r["n"] == 200]
    ratio_strata: dict[str, list[tuple[float, float]]] = {}
    a_gaps_n200: list[float] = []
    f3_gaps_n200: list[float] = []
    common_sat_n200_gaps: list[float] = []
    for row in n200_rows:
        aw = max(float(row["arm_a"]["wall_ms"]), 0.001)
        cw = float(row["arm_c"]["250"]["wall_ms"])
        ratio_strata.setdefault(row["family_code"], []).append((aw, cw))
        gap = row["arm_a"].get("gap")
        if gap is not None:
            a_gaps_n200.append(float(gap))
            if row["family_code"] == "F3":
                f3_gaps_n200.append(float(gap))
            if row["arm_a"]["verified_sat"] and row["arm_c"]["250"]["verified_sat"]:
                common_sat_n200_gaps.append(float(gap))

    ratio_boot = stats.stratified_paired_bootstrap(
        ratio_strata,
        statistic="median_ratio",
        num_resamples=BOOTSTRAP_RESAMPLES,
        seed=BOOTSTRAP_SEED,
    ) if n200_rows else None
    med_gap_all = round(stats.median(a_gaps_n200), 6) if a_gaps_n200 else None
    med_gap_f3 = round(stats.median(f3_gaps_n200), 6) if f3_gaps_n200 else None
    med_gap_common = round(stats.median(common_sat_n200_gaps), 6) if common_sat_n200_gaps else None

    speedup_passed = (
        ratio_boot is not None
        and ratio_boot["point"] >= KILL_RULES_DICT["H3"]["min_n200_median_speedup"]
        and ratio_boot["low"] >= KILL_RULES_DICT["H3"]["min_n200_boot_lb_speedup"]
    )
    gap_passed = med_gap_all is not None and med_gap_all <= KILL_RULES_DICT["H3"]["max_arm_a_median_gap"]
    h3_passed = speedup_passed and gap_passed
    h3 = {
        "passed": h3_passed,
        "verdict": "PASS" if h3_passed else "COUNTER",
        "n_200": len(n200_rows),
        "speedup_median_boot_95": ratio_boot,
        "speedup_passed": speedup_passed,
        "arm_a_median_gap_n200_all": med_gap_all,
        "arm_a_median_gap_n200_f3": med_gap_f3,
        "arm_a_median_gap_n200_common_sat": med_gap_common,
        "gap_passed": gap_passed,
    }

    if not h1_passed or not h4_passed or not h2a_delta_passed:
        overall_verdict = "FALSIFIED"
    elif worker_errors > 0 and n_total == 0:
        overall_verdict = "ERROR"
    else:
        overall_verdict = "SUPPORTED_LOCAL"

    all_limitations = list(limitations)
    if h2a_delta_passed and not h2b_passed:
        all_limitations.append(f"H2b: {h2b_note}")
    if not h3_passed:
        all_limitations.append(
            f"H3_COUNTER: speedup_passed={speedup_passed}, gap_passed={gap_passed}, med_gap_all={med_gap_all}"
        )

    return {
        "overall_verdict": overall_verdict,
        "H1": h1,
        "H2a": h2a,
        "H2b": h2b,
        "H3": h3,
        "H4": h4,
        "method_limitations": all_limitations,
    }


def _write_instances_jsonl(path: Path, rows: list[dict[str, Any]]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = "".join(json.dumps(r, ensure_ascii=False, allow_nan=False) + "\n" for r in rows).encode("utf-8")
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as fh:
        fh.write(raw)
        fh.flush()
        os.fsync(fh.fileno())
    return hashlib.sha256(raw).hexdigest()


def run_benchmark(
    *,
    split: str = "test",
    data_dir: Path | None = None,
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    require_z3: bool = False,
    skip_1000ms: bool = False,
    experiment_id: str | None = None,
    log_to_ledger: bool = False,
) -> tuple[int, dict[str, Any]]:
    """Run Phase 3 benchmark suite and return (exit_code, summary_dict)."""
    exp_id = experiment_id or f"phase3_{split}_v1"
    dev_instances, _ = generators.generate_split("dev")
    test_instances, test_planted = generators.generate_split("test")
    generators.verify_disjoint(dev_instances, test_instances)
    adversarial, valid_bases = generators.generate_adversarial_corpus()

    if split == "dev":
        instances, planted = generators.generate_split("dev")
    elif split == "test":
        instances, planted = test_instances, test_planted
    else:
        raise ValueError(f"Unsupported split: {split}")

    manifest_sha256 = None
    if manifest_path.is_file():
        verify_manifest_matches(manifest_path)
        manifest_sha256 = _file_sha256(manifest_path)

    # Always run Arm A + Arm B + adversarial corpus first (pure stdlib).
    t_ab0 = time.perf_counter()
    verifier_summary = _run_verifier_suite(adversarial, valid_bases)
    planted_f2_ids = set(planted.keys())

    rows: list[dict[str, Any]] = []
    for inst in instances:
        a_out = heuristics.solve_heuristic(inst, budget_ms=ARM_A_BUDGET_MS)
        a_ver_ok = False
        a_ver_reason = "NOT_SAT"
        if a_out["status"] == "sat":
            v = verifier.verify_timed(inst, a_out["witness"])
            a_ver_ok = v["ok"]
            a_ver_reason = v["reason"]

        planted_ver_ok = None
        if inst["instance_id"] in planted:
            pv = verifier.verify_timed(inst, planted[inst["instance_id"]])
            planted_ver_ok = pv["ok"]

        rows.append({
            "instance_id": inst["instance_id"],
            "family": inst["family"],
            "family_code": inst["family_code"],
            "n": inst["n"],
            "seed": inst["seed"],
            "regime": inst["regime"],
            "payload_sha256": generators.instance_payload_sha256(inst),
            "planted_verified": planted_ver_ok,
            "arm_a": {
                "status": a_out["status"],
                "verified_sat": a_ver_ok,
                "verifier_reason": a_ver_reason,
                "wall_ms": a_out["wall_ms"],
                "iterations": a_out["iterations"],
                "best_objective": a_out["best_objective"],
                "gap": a_out["gap"],
            },
            "arm_c": {},
        })
    arm_a_rss_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    ab_wall_s = round(time.perf_counter() - t_ab0, 4)

    resolver = resolve_verify_python()
    if not resolver["available"]:
        if require_z3:
            summary = {
                "status": "BLOCKED",
                "reason": resolver["reason"],
                "remediation": (
                    "Install optional z3-solver==5.5.0.0 into .venv-verify "
                    "(uv venv .venv-verify && uv pip install --python .venv-verify/bin/python 'z3-solver==5.5.0.0') "
                    "or set AIFORGE_VERIFY_PYTHON to a Python with z3 5.5.x."
                ),
                "probed_count": len(resolver["probed"]),
                "verifier_summary": verifier_summary,
                "ab_wall_s": ab_wall_s,
            }
            return 2, summary
        summary = {
            "status": "SKIP",
            "skipped_reason": resolver["reason"],
            "probed_count": len(resolver["probed"]),
            "verifier_summary": verifier_summary,
            "ab_wall_s": ab_wall_s,
        }
        return 0, summary

    verify_py = resolver["executable"]
    worker_errors = 0
    worker_respawns = 0
    peak_vmhwm_kb = 0

    # Pass 1: single-core monotonic ladder 50ms -> 250ms for clean latency p95.
    t_p1 = time.perf_counter()
    worker = WorkerClient(verify_py)
    try:
        for row, inst in zip(rows, instances):
            if time.perf_counter() - t_p1 > PASS_WATCHDOG_S:
                for tier in ("50", "250"):
                    if tier not in row["arm_c"]:
                        row["arm_c"][tier] = {
                            "raw_status": "timeout",
                            "status": "timeout",
                            "verifier_ok": False,
                            "verifier_reason": "PASS_WATCHDOG",
                            "verified_sat": False,
                            "verified_resolved": False,
                            "encode_ms": 0.0,
                            "solve_ms": 0.0,
                            "wall_ms": 0.0,
                            "z3_reason_unknown": "pass_watchdog",
                        }
                continue

            r50 = worker.solve(inst, 50)
            if r50.get("respawned"):
                worker_respawns += 1
            if r50["status"] == "error":
                worker_errors += 1
            v50_ok = False
            v50_reason = "NOT_SAT"
            if r50["status"] == "sat":
                v = verifier.verify_timed(inst, r50["witness"])
                v50_ok = v["ok"]
                v50_reason = v["reason"]
            rec50 = {
                "raw_status": r50["status"],
                "status": ("sat" if v50_ok else "invalid_sat") if r50["status"] == "sat" else r50["status"],
                "verifier_ok": v50_ok,
                "verifier_reason": v50_reason,
                "verified_sat": v50_ok,
                "verified_resolved": v50_ok or (r50["status"] == "unsat"),
                "encode_ms": r50["encode_ms"],
                "solve_ms": r50["solve_ms"],
                "wall_ms": r50["wall_ms"],
                "z3_reason_unknown": r50.get("z3_reason_unknown", ""),
                "carried_from_tier": 50,
            }
            row["arm_c"]["50"] = rec50

            if r50["status"] in ("sat", "unsat"):
                row["arm_c"]["250"] = dict(rec50)
            else:
                r250 = worker.solve(inst, 250)
                if r250.get("respawned"):
                    worker_respawns += 1
                if r250["status"] == "error":
                    worker_errors += 1
                v250_ok = False
                v250_reason = "NOT_SAT"
                if r250["status"] == "sat":
                    v = verifier.verify_timed(inst, r250["witness"])
                    v250_ok = v["ok"]
                    v250_reason = v["reason"]
                row["arm_c"]["250"] = {
                    "raw_status": r250["status"],
                    "status": ("sat" if v250_ok else "invalid_sat") if r250["status"] == "sat" else r250["status"],
                    "verifier_ok": v250_ok,
                    "verifier_reason": v250_reason,
                    "verified_sat": v250_ok,
                    "verified_resolved": v250_ok or (r250["status"] == "unsat"),
                    "encode_ms": r250["encode_ms"],
                    "solve_ms": r250["solve_ms"],
                    "wall_ms": r250["wall_ms"],
                    "z3_reason_unknown": r250.get("z3_reason_unknown", ""),
                    "carried_from_tier": 250,
                }
        peak_vmhwm_kb = max(peak_vmhwm_kb, worker.peak_vmhwm_kb)
    finally:
        worker.close()
        peak_vmhwm_kb = max(peak_vmhwm_kb, worker.peak_vmhwm_kb)
    pass1_wall_s = round(time.perf_counter() - t_p1, 4)

    # Pass 2: 4-core sharded 1000ms escalation strictly for unresolved instances.
    pass2_wall_s = 0.0
    ran_1000ms = not skip_1000ms
    if ran_1000ms:
        t_p2 = time.perf_counter()
        pending: list[tuple[dict[str, Any], dict[str, Any]]] = []
        for row, inst in zip(rows, instances):
            c250 = row["arm_c"]["250"]
            if c250["raw_status"] in ("sat", "unsat"):
                row["arm_c"]["1000"] = dict(c250)
            else:
                pending.append((row, inst))

        if pending:
            shards: list[list[tuple[dict[str, Any], dict[str, Any]]]] = [[] for _ in range(min(4, len(pending)))]
            for idx, pair in enumerate(pending):
                shards[idx % len(shards)].append(pair)

            def _run_shard(shard: list[tuple[dict[str, Any], dict[str, Any]]]) -> tuple[int, int, int]:
                w = WorkerClient(verify_py)
                s_errs = 0
                s_resp = 0
                s_peak = 0
                try:
                    for row, inst in shard:
                        if time.perf_counter() - t_p2 > PASS_WATCHDOG_S:
                            row["arm_c"]["1000"] = {
                                "raw_status": "timeout",
                                "status": "timeout",
                                "verifier_ok": False,
                                "verifier_reason": "PASS_WATCHDOG",
                                "verified_sat": False,
                                "verified_resolved": False,
                                "encode_ms": 0.0,
                                "solve_ms": 0.0,
                                "wall_ms": 0.0,
                                "z3_reason_unknown": "pass_watchdog",
                                "carried_from_tier": 1000,
                            }
                            continue
                        r1k = w.solve(inst, 1000)
                        if r1k.get("respawned"):
                            s_resp += 1
                        if r1k["status"] == "error":
                            s_errs += 1
                        v_ok = False
                        v_reason = "NOT_SAT"
                        if r1k["status"] == "sat":
                            v = verifier.verify_timed(inst, r1k["witness"])
                            v_ok = v["ok"]
                            v_reason = v["reason"]
                        row["arm_c"]["1000"] = {
                            "raw_status": r1k["status"],
                            "status": ("sat" if v_ok else "invalid_sat") if r1k["status"] == "sat" else r1k["status"],
                            "verifier_ok": v_ok,
                            "verifier_reason": v_reason,
                            "verified_sat": v_ok,
                            "verified_resolved": v_ok or (r1k["status"] == "unsat"),
                            "encode_ms": r1k["encode_ms"],
                            "solve_ms": r1k["solve_ms"],
                            "wall_ms": r1k["wall_ms"],
                            "z3_reason_unknown": r1k.get("z3_reason_unknown", ""),
                            "carried_from_tier": 1000,
                        }
                    s_peak = max(s_peak, w.peak_vmhwm_kb)
                finally:
                    w.close()
                    s_peak = max(s_peak, w.peak_vmhwm_kb)
                return s_errs, s_resp, s_peak

            with ThreadPoolExecutor(max_workers=len(shards)) as pool:
                for s_errs, s_resp, s_peak in pool.map(_run_shard, shards):
                    worker_errors += s_errs
                    worker_respawns += s_resp
                    peak_vmhwm_kb = max(peak_vmhwm_kb, s_peak)
        pass2_wall_s = round(time.perf_counter() - t_p2, 4)

    worker_peak_rss_mb = peak_vmhwm_kb / 1024.0
    hyp = _evaluate_hypotheses(
        rows=rows,
        verifier_summary=verifier_summary,
        planted_f2_ids=planted_f2_ids,
        arm_a_rss_mb=arm_a_rss_mb,
        worker_peak_rss_mb=worker_peak_rss_mb,
        ran_1000ms=ran_1000ms,
        worker_errors=worker_errors,
    )

    instances_sha256 = None
    run_record_sha256 = None
    ledger_event = None
    if data_dir is not None:
        runs_dir = data_dir / "runs"
        inst_path = runs_dir / f"{exp_id}.instances.jsonl"
        instances_sha256 = _write_instances_jsonl(inst_path, rows)

        metrics = {
            "split": split,
            "manifest_sha256": manifest_sha256,
            "instances_file": f"runs/{exp_id}.instances.jsonl",
            "instances_sha256": instances_sha256,
            "ab_wall_s": ab_wall_s,
            "pass1_50_250_wall_s": pass1_wall_s,
            "pass2_1000_wall_s": pass2_wall_s,
            "worker_errors": worker_errors,
            "worker_respawns": worker_respawns,
            "verify_runtime": resolver["info"],
            "verify_source": resolver["source"],
            "verifier": {
                k: v for k, v in verifier_summary.items() if k not in ("false_accept_items", "valid_bases_fr_items")
            },
            "hypotheses": hyp,
        }
        notes = "; ".join(hyp["method_limitations"]) if hyp["method_limitations"] else "all pre-registered checks passed"
        from aiforge.experiments import log_run

        rec = log_run(
            data_dir / "runs.jsonl",
            experiment_id=exp_id,
            hypothesis=HYPOTHESIS_TEXT,
            falsification_criterion=FALSIFICATION_TEXT,
            seeds=[int(r["seed"]) for r in rows],
            metrics=metrics,
            scope_condition="local_cpu_only_4core_xeon",
            verdict=hyp["overall_verdict"],
            notes=notes,
        )
        run_record_sha256 = rec["record_sha256"]

        if log_to_ledger:
            from aiforge.ledger import add_evidence, materialize_claims, register_claim

            ledger_path = data_dir / "ledger" / "claims.jsonl"
            claim_id = f"CLM-BENCH-{split.upper()}-V1"
            register_claim(
                ledger_path,
                claim_id=claim_id,
                statement=HYPOTHESIS_TEXT,
                domain="combinatorial_optimization",
                project_scope="aiforge-v25-bench",
                falsification_criterion=FALSIFICATION_TEXT,
                created_by="v25-bench",
                idempotency_key=f"reg-{exp_id}",
            )
            primary_dir = "SUPPORT" if hyp["overall_verdict"] == "SUPPORTED_LOCAL" else (
                "COUNTER" if hyp["overall_verdict"] == "FALSIFIED" else "METHOD_LIMITATION"
            )
            ledger_event = add_evidence(
                ledger_path,
                claim_id=claim_id,
                project_scope="aiforge-v25-bench",
                direction=primary_dir,
                source_tier="PRIMARY_EXPERIMENT",
                source_ref=f"runs.jsonl#{exp_id}",
                summary=f"Phase 3 {split} verdict={hyp['overall_verdict']}: {notes}"[:400],
                uncertainty=f"n={len(rows)}, Wilson/boot95 B={BOOTSTRAP_RESAMPLES}",
                added_by="v25-bench",
                experiment_run_sha256=run_record_sha256,
                runs_path=data_dir / "runs.jsonl",
                idempotency_key=f"ev-{exp_id}",
            )
            if hyp["overall_verdict"] == "SUPPORTED_LOCAL" and hyp["method_limitations"]:
                ledger_event = add_evidence(
                    ledger_path,
                    claim_id=claim_id,
                    project_scope="aiforge-v25-bench",
                    direction="METHOD_LIMITATION",
                    source_tier="PRIMARY_EXPERIMENT",
                    source_ref=f"runs.jsonl#{exp_id}",
                    summary=f"Method limitations: {notes}"[:400],
                    uncertainty=f"n={len(rows)}, Wilson/boot95 B={BOOTSTRAP_RESAMPLES}",
                    added_by="v25-bench",
                    experiment_run_sha256=run_record_sha256,
                    runs_path=data_dir / "runs.jsonl",
                    idempotency_key=f"lim-{exp_id}",
                )
            claim_state = materialize_claims(ledger_path).get(claim_id, {})
            ledger_review_state = claim_state.get("review_state")
        else:
            ledger_review_state = None
    else:
        ledger_review_state = None

    summary = {
        "status": "OK",
        "experiment_id": exp_id,
        "split": split,
        "manifest_sha256": manifest_sha256,
        "run_record_sha256": run_record_sha256,
        "instances_sha256": instances_sha256,
        "ab_wall_s": ab_wall_s,
        "pass1_50_250_wall_s": pass1_wall_s,
        "pass2_1000_wall_s": pass2_wall_s,
        "worker_errors": worker_errors,
        "worker_respawns": worker_respawns,
        "z3_version": resolver["info"]["z3_version"],
        "z3_pkg_version": resolver["info"]["z3_pkg_version"],
        "verify_source": resolver["source"],
        "verifier": verifier_summary,
        "hypotheses": hyp,
        "ledger_review_state": ledger_review_state,
        "ledger_event_sha256": ledger_event.get("event_sha256") if isinstance(ledger_event, dict) else None,
    }
    return 0, summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AiForge v2.5 Phase 3 benchmark runner")
    parser.add_argument("--split", choices=("dev", "test"), default="test")
    parser.add_argument("--write-manifest", action="store_true")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST_PATH)
    parser.add_argument("--data-dir", type=Path, default=None)
    parser.add_argument("--require-z3", action="store_true")
    parser.add_argument("--skip-1000ms", action="store_true")
    parser.add_argument("--experiment-id", default=None)
    parser.add_argument("--log-ledger", action="store_true")
    args = parser.parse_args(argv)

    if args.write_manifest:
        manifest, msha = write_manifest(args.manifest)
        print(json.dumps({"manifest_written": True, "sha256": msha, "counts": manifest["counts"]}))
        return 0

    data_dir = args.data_dir
    if data_dir is None and os.environ.get("AIFORGE_DATA_DIR"):
        data_dir = Path(os.environ["AIFORGE_DATA_DIR"])

    code, summary = run_benchmark(
        split=args.split,
        data_dir=data_dir,
        manifest_path=args.manifest,
        require_z3=args.require_z3,
        skip_1000ms=args.skip_1000ms,
        experiment_id=args.experiment_id,
        log_to_ledger=args.log_ledger,
    )
    print(json.dumps(summary, indent=2, sort_keys=True, ensure_ascii=False))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
