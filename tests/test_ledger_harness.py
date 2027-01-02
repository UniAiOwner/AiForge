"""Unit tests for pure-stdlib Claim-Evidence Ledger v0.2 and Experiment Harness."""

from __future__ import annotations

import ast
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import UTC, datetime, timedelta
from pathlib import Path

from aiforge import experiments, harness, ledger
from aiforge.contracts import AiForgeError, ErrorCode
from aiforge.evidence import sha256_text

REPO_ROOT = Path(__file__).resolve().parents[1]


def _make_verified_receipt(
    claim_rec: dict,
    *,
    target_status: str,
    decision: str = "APPROVE",
    nonce: str = "0123456789abcdef0123456789abcdef",
    decision_id: str = "dec-001",
    committer_login: str = "human-reviewer",
    expires_delta_hours: int = 24,
    ack_ids: list[str] | None = None,
    verified_origin_main: bool = True,
    target_action: str | None = None,
) -> dict:
    rcpt = {
        "verified_origin_main": verified_origin_main,
        "verification_class": "github_receipt_single_account",
        "decision_id": decision_id,
        "decision": decision,
        "target_status": target_status,
        "claim_id": claim_rec["claim_id"],
        "project_scope": claim_rec["project_scope"],
        "subject_sha256": ledger.claim_subject_sha256(claim_rec),
        "acknowledge_counter_event_ids": (
            list(claim_rec["unacknowledged_counter_event_ids"]) if ack_ids is None else list(ack_ids)
        ),
        "nonce": nonce,
        "committer_login": committer_login,
        "expires_at_utc": (datetime.now(UTC) + timedelta(hours=expires_delta_hours)).isoformat(),
        "rationale": f"Verified transition to {target_status}",
    }
    if target_action is not None:
        rcpt["target_action"] = target_action
    return rcpt


