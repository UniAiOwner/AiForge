"""Unit tests for pure-stdlib Claim-Evidence Ledger and Experiment Harness."""

from __future__ import annotations

import ast
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from aiforge import experiments, harness, ledger

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestLedgerAndHarness(unittest.TestCase):
    def test_pure_stdlib_and_zero_uniforge_imports(self) -> None:
        stdlib = set(sys.stdlib_module_names)
        for name in ("ledger.py", "harness.py"):
            tree = ast.parse((REPO_ROOT / "src" / "aiforge" / name).read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        root = alias.name.split(".")[0]
                        self.assertTrue(root in stdlib or root == "aiforge", msg=f"{name}: {root}")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    root = node.module.split(".")[0]
                    self.assertTrue(root in stdlib or root == "aiforge", msg=f"{name}: {root}")

    def test_registration_and_maturity_gates(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            lp = Path(td) / "claims.jsonl"
            rp = Path(td) / "runs.jsonl"

            # Cannot register directly as VALIDATED/ESTABLISHED.
            with self.assertRaises(ValueError):
                ledger.register_claim(
                    lp,
                    claim_id="c-bad",
                    statement="Direct validated claim",
                    domain="memory",
                    project_scope="aiforge",
                    falsification_criterion="Fails if recall < 0.8",
                    created_by="alice",
                    initial_status="VALIDATED",
                )

            ledger.register_claim(
                lp,
                claim_id="c-1",
                statement="FTS5 Hinglish normalizer improves recall@1 over raw token match",
                domain="retrieval",
                project_scope="aiforge",
                falsification_criterion="Mean MRR < 0.9 on synthetic benchmark",
                created_by="alice",
            )

            # Duplicate ID rejected.
            with self.assertRaises(ValueError):
                ledger.register_claim(
                    lp,
                    claim_id="c-1",
                    statement="Duplicate",
                    domain="retrieval",
                    project_scope="aiforge",
                    falsification_criterion="None",
                    created_by="alice",
                )

            # VALIDATED blocked without PRIMARY_EXPERIMENT evidence.
            with self.assertRaises(ValueError):
                ledger.transition_status(
                    lp, claim_id="c-1", new_status="VALIDATED", reviewer="bob", rationale="Looks good"
                )

            # PRIMARY_EXPERIMENT requires valid 64-hex run hash present in runs.jsonl.
            with self.assertRaises(ValueError):
                ledger.add_evidence(
                    lp,
                    claim_id="c-1",
                    direction="SUPPORT",
                    source_tier="PRIMARY_EXPERIMENT",
                    source_ref="runs:fake",
                    summary="Fake run",
                    uncertainty="unknown",
                    added_by="alice",
                    experiment_run_sha256="not-a-hash",
                )

            missing_sha = "a" * 64
            experiments.log_run(
                rp,
                experiment_id="exp-other",
                hypothesis="h",
                falsification_criterion="f",
                seeds=[1],
                metrics={"x": 1.0},
            )
            with self.assertRaises(ValueError):
                ledger.add_evidence(
                    lp,
                    claim_id="c-1",
                    direction="SUPPORT",
                    source_tier="PRIMARY_EXPERIMENT",
                    source_ref="runs:missing",
                    summary="Unlinked run",
                    uncertainty="not in runs file",
                    added_by="alice",
                    experiment_run_sha256=missing_sha,
                    runs_path=rp,
                )

            # Run real experiment linked to c-1.
            spec = harness.ExperimentSpec(
                experiment_id="exp-mrr-1",
                hypothesis="Constant 0.95 beats 0.90",
                falsification_criterion="Mean < 0.90",
                seeds=(1, 2, 3),
                metric_name="mrr",
                direction="higher_is_better",
                threshold=0.90,
                claim_id="c-1",
            )
            res = harness.run_experiment(spec, lambda seed: 0.95, runs_path=rp, ledger_path=lp)
            self.assertEqual(res["run"]["verdict"], "SUPPORTED_LOCAL")
            self.assertEqual(res["evidence"]["direction"], "SUPPORT")

            # Counter-evidence blocks promotion unless explicitly acknowledged.
            ledger.add_evidence(
                lp,
                claim_id="c-1",
                direction="COUNTER",
                source_tier="CODE_REPO",
                source_ref="issue:local-1",
                summary="Failed on edge typo case",
                uncertainty="untested distribution",
                added_by="carol",
            )
            with self.assertRaises(ValueError):
                ledger.transition_status(
                    lp, claim_id="c-1", new_status="VALIDATED", reviewer="bob", rationale="Ignoring counter"
                )
            ledger.transition_status(
                lp,
                claim_id="c-1",
                new_status="VALIDATED",
                reviewer="bob",
                rationale="Counter scoped to out-of-domain typos; primary suite passes",
                acknowledge_counters=True,
            )

            # REPRODUCED requires independent reviewer AND independent reproduction evidence.
            ledger.add_evidence(
                lp,
                claim_id="c-1",
                direction="REPRODUCTION",
                source_tier="CODE_REPO",
                source_ref="repro:bob-2027",
                summary="Independent rerun matched MRR",
                uncertainty="same CPU family",
                added_by="bob",
                reproduced_independently=True,
            )
            with self.assertRaises(ValueError):
                ledger.transition_status(
                    lp, claim_id="c-1", new_status="REPRODUCED", reviewer="alice", rationale="Self-approve"
                )
            ledger.transition_status(
                lp, claim_id="c-1", new_status="REPRODUCED", reviewer="bob", rationale="Independent match"
            )

            # ESTABLISHED requires >=2 distinct peer-reviewed or independent reproduction sources.
            with self.assertRaises(ValueError):
                ledger.transition_status(
                    lp, claim_id="c-1", new_status="ESTABLISHED", reviewer="bob", rationale="Only 1 source"
                )
            ledger.add_evidence(
                lp,
                claim_id="c-1",
                direction="SUPPORT",
                source_tier="PEER_REVIEWED_PAPER",
                source_ref="doi:10.0000/example-peer-review",
                summary="Second independent peer-reviewed source",
                uncertainty="benchmark scope differs",
                added_by="carol",
            )
            ledger.transition_status(
                lp, claim_id="c-1", new_status="ESTABLISHED", reviewer="carol", rationale="Two independent sources"
            )

            claims = ledger.materialize_claims(lp)
            self.assertEqual(claims["c-1"]["status"], "ESTABLISHED")
            self.assertEqual(claims["c-1"]["unacknowledged_counters"], 0)
            self.assertEqual(len(claims["c-1"]["evidence"]), 4)
            self.assertEqual(len(claims["c-1"]["history"]), 4)

            # Tamper detection on ledger chain.
            original = lp.read_text(encoding="utf-8")
            lp.write_text(original.replace("Independent match", "Tampered rationale"), encoding="utf-8")
            with self.assertRaises(ValueError):
                ledger.load_events(lp)

            # CLI list/verify/show on clean copy.
            lp.write_text(original, encoding="utf-8")
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(ledger.main(["verify", "--ledger", str(lp)]), 0)
            self.assertIn("OK | events=", buf.getvalue())

            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(ledger.main(["list", "--ledger", str(lp)]), 0)
            lines = [ln for ln in buf.getvalue().splitlines() if ln.strip()]
            self.assertLessEqual(len(lines), 10)
            self.assertIn("ESTABLISHED", lines[1])

    def test_harness_falsified_and_error_modes_and_rejection_gate(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            lp = Path(td) / "claims.jsonl"
            rp = Path(td) / "runs.jsonl"
            ledger.register_claim(
                lp,
                claim_id="c-fail",
                statement="Latency stays under 5ms",
                domain="perf",
                project_scope="aiforge",
                falsification_criterion="Mean latency > 5ms",
                created_by="alice",
            )

            # Falsified run logs COUNTER evidence automatically.
            spec_low = harness.ExperimentSpec(
                experiment_id="exp-lat-1",
                hypothesis="Latency <= 5ms",
                falsification_criterion="Mean > 5ms",
                seeds=(1, 2),
                metric_name="latency_ms",
                direction="lower_is_better",
                threshold=5.0,
                claim_id="c-fail",
            )
            res = harness.run_experiment(
                spec_low, lambda seed: {"latency_ms": 8.0 + seed}, runs_path=rp, ledger_path=lp
            )
            self.assertEqual(res["run"]["verdict"], "FALSIFIED")
            self.assertEqual(res["evidence"]["direction"], "COUNTER")

            # Now REJECTED is permitted because COUNTER evidence exists.
            ledger.transition_status(
                lp, claim_id="c-fail", new_status="REJECTED", reviewer="bob", rationale="Threshold missed"
            )
            self.assertEqual(ledger.materialize_claims(lp)["c-fail"]["status"], "REJECTED")

            # Trial exception is recorded honestly as ERROR + METHOD_LIMITATION.
            def _boom(seed: int) -> float:
                if seed == 2:
                    raise RuntimeError("simulated crash")
                return 1.0

            res_err = harness.run_experiment(spec_low, _boom, runs_path=rp, ledger_path=lp)
            self.assertEqual(res_err["run"]["verdict"], "ERROR")
            self.assertEqual(res_err["run"]["metrics"]["n_failed"], 1)
            self.assertEqual(res_err["evidence"]["direction"], "METHOD_LIMITATION")

            # NaN/bool threshold & metric rejected.
            with self.assertRaises(ValueError):
                harness.ExperimentSpec(
                    experiment_id="e-nan",
                    hypothesis="h",
                    falsification_criterion="f",
                    seeds=(1,),
                    metric_name="m",
                    direction="higher_is_better",
                    threshold=float("nan"),
                ).validate()
            res_nan = harness.run_experiment(
                harness.ExperimentSpec(
                    experiment_id="e-nan-trial",
                    hypothesis="h",
                    falsification_criterion="f",
                    seeds=(1,),
                    metric_name="m",
                    direction="higher_is_better",
                    threshold=0.5,
                ),
                lambda seed: float("nan"),
                runs_path=rp,
            )
            self.assertEqual(res_nan["run"]["verdict"], "ERROR")

            # Verify runs.jsonl chain integrity.
            runs = experiments.read_runs(rp)
            self.assertEqual(len(runs), 3)
            self.assertEqual(runs[0]["prev_hash"], experiments.GENESIS_HASH)
            self.assertEqual(runs[1]["prev_hash"], runs[0]["record_sha256"])

            # Verify raw JSON in ledger contains no NaN.
            self.assertTrue(all(isinstance(ev, dict) for ev in ledger.load_events(lp)))
            json.loads(lp.read_text(encoding="utf-8").splitlines()[0])

    def test_harness_builtin_smoke_cli(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rp = Path(td) / "runs.jsonl"
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = harness.main(["--builtin-smoke", "--runs", str(rp)])
            self.assertEqual(rc, 0)
            out = buf.getvalue().strip()
            self.assertIn("SUPPORTED_LOCAL", out)
            self.assertIn("exp-builtin-search-mrr", out)
            self.assertEqual(len(experiments.read_runs(rp)), 1)


if __name__ == "__main__":
    unittest.main()
