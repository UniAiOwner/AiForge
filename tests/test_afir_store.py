"""Tests for append-only hash-chained AF-IR event store (CAS, AF-03, tamper, torn-tail, perms)."""

from __future__ import annotations

import json
import os
import stat
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from aiforge.afir_store import MAX_DOCUMENT_BYTES, SCHEMA_VERSION, get_afir, publish_afir
from aiforge.canonical import canonical_sha256
from aiforge.contracts import AiForgeError, ErrorCode


def _doc(title: str = "Reasoner v1") -> dict:
    return {
        "schema_version": "1.0.0",
        "afir_id": "afir-store-01",
        "title": title,
        "objective": "Test append-only AF-IR persistence.",
        "paradigms": ["symbolic"],
        "components": [
            {
                "id": "comp-1",
                "name": "Core",
                "responsibility": "Main logic",
                "paradigm": "symbolic",
            }
        ],
    }


class TestAfirStore(unittest.TestCase):
    def test_persistence_permissions_and_forced_pending_review(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            events_path = Path(td) / "afir" / "events.jsonl"
            pub = publish_afir(
                events_path,
                project_id="proj-alpha",
                document=_doc("Rev 1"),
                expected_rev=0,
                idempotency_key="idem-rev-1",
                actor_context={"kind": "antigravity", "actor_id": "test-session"},
            )
            self.assertEqual(pub["revision"], 1)
            self.assertEqual(pub["parent_revision"], 0)
            self.assertEqual(pub["review_state"], "PENDING_HUMAN_REVIEW")
            self.assertFalse(pub["idempotent_replay"])

            file_mode = stat.S_IMODE(events_path.stat().st_mode)
            dir_mode = stat.S_IMODE(events_path.parent.stat().st_mode)
            self.assertEqual(file_mode, 0o600)
            self.assertEqual(dir_mode, 0o700)

            loaded = get_afir(events_path, project_id="proj-alpha")
            self.assertEqual(loaded["revision"], 1)
            self.assertEqual(loaded["content_hash"], pub["content_hash"])
            self.assertTrue(loaded["hash_verified"])
            self.assertEqual(loaded["review_state"], "PENDING_HUMAN_REVIEW")
            self.assertEqual(loaded["document"]["title"], "Rev 1")

            raw_event = json.loads(events_path.read_text(encoding="utf-8").strip())
            self.assertEqual(raw_event["schema_version"], SCHEMA_VERSION)

    def test_immutable_revisions_stale_cas_and_bool_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            events_path = Path(td) / "afir" / "events.jsonl"
            publish_afir(
                events_path,
                project_id="proj-cas",
                document=_doc("Rev 1"),
                expected_rev=0,
                idempotency_key="idem-r1",
            )
            rev2 = publish_afir(
                events_path,
                project_id="proj-cas",
                document=_doc("Rev 2"),
                expected_rev=1,
                idempotency_key="idem-r2",
            )
            self.assertEqual(rev2["revision"], 2)
            self.assertEqual(rev2["parent_revision"], 1)
            self.assertEqual(get_afir(events_path, project_id="proj-cas", revision=1)["document"]["title"], "Rev 1")
            self.assertEqual(get_afir(events_path, project_id="proj-cas", revision=2)["document"]["title"], "Rev 2")

            with self.assertRaises(AiForgeError) as ctx:
                publish_afir(
                    events_path,
                    project_id="proj-cas",
                    document=_doc("Stale"),
                    expected_rev=0,
                    idempotency_key="idem-stale",
                )
            self.assertEqual(ctx.exception.code, ErrorCode.CONFLICT_STALE_REVISION)
            self.assertEqual(ctx.exception.reason, "STALE_EXPECTED_REV")

            with self.assertRaises(AiForgeError) as ctx_bool:
                publish_afir(
                    events_path,
                    project_id="proj-cas",
                    document=_doc("BoolRev"),
                    expected_rev=False,  # type: ignore[arg-type]
                    idempotency_key="idem-bool",
                )
            self.assertEqual(ctx_bool.exception.code, ErrorCode.INVALID_ARGUMENT)

    def test_idempotency_replay_and_mismatch_rejection(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            events_path = Path(td) / "afir" / "events.jsonl"
            p1 = publish_afir(
                events_path,
                project_id="proj-idem",
                document=_doc("Cafe\u0301"),
                expected_rev=0,
                idempotency_key="same-key",
                request_id="req-1",
                correlation_id="corr-1",
            )
            p2 = publish_afir(
                events_path,
                project_id="proj-idem",
                document=_doc("Caf\u00e9"),
                expected_rev=0,
                idempotency_key="same-key",
                request_id="req-2",
                correlation_id="corr-2",
            )
            self.assertFalse(p1["idempotent_replay"])
            self.assertTrue(p2["idempotent_replay"])
            self.assertEqual(p1["event_sha256"], p2["event_sha256"])
            self.assertEqual(len(events_path.read_text(encoding="utf-8").splitlines()), 1)

            with self.assertRaises(AiForgeError) as ctx:
                publish_afir(
                    events_path,
                    project_id="proj-idem",
                    document=_doc("Different Payload"),
                    expected_rev=0,
                    idempotency_key="same-key",
                )
            self.assertEqual(ctx.exception.code, ErrorCode.DUPLICATE_REQUEST_MISMATCH)
            self.assertEqual(ctx.exception.reason, "IDEMPOTENCY_FINGERPRINT_MISMATCH")

            # Same idempotency_key is allowed in a different project scope.
            p3 = publish_afir(
                events_path,
                project_id="proj-other",
                document=_doc("Different Payload"),
                expected_rev=0,
                idempotency_key="same-key",
            )
            self.assertFalse(p3["idempotent_replay"])
            self.assertEqual(p3["revision"], 1)

    def test_tamper_rehash_content_mismatch_and_torn_tail(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            events_path = Path(td) / "afir" / "events.jsonl"
            publish_afir(
                events_path,
                project_id="proj-tamper",
                document=_doc("Original"),
                expected_rev=0,
                idempotency_key="k1",
            )
            orig_text = events_path.read_text(encoding="utf-8")

            # 1. Direct tamper breaks event_sha256 chain.
            events_path.write_text(orig_text.replace("Original", "Tampered"), encoding="utf-8")
            with self.assertRaises(AiForgeError) as ctx1:
                get_afir(events_path, project_id="proj-tamper")
            self.assertEqual(ctx1.exception.code, ErrorCode.INVARIANT_VIOLATION)
            self.assertEqual(ctx1.exception.reason, "CHAIN_CORRUPT")

            # 2. Tamper document AND recompute event_sha256 (still fails content_hash check).
            rec = json.loads(orig_text.strip())
            rec["document"]["title"] = "RehashedTamper"
            rec_no_sha = {k: v for k, v in rec.items() if k != "event_sha256"}
            rec["event_sha256"] = canonical_sha256(rec_no_sha)
            events_path.write_text(json.dumps(rec, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
            with self.assertRaises(AiForgeError) as ctx2:
                get_afir(events_path, project_id="proj-tamper")
            self.assertEqual(ctx2.exception.code, ErrorCode.INVARIANT_VIOLATION)
            self.assertEqual(ctx2.exception.reason, "HASH_MISMATCH")

            # 3. Torn tail fails closed on both read and append.
            events_path.write_text(orig_text + '{"partial": true', encoding="utf-8")
            with self.assertRaises(AiForgeError) as ctx3:
                get_afir(events_path, project_id="proj-tamper")
            self.assertEqual(ctx3.exception.code, ErrorCode.INVARIANT_VIOLATION)
            self.assertEqual(ctx3.exception.reason, "CHAIN_CORRUPT")
            with self.assertRaises(AiForgeError) as ctx4:
                publish_afir(
                    events_path,
                    project_id="proj-tamper",
                    document=_doc("AfterTorn"),
                    expected_rev=1,
                    idempotency_key="k2",
                )
            self.assertEqual(ctx4.exception.code, ErrorCode.INVARIANT_VIOLATION)
            self.assertEqual(ctx4.exception.reason, "CHAIN_CORRUPT")

    def test_validation_size_scope_and_symlink_guards(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            events_path = Path(td) / "afir" / "events.jsonl"
            bad_doc = _doc("Bad")
            bad_doc["unexpected"] = True
            with self.assertRaises(AiForgeError) as ctx_inv:
                publish_afir(
                    events_path,
                    project_id="proj-g",
                    document=bad_doc,
                    expected_rev=0,
                    idempotency_key="k-bad",
                )
            self.assertEqual(ctx_inv.exception.code, ErrorCode.INVARIANT_VIOLATION)
            self.assertEqual(ctx_inv.exception.reason, "AFIR_INVALID")

            huge_doc = _doc("Huge")
            huge_doc["objective"] = "x" * (MAX_DOCUMENT_BYTES + 10)
            with self.assertRaises(AiForgeError) as ctx_lim:
                publish_afir(
                    events_path,
                    project_id="proj-g",
                    document=huge_doc,
                    expected_rev=0,
                    idempotency_key="k-huge",
                )
            self.assertEqual(ctx_lim.exception.code, ErrorCode.RESOURCE_LIMIT)

            with self.assertRaises(AiForgeError) as ctx_scope:
                publish_afir(
                    events_path,
                    project_id="*",
                    document=_doc("Wild"),
                    expected_rev=0,
                    idempotency_key="k-wild",
                )
            self.assertEqual(ctx_scope.exception.code, ErrorCode.POLICY_DENIED)
            self.assertEqual(ctx_scope.exception.reason, "SCOPE_VIOLATION")

            real_file = Path(td) / "target.jsonl"
            real_file.write_text("", encoding="utf-8")
            link_path = Path(td) / "link.jsonl"
            os.symlink(real_file, link_path)
            with self.assertRaises(AiForgeError) as ctx_sym:
                publish_afir(
                    link_path,
                    project_id="proj-sym",
                    document=_doc("Sym"),
                    expected_rev=0,
                    idempotency_key="k-sym",
                )
            self.assertEqual(ctx_sym.exception.code, ErrorCode.POLICY_DENIED)
            self.assertEqual(ctx_sym.exception.reason, "PATH_CONFINEMENT_VIOLATION")

    def test_concurrent_revision_creation_allows_only_one_winner(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            events_path = Path(td) / "afir" / "events.jsonl"

            def attempt(idx: int) -> str:
                try:
                    res = publish_afir(
                        events_path,
                        project_id="proj-conc",
                        document=_doc(f"Worker {idx}"),
                        expected_rev=0,
                        idempotency_key=f"idem-w-{idx}",
                        actor_context={"kind": "antigravity", "actor_id": f"worker-{idx}"},
                    )
                    return f"ok:{res['revision']}"
                except AiForgeError as err:
                    return f"err:{err.code.value}"

            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(attempt, [1, 2]))

            self.assertEqual(sorted(results), ["err:CONFLICT_STALE_REVISION", "ok:1"])


if __name__ == "__main__":
    unittest.main()
