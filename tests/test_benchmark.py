"""Unit and integration tests for the AiForge v2.5 Phase 3 benchmark suite.

Pure stdlib unittest; live Z3 worker tests are gated with skipUnless so core
clean-clone test runs stay green when optional z3-solver is absent.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest import mock

from benchmarks import generators, heuristics, runner, stats, verifier

REPO_ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = REPO_ROOT / "benchmarks" / "manifest_v1.json"
_Z3_INFO = runner.resolve_verify_python(REPO_ROOT)
_Z3_AVAILABLE = bool(_Z3_INFO["available"])


def _forbidden_host_prefixes() -> tuple[str, ...]:
    home_tok = "/" + "ho" + "me/"
    users_tok = "/" + "Us" + "ers/"
    media_tok = "/" + "me" + "dia/"
    opt_tok = "/" + "opt/py" + "env/"
    return (home_tok, users_tok, media_tok, opt_tok)


class TestGeneratorsAndManifest(unittest.TestCase):
    def test_splits_counts_and_disjointness(self) -> None:
        dev, dev_planted = generators.generate_split("dev")
        test, test_planted = generators.generate_split("test")
        self.assertEqual(len(dev), 30)
        self.assertEqual(len(test), 120)
        self.assertEqual(len(test_planted), 20)
        self.assertEqual(len(dev_planted), 5)
        generators.verify_disjoint(dev, test)

        # Deterministic regeneration produces identical SHA-256 digests.
        dev2, _ = generators.generate_split("dev")
        test2, _ = generators.generate_split("test")
        self.assertEqual(generators.sha256_obj(dev), generators.sha256_obj(dev2))
        self.assertEqual(generators.sha256_obj(test), generators.sha256_obj(test2))

        # Per-family count is exactly 40 in test (8 per cell across 5 sizes).
        for fam in generators.FAMILIES:
            self.assertEqual(sum(1 for i in test if i["family"] == fam), 40)

    def test_adversarial_corpus_strict_json(self) -> None:
        adv, valid_bases = generators.generate_adversarial_corpus()
        self.assertEqual(len(adv), 150)
        self.assertEqual(len(valid_bases), 150)
        for fam in generators.FAMILIES:
            self.assertEqual(sum(1 for e in adv if e["family"] == fam), 50)
        # Strict JSON serialization rejects NaN/Inf.
        raw = json.dumps(adv, sort_keys=True, allow_nan=False)
        self.assertGreater(len(raw), 1000)

    def test_manifest_matches_and_has_no_host_paths(self) -> None:
        self.assertTrue(MANIFEST_PATH.is_file(), "benchmarks/manifest_v1.json must be present")
        raw_text = MANIFEST_PATH.read_text(encoding="utf-8")
        for prefix in _forbidden_host_prefixes():
            self.assertNotIn(prefix, raw_text, f"Forbidden host path prefix found in manifest: {prefix}")
        stored = runner.verify_manifest_matches(MANIFEST_PATH, REPO_ROOT)
        self.assertEqual(stored["z3_version_pin"], "5.5.0.0")
        self.assertEqual(stored["counts"]["test"], 120)
        self.assertEqual(stored["counts"]["adversarial"], 150)


class TestVerifierAndHeuristics(unittest.TestCase):
    def test_verifier_zero_fa_zero_fr_and_negative_control(self) -> None:
        adv, valid_bases = generators.generate_adversarial_corpus()
        for entry in adv:
            cand = generators.materialize_candidate(entry["candidate_spec"])
            ok, reason = verifier.verify_candidate(entry["instance"], cand)
            self.assertFalse(ok, f"False accept on {entry['mutation_id']} ({reason})")

        for entry in valid_bases:
            ok, reason = verifier.verify_candidate(entry["instance"], entry["candidate"])
            self.assertTrue(ok, f"False reject on {entry['instance']['instance_id']}: {reason}")

        test, test_planted = generators.generate_split("test")
        for inst in test:
            if inst["instance_id"] in test_planted:
                ok, reason = verifier.verify_candidate(inst, test_planted[inst["instance_id"]])
                self.assertTrue(ok, f"False reject on planted {inst['instance_id']}: {reason}")

        neg_ctrl = verifier.run_negative_control_self_check(valid_bases)
        self.assertTrue(neg_ctrl["passed"], f"Negative control failed: {neg_ctrl}")

    def test_verifier_strict_type_rejections(self) -> None:
        f2_inst = {
            "family": "F2_coloring",
            "n": 3,
            "num_colors": 3,
            "edges": [[0, 1], [1, 2]],
        }
        self.assertTrue(verifier.verify_candidate(f2_inst, {"colors": [0, 1, 2]})[0])
        self.assertFalse(verifier.verify_candidate(f2_inst, {"colors": [False, True, 2]})[0])
        self.assertFalse(verifier.verify_candidate(f2_inst, {"colors": [0.0, 1, 2]})[0])
        self.assertFalse(verifier.verify_candidate(f2_inst, {"colors": [float("nan"), 1, 2]})[0])
        self.assertFalse(verifier.verify_candidate(f2_inst, {"colors": [0, 1, 2], "extra": 1})[0])

    def test_heuristic_sat_witnesses_pass_verifier(self) -> None:
        dev, _ = generators.generate_split("dev")
        small = [inst for inst in dev if inst["n"] <= 25]
        for inst in small:
            out = heuristics.solve_heuristic(inst, budget_ms=25.0)
            self.assertIn(out["status"], ("sat", "unknown"))
            if out["status"] == "sat":
                ok, reason = verifier.verify_candidate(inst, out["witness"])
                self.assertTrue(ok, f"Arm A witness rejected on {inst['instance_id']}: {reason}")


class TestStats(unittest.TestCase):
    def test_wilson_ci_reference_values(self) -> None:
        ci_120_zero = stats.wilson_ci(0, 120)
        self.assertAlmostEqual(ci_120_zero["high"], 0.031019, places=5)
        ci_150_zero = stats.wilson_ci(0, 150)
        self.assertLessEqual(ci_150_zero["high"], 0.025)
        ci_20_half = stats.wilson_ci(10, 20)
        self.assertAlmostEqual(ci_20_half["low"], 0.299298, places=4)
        self.assertAlmostEqual(ci_20_half["high"], 0.700702, places=4)
        ci_120_half = stats.wilson_ci(60, 120)
        self.assertAlmostEqual(ci_120_half["half_width"], 0.088061, places=4)

    def test_mcnemar_exact(self) -> None:
        self.assertEqual(stats.mcnemar_exact(0, 0)["p_value"], 1.0)
        self.assertAlmostEqual(stats.mcnemar_exact(0, 10)["p_value"], 2.0 / 1024.0, places=9)
        self.assertEqual(stats.mcnemar_exact(3, 9)["p_value"], stats.mcnemar_exact(9, 3)["p_value"])
        self.assertEqual(stats.mcnemar_exact(5, 5)["p_value"], 1.0)

    def test_bootstrap_and_percentile(self) -> None:
        self.assertAlmostEqual(stats.percentile([1.0, 3.0, 5.0], 0.5), 3.0)
        self.assertAlmostEqual(stats.percentile([1.0, 3.0], 0.25), 1.5)
        strata = {
            "F1:10": [(0.0, 1.0), (0.0, 1.0), (1.0, 1.0)],
            "F2:10": [(0.0, 1.0), (1.0, 0.0), (0.0, 0.0)],
        }
        r1 = stats.stratified_paired_bootstrap(strata, statistic="mean_diff", num_resamples=500, seed=42)
        r2 = stats.stratified_paired_bootstrap(strata, statistic="mean_diff", num_resamples=500, seed=42)
        self.assertEqual(r1, r2)
        self.assertLessEqual(r1["low"], r1["point"])
        self.assertLessEqual(r1["point"], r1["high"])

        ratio_strata = {"F1": [(2.0, 20.0), (1.0, 10.0)], "F2": [(5.0, 30.0)]}
        rr = stats.stratified_paired_bootstrap(ratio_strata, statistic="median_ratio", num_resamples=500, seed=7)
        self.assertGreaterEqual(rr["point"], 6.0)


class TestResolverMissingZ3(unittest.TestCase):
    def test_missing_z3_skip_and_blocked(self) -> None:
        missing_path = "/nonexistent_aiforge_verify_python"
        with mock.patch.dict(os.environ, {"AIFORGE_VERIFY_PYTHON": missing_path}, clear=False):
            code_skip, res_skip = runner.run_benchmark(split="dev", require_z3=False, manifest_path=MANIFEST_PATH)
            self.assertEqual(code_skip, 0)
            self.assertEqual(res_skip["status"], "SKIP")
            self.assertEqual(res_skip["skipped_reason"], "explicit_env_invalid_path")

            code_blk, res_blk = runner.run_benchmark(split="dev", require_z3=True, manifest_path=MANIFEST_PATH)
            self.assertEqual(code_blk, 2)
            self.assertEqual(res_blk["status"], "BLOCKED")

    def test_explicit_env_wrong_version_fails_fast_without_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            fake = Path(tmpdir) / "fake_py"
            fake.write_text(
                "#!/bin/sh\n"
                "echo '{\"executable\":\"fake\",\"realpath\":\"fake\",\"z3_version\":\"4.12.0\",\"z3_pkg_version\":\"4.12.0.0\",\"z3_file\":\"fake\"}'\n",
                encoding="utf-8",
            )
            fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
            with mock.patch.dict(os.environ, {"AIFORGE_VERIFY_PYTHON": str(fake)}, clear=False):
                resolved = runner.resolve_verify_python(REPO_ROOT)
                self.assertFalse(resolved["available"])
                self.assertEqual(resolved["source"], "AIFORGE_VERIFY_PYTHON")
                self.assertEqual(resolved["reason"], "explicit_env_probe_failed")


@unittest.skipUnless(_Z3_AVAILABLE, "optional z3-solver 5.5.x not available")
class TestArmCLiveWorker(unittest.TestCase):
    def test_worker_solves_small_instances_and_passes_verifier(self) -> None:
        dev, _ = generators.generate_split("dev")
        small = [inst for inst in dev if inst["n"] == 10]
        worker = runner.WorkerClient(_Z3_INFO["executable"])
        try:
            for inst in small:
                out = worker.solve(inst, 250)
                self.assertTrue(out["ok"], f"Worker error on {inst['instance_id']}: {out}")
                self.assertIn(out["status"], ("sat", "unsat", "unknown"))
                self.assertGreaterEqual(out["encode_ms"], 0.0)
                self.assertGreaterEqual(out["solve_ms"], 0.0)
                self.assertGreater(out["vmhwm_kb"], 0)
                if out["status"] == "sat":
                    ok, reason = verifier.verify_candidate(inst, out["witness"])
                    self.assertTrue(ok, f"H4 VIOLATION on {inst['instance_id']}: {reason}")
        finally:
            worker.close()


if __name__ == "__main__":
    unittest.main()
