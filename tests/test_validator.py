"""Tests for structural vs semantic AF-IR v1 validation and cycle detection."""

from __future__ import annotations

from aiforge.validator import validate_afir, validate_structural


def _valid_raw_doc() -> dict:
    return {
        "schema_version": "1.0.0",
        "afir_id": "afir-test-01",
        "title": "Test Architecture",
        "objective": "Verify structural and semantic validation.",
        "paradigms": ["llm", "symbolic"],
        "evidence_refs": [
            {
                "id": "ev-1",
                "source_type": "doc",
                "source_locator": "docs/spec.md",
            }
        ],
        "components": [
            {
                "id": "comp-a",
                "name": "ComponentA",
                "responsibility": "Input",
                "paradigm": "llm",
            },
            {
                "id": "comp-b",
                "name": "ComponentB",
                "responsibility": "Verify",
                "paradigm": "symbolic",
            },
        ],
        "interfaces": [
            {
                "id": "iface-b",
                "name": "VerifyPort",
                "owner_component_id": "comp-b",
                "protocol": "python_call",
            }
        ],
        "dependencies": [
            {
                "id": "dep-1",
                "source_id": "comp-a",
                "target_id": "comp-b",
                "kind": "sync_call",
                "interface_id": "iface-b",
            }
        ],
        "verification_criteria": [
            {
                "id": "ver-1",
                "title": "Unit check",
                "method": "unit_test",
                "pass_condition": "All tests pass.",
            }
        ],
        "requirements": [
            {
                "id": "req-1",
                "title": "Verify outputs",
                "description": "ComponentA must call ComponentB.",
                "component_ids": ["comp-a", "comp-b"],
                "evidence_ids": ["ev-1"],
                "verification_ids": ["ver-1"],
            }
        ],
    }


def test_valid_document_passes_both_layers() -> None:
    doc, report = validate_afir(_valid_raw_doc())
    assert doc is not None
    assert report.valid is True
    assert report.structural_errors == []
    assert report.semantic_errors == []
    assert report.canonical_hash_preview is not None


def test_structural_rejects_unknown_fields_and_unsupported_version() -> None:
    bad_ver = _valid_raw_doc()
    bad_ver["schema_version"] = "2.0.0"
    doc, findings = validate_structural(bad_ver)
    assert doc is None
    assert findings[0].rule_id == "STRUCT-002"
    assert findings[0].layer == "structural"

    extra_field = _valid_raw_doc()
    extra_field["unexpected"] = True
    doc2, report2 = validate_afir(extra_field)
    assert doc2 is None
    assert report2.valid is False
    assert len(report2.structural_errors) == 1
    assert report2.semantic_errors == []


def test_semantic_catches_duplicate_ids_and_broken_refs() -> None:
    raw = _valid_raw_doc()
    raw["constraints"] = [
        {"id": "comp-a", "category": "technical", "statement": "Duplicate ID with component."}
    ]
    raw["requirements"][0]["evidence_ids"].append("ev-missing")
    doc, report = validate_afir(raw)
    assert doc is not None  # structurally valid!
    assert report.structural_errors == []
    assert report.valid is False
    rules = {f.rule_id for f in report.semantic_errors}
    assert "SEM-DUP-001" in rules
    assert "SEM-REF-002" in rules


def test_deterministic_dependency_cycle_detection_reports_exact_path() -> None:
    raw = _valid_raw_doc()
    raw["components"].append(
        {"id": "comp-c", "name": "ComponentC", "responsibility": "Loop", "paradigm": "hybrid"}
    )
    raw["dependencies"].extend(
        [
            {"id": "dep-2", "source_id": "comp-b", "target_id": "comp-c", "kind": "sync_call"},
            {"id": "dep-3", "source_id": "comp-c", "target_id": "comp-a", "kind": "sync_call"},
        ]
    )
    doc, report = validate_afir(raw)
    assert doc is not None
    assert report.valid is False
    cyc = [f for f in report.semantic_errors if f.rule_id == "SEM-CYC-002"]
    assert len(cyc) == 1
    assert cyc[0].details["cycle_path"] == ["comp-a", "comp-b", "comp-c", "comp-a"]
    assert "comp-a -> comp-b -> comp-c -> comp-a" in cyc[0].message