class TestLedgerAndHarness(unittest.TestCase):
    def test_pure_stdlib_and_orthogonal_review_state_constants(self) -> None:
        stdlib = set(sys.stdlib_module_names)
        for name in ("ledger.py", "harness.py"):
            tree = ast.parse((REPO_ROOT / "src" / "aiforge" / name).read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        root = alias.name.split(".")[0]
                        self.assertTrue(root in stdlib or root == "aiforge", msg=f"{name}: {root}")
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    root = node.module.split(".")[0]
                    self.assertTrue(root in stdlib or root == "aiforge", msg=f"{name}: {root}")
        self.assertNotIn("PENDING_HUMAN_REVIEW", ledger.CLAIM_STATUSES)
        self.assertEqual(
            ledger.REVIEW_STATES,
            ("DRAFT", "PENDING_HUMAN_REVIEW", "HUMAN_APPROVED", "HUMAN_REJECTED"),
        )

    def test_registration_idempotency_receipt_gates_and_maturity_lifecycle(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            lp = Path(td) / "claims.jsonl"
            rp = Path(td) / "runs.jsonl"

            # Cannot register directly as VALIDATED/ESTABLISHED.
            with self.assertRaises(AiForgeError) as ctx_init:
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
            self.assertEqual(ctx_init.exception.code, ErrorCode.INVALID_ARGUMENT)

            reg = ledger.register_claim(
                lp,
                claim_id="c-1",
                statement="FTS5 Hinglish normalizer improves recall@1 over raw token match",
                domain="retrieval",
                project_scope="aiforge",
                falsification_criterion="Mean MRR < 0.9 on synthetic benchmark",
                created_by="alice",
                idempotency_key="reg-c1",
                request_id="req-1",
            )
            self.assertEqual(reg["schema_version"], ledger.SCHEMA_VERSION)
            self.assertEqual(reg["review_state"], "DRAFT")
            self.assertFalse(reg["idempotent_replay"])

            # AF-03 idempotent replay (different request_id OK).
            reg_replay = ledger.register_claim(
                lp,
                claim_id="c-1",
                statement="FTS5 Hinglish normalizer improves recall@1 over raw token match",
                domain="retrieval",
                project_scope="aiforge",
                falsification_criterion="Mean MRR < 0.9 on synthetic benchmark",
                created_by="alice",
                idempotency_key="reg-c1",
                request_id="req-2",
            )
            self.assertTrue(reg_replay["idempotent_replay"])
            self.assertEqual(reg_replay["event_sha256"], reg["event_sha256"])

            # AF-03 mismatch rejected.
            with self.assertRaises(AiForgeError) as ctx_mismatch:
                ledger.register_claim(
                    lp,
                    claim_id="c-1",
                    statement="Altered statement",
                    domain="retrieval",
                    project_scope="aiforge",
                    falsification_criterion="Mean MRR < 0.9 on synthetic benchmark",
                    created_by="alice",
                    idempotency_key="reg-c1",
                )
            self.assertEqual(ctx_mismatch.exception.code, ErrorCode.DUPLICATE_REQUEST_MISMATCH)

            # Duplicate claim_id with different key rejected.
            with self.assertRaises(AiForgeError):
                ledger.register_claim(
                    lp,
                    claim_id="c-1",
                    statement="Duplicate",
                    domain="retrieval",
                    project_scope="aiforge",
                    falsification_criterion="None",
                    created_by="alice",
                )

            # Run real experiment linked to c-1 -> forces PENDING_HUMAN_REVIEW.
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
            self.assertEqual(res["evidence"]["review_state"], "PENDING_HUMAN_REVIEW")

            # Missing receipt blocked (even though PRIMARY_EXPERIMENT exists).
            with self.assertRaises(AiForgeError) as ctx_no_rcpt:
                ledger.transition_status(
                    lp, claim_id="c-1", new_status="VALIDATED", rationale="No receipt"
                )
            self.assertEqual(ctx_no_rcpt.exception.code, ErrorCode.POLICY_DENIED)
            self.assertEqual(ctx_no_rcpt.exception.reason, "HUMAN_APPROVAL_REQUIRED")

            # Attach COUNTER evidence -> blocks transition unless receipt matches exact event_id.
            ctr_ev = ledger.add_evidence(
                lp,
                claim_id="c-1",
                direction="COUNTER",
                source_tier="CODE_REPO",
                source_ref="issue:local-1",
                summary="Failed on edge typo case",
                uncertainty="untested distribution",
                added_by="carol",
            )
            rec = ledger.materialize_claims(lp)["c-1"]
            self.assertEqual(rec["unacknowledged_counter_event_ids"], [ctr_ev["event_id"]])

            # Missing counter ack rejected.
            with self.assertRaises(AiForgeError) as ctx_ctr:
                ledger.transition_status(
                    lp,
                    claim_id="c-1",
                    new_status="VALIDATED",
                    rationale="Ignoring counter",
                    approval_receipt=_make_verified_receipt(rec, target_status="VALIDATED", ack_ids=[]),
                )
            self.assertEqual(ctx_ctr.exception.code, ErrorCode.EVIDENCE_INSUFFICIENT)
            self.assertEqual(ctx_ctr.exception.reason, "UNACKNOWLEDGED_COUNTER")

            # Forged verified_origin_main=False and expired receipt rejected.
            with self.assertRaises(AiForgeError) as ctx_forge:
                ledger.transition_status(
                    lp,
                    claim_id="c-1",
                    new_status="VALIDATED",
                    rationale="Forged",
                    approval_receipt=_make_verified_receipt(
                        rec, target_status="VALIDATED", verified_origin_main=False
                    ),
                )
            self.assertEqual(ctx_forge.exception.reason, "INVALID_APPROVAL_RECEIPT")

            with self.assertRaises(AiForgeError) as ctx_exp:
                ledger.transition_status(
                    lp,
                    claim_id="c-1",
                    new_status="VALIDATED",
                    rationale="Expired",
                    approval_receipt=_make_verified_receipt(
                        rec, target_status="VALIDATED", expires_delta_hours=-1
                    ),
                )
            self.assertEqual(ctx_exp.exception.reason, "INVALID_APPROVAL_RECEIPT")

            # Valid receipt advances VALIDATED and clears exact counter event ID.
            valid_rcpt = _make_verified_receipt(
                rec, target_status="VALIDATED", nonce="11111111111111111111111111111111"
            )
            ledger.transition_status(
                lp,
                claim_id="c-1",
                new_status="VALIDATED",
                rationale="Counter scoped to out-of-domain typos; primary suite passes",
                approval_receipt=valid_rcpt,
            )
            rec = ledger.materialize_claims(lp)["c-1"]
            self.assertEqual(rec["status"], "VALIDATED")
            self.assertEqual(rec["review_state"], "HUMAN_APPROVED")
            self.assertEqual(rec["unacknowledged_counters"], 0)
            self.assertIn("11111111111111111111111111111111", ledger.used_nonces(lp))

            # Replay of used nonce rejected.
            with self.assertRaises(AiForgeError) as ctx_nonce:
                ledger.transition_status(
                    lp,
                    claim_id="c-1",
                    new_status="EXPERIMENTAL",
                    rationale="Nonce reuse",
                    approval_receipt=_make_verified_receipt(
                        rec, target_status="EXPERIMENTAL", nonce="11111111111111111111111111111111"
                    ),
                )
            self.assertEqual(ctx_nonce.exception.reason, "INVALID_APPROVAL_RECEIPT")

            # Independent REPRODUCTION backed by verified receipt -> resets PENDING_HUMAN_REVIEW until promoted.
            repro_rcpt = _make_verified_receipt(
                rec,
                target_status="REPRODUCED",
                target_action="REPRODUCTION",
                nonce="22222222222222222222222222222222",
            )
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
                approval_receipt=repro_rcpt,
            )
            rec = ledger.materialize_claims(lp)["c-1"]
            self.assertEqual(rec["review_state"], "PENDING_HUMAN_REVIEW")
            ledger.transition_status(
                lp,
                claim_id="c-1",
                new_status="REPRODUCED",
                rationale="Independent match",
                approval_receipt=_make_verified_receipt(
                    rec, target_status="REPRODUCED", nonce="33333333333333333333333333333333"
                ),
            )
            rec = ledger.materialize_claims(lp)["c-1"]
            self.assertEqual(rec["status"], "REPRODUCED")

            # ESTABLISHED requires >=2 distinct peer-reviewed or independent reproduction sources.
            with self.assertRaises(AiForgeError) as ctx_est:
                ledger.transition_status(
                    lp,
                    claim_id="c-1",
                    new_status="ESTABLISHED",
                    rationale="Only 1 source",
                    approval_receipt=_make_verified_receipt(
                        rec, target_status="ESTABLISHED", nonce="44444444444444444444444444444444"
                    ),
                )
            self.assertEqual(ctx_est.exception.code, ErrorCode.EVIDENCE_INSUFFICIENT)

            ledger.add_evidence(
                lp,
                claim_id="c-1",
                direction="SUPPORT",
                source_tier="PEER_REVIEWED_PAPER",
                source_ref="doi:10.0000/example-peer-review",
                summary="Second independent peer-reviewed source",
                uncertainty="benchmark scope differs",
                added_by="carol",
                artifact_sha256=sha256_text("peer-reviewed-pdf-bytes"),
            )
            rec = ledger.materialize_claims(lp)["c-1"]
            ledger.transition_status(
                lp,
                claim_id="c-1",
                new_status="ESTABLISHED",
                rationale="Two independent sources",
                approval_receipt=_make_verified_receipt(
                    rec, target_status="ESTABLISHED", nonce="55555555555555555555555555555555"
                ),
            )

            claims = ledger.materialize_claims(lp)
            self.assertEqual(claims["c-1"]["status"], "ESTABLISHED")
            self.assertEqual(claims["c-1"]["review_state"], "HUMAN_APPROVED")
            self.assertEqual(claims["c-1"]["unacknowledged_counters"], 0)
            self.assertEqual(len(claims["c-1"]["evidence"]), 4)
            self.assertEqual(len(claims["c-1"]["history"]), 4)

            # Tamper detection on ledger chain.
            original = lp.read_text(encoding="utf-8")
            lp.write_text(original.replace("Independent match", "Tampered rationale"), encoding="utf-8")
            with self.assertRaises(ValueError):
                ledger.load_events(lp)

            # CLI verify/list/show on clean copy.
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
            self.assertIn("HUMAN_APPROVED", lines[1])

    def test_harness_falsified_rejection_gate_and_legacy_v01_read(self) -> None:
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

            # REJECTED without runs_path or receipt is blocked.
            with self.assertRaises(AiForgeError) as ctx_blk:
                ledger.transition_status(
                    lp, claim_id="c-fail", new_status="REJECTED", rationale="No proof passed"
                )
            self.assertEqual(ctx_blk.exception.code, ErrorCode.POLICY_DENIED)

            # REJECTED backed by verified FALSIFIED PRIMARY_EXPERIMENT in runs_path succeeds (review_state stays PENDING_HUMAN_REVIEW).
            ledger.transition_status(
                lp,
                claim_id="c-fail",
                new_status="REJECTED",
                rationale="Threshold missed",
                runs_path=rp,
            )
            failed_rec = ledger.materialize_claims(lp)["c-fail"]
            self.assertEqual(failed_rec["status"], "REJECTED")
            self.assertEqual(failed_rec["review_state"], "PENDING_HUMAN_REVIEW")

            # Human REJECT receipt transitions review_state to HUMAN_REJECTED.
            ledger.register_claim(
                lp,
                claim_id="c-hrej",
                statement="Unviable approach",
                domain="perf",
                project_scope="aiforge",
                falsification_criterion="Human review rejects",
                created_by="alice",
            )
            hrec = ledger.materialize_claims(lp)["c-hrej"]
            ledger.transition_status(
                lp,
                claim_id="c-hrej",
                new_status="REJECTED",
                rationale="Rejected by human",
                approval_receipt=_make_verified_receipt(
                    hrec,
                    target_status="REJECTED",
                    decision="REJECT",
                    nonce="66666666666666666666666666666666",
                ),
            )
            self.assertEqual(ledger.materialize_claims(lp)["c-hrej"]["review_state"], "HUMAN_REJECTED")

            # Trial exception recorded honestly as ERROR + METHOD_LIMITATION.
            def _boom(seed: int) -> float:
                if seed == 2:
                    raise RuntimeError("simulated crash")
                return 1.0

            res_err = harness.run_experiment(spec_low, _boom, runs_path=rp, ledger_path=lp)
            self.assertEqual(res_err["run"]["verdict"], "ERROR")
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
            self.assertEqual(len(experiments.read_runs(rp)), 3)

            # Verify legacy aiforge-ledger/0.1 file still deserializes cleanly.
            legacy_lp = Path(td) / "legacy_claims.jsonl"
            ev = {
                "schema_version": "aiforge-ledger/0.1",
                "event_id": "ev-000001",
                "recorded_at_utc": "2026-12-01T00:00:00+00:00",
                "git_sha": "UNCOMMITTED",
                "prev_hash": experiments.GENESIS_HASH,
                "event_type": "CLAIM_REGISTERED",
                "claim_id": "c-old",
                "statement": "Legacy claim",
                "domain": "core",
                "project_scope": "aiforge",
                "falsification_criterion": "Fails if lost",
                "created_by": "alice",
                "initial_status": "PROPOSED",
            }
            ev["event_sha256"] = experiments._legacy_canonical_sha256(ev)
            legacy_lp.write_text(json.dumps(ev) + "\n", encoding="utf-8")
            self.assertEqual(ledger.materialize_claims(legacy_lp)["c-old"]["review_state"], "DRAFT")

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
