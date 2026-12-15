"""Tests for AF-IR v1 canonical JSON serialization, golden vectors, and SHA-256 integrity."""

from __future__ import annotations

import hashlib
import unicodedata

from aiforge.afir_schema import AFIRDocument
from aiforge.canonical import (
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
        paradigms=["llm", "symbolic"],
        requirements=[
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
        constraints=[
            {
                "id": "con-01",
                "category": "operational",
                "statement": "Must run offline without cloud calls.",
            }
        ],
        evidence_refs=[
            {
                "id": "ev-01",
                "source_type": "paper",
                "source_locator": "https://arxiv.org/abs/2401.00001",
                "trust_level": "unverified",
            }
        ],
        components=[
            {
                "id": "comp-sym",
                "name": "SymbolicCore",
                "responsibility": "Evaluates formal invariants.",
                "paradigm": "symbolic",
                "trust_zone": "aiforge_core",
            }
        ],
        verification_criteria=[
            {
                "id": "ver-01",
                "title": "Determinism test",
                "method": "unit_test",
                "pass_condition": "Repeated runs produce identical output.",
            }
        ],
    )


def test_golden_canonical_json_and_sha256_vector() -> None:
    doc = AFIRDocument(
        afir_id="afir-vec-01",
        title="Vector",
        objective="Minimal golden vector",
        paradigms=["symbolic"],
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

    assert actual_json == expected_json
    assert actual_sha256 == expected_sha256
    assert verify_afir_hash(doc, expected_sha256) is True


def test_hash_excludes_mutable_metadata_and_caller_hash() -> None:
    doc = _sample_doc()
    raw = doc.model_dump(mode="json")
    raw_with_meta = dict(raw)
    raw_with_meta["content_hash"] = "0" * 64
    raw_with_meta["revision"] = 99
    raw_with_meta["created_at"] = "2026-12-15T00:00:00Z"
    raw_with_meta["published_at"] = "2026-12-15T00:00:00Z"

    assert canonicalize_afir_dict(raw) == canonicalize_afir_dict(raw_with_meta)


def test_changed_content_changes_hash_and_unicode_nfc_is_stable() -> None:
    doc1 = _sample_doc("Cafe\u0301 Reasoner")  # NFD
    doc2 = _sample_doc(unicodedata.normalize("NFC", "Cafe\u0301 Reasoner"))  # NFC
    doc3 = _sample_doc("Different Reasoner")

    assert compute_afir_hash(doc1) == compute_afir_hash(doc2)
    assert compute_afir_hash(doc1) != compute_afir_hash(doc3)
    assert verify_afir_hash(doc3, compute_afir_hash(doc1)) is False
