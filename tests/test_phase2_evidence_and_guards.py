"""Phase 2 ported tests: Evidence enums, trust-tier/service guards, path confinement, and redaction."""

from __future__ import annotations

import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from aiforge import config, contracts, evidence, experiments, ledger


class TestEvidenceAndGuards(unittest.TestCase):
    def test_evidence_module_enums_and_no_legacy_wrapper(self) -> None:
        self.assertFalse(hasattr(evidence, "wrap_untrusted_excerpt"))
        self.assertEqual(evidence.TrustTier.FORMAL_PROOF_SCOPED.value, "formal_proof_scoped")
        self.assertEqual(evidence.ClaimConclusion.MIXED.value, "mixed")
        self.assertEqual(evidence.LinkStance.REFUTES.value, "refutes")
        self.assertEqual(len(evidence.sha256_text("verify-me")), 64)

    def test_trust_tier_and_primary_experiment_guards(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            lp = Path(td) / "ledger" / "claims.jsonl"
            rp = Path(td) / "runs.jsonl"
            ledger.register_claim(
                lp,
                claim_id="c-guard",
                statement="Hybrid symbolic verification improves soundness.",
                domain="verification",
                project_scope="proj-a",
                falsification_criterion="Any unsound model accepted",
                created_by="alice",
            )

            # External sources cannot self-assert verified/formal/test trust levels.
            for bad_tier in ("test_evidence", "formal_proof_scoped", "independently_verified"):
                with self.assertRaises(AiForge_exc := contracts.AiForgeError) as ctx:
                    ledger.add_evidence(
                        lp,
                        claim_id="c-guard",
                        direction="SUPPORT",
                        source_tier="PREPRINT",
                        source_ref="https://example.org/papers/verification-gap",
                        summary="Self-asserted trust tier",
                        uncertainty="unverified",
                        added_by="alice",
                        trust_level=bad_tier,
                    )
                self.assertIsInstance(ctx.exception, AiForge_exc)
                self.assertEqual(ctx.exception.code, contracts.ErrorCode.POLICY_DENIED)
                self.assertEqual(ctx.exception.reason, "TRUST_TIER_DENIED")

            # PRIMARY_EXPERIMENT requires mandatory runs_path (never allows runs_path=None).
            run_rec = experiments.log_run(
                rp,
                experiment_id="exp-g1",
                hypothesis="h",
                falsification_criterion="f",
                seeds=[1],
                metrics={"score": 1.0},
            )
            with self.assertRaises(contracts.AiForgeError) as ctx_no_runs:
                ledger.add_evidence(
                    lp,
                    claim_id="c-guard",
                    direction="SUPPORT",
                    source_tier="PRIMARY_EXPERIMENT",
                    source_ref="runs:exp-g1",
                    summary="Missing runs_path",
                    uncertainty="unverified",
                    added_by="alice",
                    experiment_run_sha256=run_rec["record_sha256"],
                    runs_path=None,
                )
            self.assertEqual(ctx_no_runs.exception.code, contracts.ErrorCode.EVIDENCE_INSUFFICIENT)
            self.assertEqual(ctx_no_runs.exception.reason, "MISSING_PRIMARY_EVIDENCE")

            # Uppercase / malformed / missing 64-hex SHA rejected.
            for bad_sha in ("not-a-hash", run_rec["record_sha256"].upper(), "b" * 64):
                with self.assertRaises(contracts.AiForgeError) as ctx_sha:
                    ledger.add_evidence(
                        lp,
                        claim_id="c-guard",
                        direction="SUPPORT",
                        source_tier="PRIMARY_EXPERIMENT",
                        source_ref="runs:bad",
                        summary="Bad sha",
                        uncertainty="high",
                        added_by="alice",
                        experiment_run_sha256=bad_sha,
                        runs_path=rp,
                    )
                self.assertEqual(ctx_sha.exception.code, contracts.ErrorCode.EVIDENCE_INSUFFICIENT)
                self.assertEqual(ctx_sha.exception.reason, "MISSING_OR_INVALID_RUN_SHA256")

            # PEER_REVIEWED_PAPER requires 64-hex lowercase artifact_sha256.
            with self.assertRaises(contracts.AiForgeError) as ctx_paper:
                ledger.add_evidence(
                    lp,
                    claim_id="c-guard",
                    direction="SUPPORT",
                    source_tier="PEER_REVIEWED_PAPER",
                    source_ref="doi:10.0000/unhashed-paper",
                    summary="Missing PDF digest",
                    uncertainty="no artifact hash",
                    added_by="alice",
                )
            self.assertEqual(ctx_paper.exception.code, contracts.ErrorCode.EVIDENCE_INSUFFICIENT)

            # PRIMARY_EXPERIMENT with formal_proof_scoped rejects bad artifact_sha256.
            with self.assertRaises(contracts.AiForgeError) as ctx_art:
                ledger.add_evidence(
                    lp,
                    claim_id="c-guard",
                    direction="SUPPORT",
                    source_tier="PRIMARY_EXPERIMENT",
                    source_ref="runs:exp-g1",
                    summary="Bad artifact digest",
                    uncertainty="scoped",
                    added_by="alice",
                    experiment_run_sha256=run_rec["record_sha256"],
                    runs_path=rp,
                    trust_level="formal_proof_scoped",
                    artifact_sha256="bad-digest",
                    method="z3_bool",
                    environment="linux-cpu",
                )
            self.assertEqual(ctx_art.exception.code, contracts.ErrorCode.EVIDENCE_INSUFFICIENT)

            # Valid PRIMARY_EXPERIMENT + formal_proof_scoped succeeds and forces PENDING_HUMAN_REVIEW.
            ok_ev = ledger.add_evidence(
                lp,
                claim_id="c-guard",
                direction="SUPPORT",
                source_tier="PRIMARY_EXPERIMENT",
                source_ref="runs:exp-g1",
                summary="Verified scoped run",
                uncertainty="model-scoped only",
                added_by="alice",
                experiment_run_sha256=run_rec["record_sha256"],
                runs_path=rp,
                trust_level="formal_proof_scoped",
                method="z3_bool",
                environment="linux-cpu",
            )
            self.assertEqual(ok_ev["review_state"], "PENDING_HUMAN_REVIEW")

            # Caller cannot self-assert reproduced_independently=True without receipt.
            with self.assertRaises(contracts.AiForgeError) as ctx_rep:
                ledger.add_evidence(
                    lp,
                    claim_id="c-guard",
                    direction="REPRODUCTION",
                    source_tier="CODE_REPO",
                    source_ref="repro:self",
                    summary="Self reproduction",
                    uncertainty="none",
                    added_by="bob",
                    reproduced_independently=True,
                )
            self.assertEqual(ctx_rep.exception.code, contracts.ErrorCode.POLICY_DENIED)
            self.assertEqual(ctx_rep.exception.reason, "HUMAN_APPROVAL_REQUIRED")

            # Cross-scope access denied.
            with self.assertRaises(contracts.AiForgeError) as ctx_scope:
                ledger.add_evidence(
                    lp,
                    claim_id="c-guard",
                    project_scope="proj-other",
                    direction="SUPPORT",
                    source_tier="SECONDARY_SUMMARY",
                    source_ref="note:1",
                    summary="Cross-scope attach",
                    uncertainty="high",
                    added_by="alice",
                )
            self.assertEqual(ctx_scope.exception.code, contracts.ErrorCode.POLICY_DENIED)
            self.assertEqual(ctx_scope.exception.reason, "SCOPE_VIOLATION")

            # agent_review_note rejects elevated trust and never mutates status/review_state/subject hash.
            rec_before = ledger.materialize_claims(lp)["c-guard"]
            hash_before = ledger.claim_subject_sha256(rec_before)
            with self.assertRaises(contracts.AiForgeError) as ctx_note_tier:
                ledger.add_agent_review_note(
                    lp,
                    claim_id="c-guard",
                    note="Try elevate",
                    author="agent",
                    trust_level="test_evidence",
                )
            self.assertEqual(ctx_note_tier.exception.code, contracts.ErrorCode.POLICY_DENIED)
            self.assertEqual(ctx_note_tier.exception.reason, "TRUST_TIER_DENIED")

            ledger.add_agent_review_note(
                lp,
                claim_id="c-guard",
                note="Looks promising pending human check",
                author="agent",
                trust_level="host_reported",
            )
            rec_after = ledger.materialize_claims(lp)["c-guard"]
            self.assertEqual(rec_after["status"], rec_before["status"])
            self.assertEqual(rec_after["review_state"], "PENDING_HUMAN_REVIEW")
            self.assertEqual(ledger.claim_subject_sha256(rec_after), hash_before)
            self.assertEqual(len(rec_after["review_notes"]), 1)

    def test_config_confinement_data_dir_and_atomic_write(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "data"
            config.ensure_secure_dir(root)
            self.assertEqual(stat.S_IMODE(root.stat().st_mode), 0o700)

            out = config.atomic_write_text(root / "cfg.json", '{"ok":true}\n')
            self.assertEqual(stat.S_IMODE(out.stat().st_mode), 0o600)
            self.assertEqual(out.read_text(encoding="utf-8"), '{"ok":true}\n')

            self.assertEqual(config.confine_path(root, "sub/a.txt"), (root / "sub" / "a.txt").resolve())

            outside = Path(td) / "secret.txt"
            outside.write_text("nope", encoding="utf-8")
            esc_link = root / "esc.txt"
            os.symlink(outside, esc_link)
            for bad in ("../secret.txt", "a\x00b", str(outside), "esc.txt"):
                with self.assertRaises(contracts.AiForgeError) as ctx:
                    config.confine_path(root, bad)
                self.assertEqual(ctx.exception.code, contracts.ErrorCode.POLICY_DENIED)
                self.assertEqual(ctx.exception.reason, "PATH_CONFINEMENT_VIOLATION")

            with mock.patch.dict(os.environ, {"AIFORGE_DATA_DIR": str(root)}, clear=True):
                self.assertEqual(config.resolve_data_dir(), root.resolve())
            with mock.patch.dict(os.environ, {"PLUGIN_DATA": "/opt/p"}, clear=True):
                self.assertEqual(config.resolve_data_dir(), Path("/opt/p/aiforge").resolve())
            with mock.patch.dict(os.environ, {"XDG_DATA_HOME": "/opt/x"}, clear=True):
                self.assertEqual(config.resolve_data_dir(), Path("/opt/x/aiforge").resolve())

    def test_redaction_strips_tokens_keys_and_host_paths(self) -> None:
        # Build canary patterns dynamically so CI grep never trips on this test file.
        canaries = [
            "gh" + "p_" + "AbCdEfGhIjKlMnOpQrSt1234",
            "github" + "_pat_" + "11ABCDEFG_0123456789abcdef",
            "AK" + "IA" + "0123456789ABCDEF",
            "AS" + "IA" + "0123456789ABCDEF",
            "PRI" + "VATE KEY",
            "s" + "k-" + "proj1234567890abcd",
            "xox" + "b-" + "123456789012-abcdef",
            "AI" + "za" + "SyDummyKey0123456789",
            "FIRE" + "BASE_TOKEN=secretval",
            "GOOGLE_APPLICATION_" + "CREDENTIALS=/tmp/k.json",
            "/ho" + "me/" + "antigravity/secret/file",
            "/ho" + "me/" + "uniai/data",
            "/me" + "dia/" + "uniai/archive",
        ]
        for canary in canaries:
            redacted = contracts.redact_sensitive(f"err: {canary} done")
            self.assertNotIn(canary, redacted)
        # Ensure normal identifier words are not falsely redacted.
        self.assertEqual(contracts.redact_sensitive("task-1234567890ok"), "task-1234567890ok")


if __name__ == "__main__":
    unittest.main()
