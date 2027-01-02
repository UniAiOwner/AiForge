"""Tests for AF-IR v1 canonical JSON serialization, golden vectors, and NFC stability (stdlib unittest)."""

from __future__ import annotations

import hashlib
import unicodedata
import unittest

from aiforge.afir_schema import AFIRDocument, ParadigmKind
from aiforge.canonical import (
    canonical_request_fingerprint,
    canonicalize_afir,
    canonicalize_afir_dict,
    compute_afir_hash,
    verify_afir_hash,
)


def _sample_doc(title: str = "Offline Hybrid Reasoner") -> AFIRDocument:
    return AFIRDocument(
        afir_id="afir-hybrid-01",
        title=title,
        objective="Design an offline hybrid reasoning engine.",
        paradigms=[ParadigmKind.LLM, ParadigmKind.SYMBOLIC],
        requirements=[],
        constraints=[],
        assumptions=[],
        evidence_refs=[],
        components=[],
        interfaces=[],
        dependencies=[],
        decisions=[],
        verification_criteria=[],
    )


def _sample_raw_doc(title: str = "Offline Hybrid Reasoner") -> dict:
    return {
        "schema_version": "1.0.0",
        "afir_id": "afir-hybrid-01",
        "title": title,
        "objective": "Design an offline hybrid reasoning engine.",
        "paradigms": ["llm", "symbolic"],
        "requirements": [
            {
                "id": "req-01",
                "title": "Deterministic rule check",
                "description": "All symbolic rules must evaluate deterministically.",
                "priority": "must",
                "component_ids": ["comp-sym"],
                "evidence_ids": ["ev-01"],
                "verification_ids": ["ver-01"],
            }
        ],
        "constraints": [
            {
                "id": "con-01",
                "category": "operational",
                "statement": "Must run offline without cloud calls.",
                "enforced_by": None,
            }
        ],
        "assumptions": [],
        "evidence_refs": [
            {
                "id": "ev-01",
                "source_type": "paper",
                "source_locator": "https://example.org/papers/hybrid-reasoner",
                "content_sha256": None,
                "trust_level": "unverified",
                "note": None,
            }
        ],
        "components": [
            {
                "id": "comp-sym",
                "name": "SymbolicCore",
                "responsibility": "Evaluates formal invariants.",
                "paradigm": "symbolic",
                "trust_zone": "aiforge_core",
            }
        ],
        "interfaces": [],
        "dependencies": [],
        "decisions": [],
        "verification_criteria": [
            {
                "id": "ver-01",
                "title": "Determinism test",
                "method": "unit_test",
                "pass_condition": "Repeated runs produce identical output.",
            }
        ],
    }


class TestCanonicalAndVectors(unittest.TestCase):
    def test_golden_canonical_json_and_sha256_vector(self) -> None:
        doc = AFIRDocument(
            afir_id="afir-vec-01",
            title="Vector",
            objective="Minimal golden vector",
            paradigms=[ParadigmKind.SYMBOLIC],
        )
        expected_json = (
            '{"afir_id":"afir-vec-01","assumptions":[],"components":[],"constraints":[],'
            '"decisions":[],"dependencies":[],"evidence_refs":[],"interfaces":[],'
            '"objective":"Minimal golden vector","paradigms":["symbolic"],"requirements":[],'
            '"schema_version":"1.0.0","title":"Vector","verification_criteria":[]}'
        )
        expected_sha256 = hashlib.sha256(expected_json.encode("utf-8")).hexdigest()

        actual_json = canonicalize_afir(doc)
        actual_sha256 = compute_afir_hash(doc)

        self.assertEqual(actual_json, expected_json)
        self.assertEqual(actual_sha256, expected_sha256)
        self.assertTrue(verify_afir_hash(doc, expected_sha256))

    def test_hash_excludes_mutable_metadata_and_caller_hash(self) -> None:
        raw = _sample_raw_doc()
        raw_with_meta = dict(raw)
        raw_with_meta["content_hash"] = "0" * 64
        raw_with_meta["revision"] = 99
        raw_with_meta["created_at"] = "2026-12-15T00:00:00Z"
        raw_with_meta["published_at"] = "2026-12-15T00:00:00Z"
        raw_with_meta["receipt_id"] = "rcpt-ignore"
        raw_with_meta["updated_at"] = "2026-12-16T00:00:00Z"

        self.assertEqual(canonicalize_afir_dict(raw), canonicalize_afir_dict(raw_with_meta))

    def test_changed_content_changes_hash_and_unicode_nfc_is_stable(self) -> None:
        doc1 = _sample_doc("Cafe\u0301 Reasoner")  # NFD
        doc2 = _sample_doc(unicodedata.normalize("NFC", "Cafe\u0301 Reasoner"))  # NFC
        doc3 = _sample_doc("Different Reasoner")

        self.assertEqual(compute_afir_hash(doc1), compute_afir_hash(doc2))
        self.assertNotEqual(compute_afir_hash(doc1), compute_afir_hash(doc3))
        self.assertFalse(verify_afir_hash(doc3, compute_afir_hash(doc1)))

    def test_duplicate_key_after_nfc_rejected_and_nan_rejected(self) -> None:
        with self.assertRaises(ValueError):
            canonicalize_afir_dict({"e\u0301": 1, "\u00e9": 2})
        with self.assertRaises(ValueError):
            canonicalize_afir_dict({"score": float("nan")})

    def test_request_fingerprint_ignores_trace_ids_and_normalizes_nfc(self) -> None:
        fp1 = canonical_request_fingerprint(
            "afir_publish",
            "proj-a",
            {"title": "Cafe\u0301", "request_id": "req-1", "correlation_id": "corr-1"},
        )
        fp2 = canonical_request_fingerprint(
            "afir_publish",
            "proj-a",
            {"title": "Caf\u00e9", "request_id": "req-2", "correlation_id": "corr-2"},
        )
        fp3 = canonical_request_fingerprint(
            "afir_publish",
            "proj-b",
            {"title": "Caf\u00e9"},
        )
        self.assertEqual(fp1, fp2)
        self.assertNotEqual(fp1, fp3)


if __name__ == "__main__":
    unittest.main()
