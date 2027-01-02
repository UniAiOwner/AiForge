"""Tests for structural vs semantic AF-IR v1 validation and cycle detection (stdlib unittest)."""

from __future__ import annotations

import unittest

from aiforge.validator import VALIDATOR_VERSION, validate_afir, validate_structural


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


class TestValidator(unittest.TestCase):
    def test_valid_document_passes_both_layers(self) -> None:
        doc, report = validate_afir(_valid_raw_doc())
        self.assertIsNotNone(doc)
        self.assertIsInstance(report, dict)
        self.assertTrue(report["valid"])
        self.assertEqual(report["validator_version"], VALIDATOR_VERSION)
        self.assertEqual(report["structural_errors"], [])
        self.assertEqual(report["semantic_errors"], [])
        self.assertEqual(report["warnings"], [])
        self.assertEqual(len(report["canonical_hash_preview"]), 64)

    def test_structural_rejects_non_dict_unknown_fields_and_unsupported_version(self) -> None:
        doc0, findings0 = validate_structural(["not", "a", "dict"])
        self.assertIsNone(doc0)
        self.assertEqual(findings0[0].rule_id, "STRUCT-001")

        bad_ver = _valid_raw_doc()
        bad_ver["schema_version"] = "2.0.0"
        doc, findings = validate_structural(bad_ver)
        self.assertIsNone(doc)
        self.assertEqual(findings[0].rule_id, "STRUCT-002")
        self.assertEqual(findings[0].layer, "structural")

        extra_field = _valid_raw_doc()
        extra_field["unexpected"] = True
        doc2, report2 = validate_afir(extra_field)
        self.assertIsNone(doc2)
        self.assertFalse(report2["valid"])
        self.assertEqual(len(report2["structural_errors"]), 1)
        self.assertEqual(report2["structural_errors"][0]["rule_id"], "STRUCT-003")
        self.assertEqual(report2["semantic_errors"], [])

        trailing_nl = _valid_raw_doc()
        trailing_nl["afir_id"] = "afir-test-01\n"
        doc3, report3 = validate_afir(trailing_nl)
        self.assertIsNone(doc3)
        self.assertFalse(report3["valid"])

    def test_semantic_catches_duplicate_ids_and_all_broken_refs(self) -> None:
        raw = _valid_raw_doc()
        raw["constraints"] = [
            {"id": "comp-a", "category": "technical", "statement": "Duplicate ID with component."}
        ]
        raw["requirements"][0]["component_ids"].append("comp-missing")
        raw["requirements"][0]["evidence_ids"].append("ev-missing")
        raw["requirements"][0]["verification_ids"].append("ver-missing")
        raw["interfaces"].append(
            {"id": "iface-bad", "name": "Bad", "owner_component_id": "comp-ghost", "protocol": "grpc"}
        )
        raw["decisions"] = [
            {
                "id": "dec-1",
                "title": "D",
                "decision": "Pick A",
                "rationale": "Because",
                "evidence_ids": ["ev-ghost"],
            }
        ]
        raw["dependencies"].extend(
            [
                {"id": "dep-src", "source_id": "no-src", "target_id": "comp-b", "kind": "sync_call"},
                {
                    "id": "dep-dst",
                    "source_id": "comp-a",
                    "target_id": "no-dst",
                    "kind": "sync_call",
                    "interface_id": "iface-ghost",
                },
            ]
        )
        doc, report = validate_afir(raw)
        self.assertIsNotNone(doc)  # structurally valid
        self.assertEqual(report["structural_errors"], [])
        self.assertFalse(report["valid"])
        rules = {f["rule_id"] for f in report["semantic_errors"]}
        for expected in (
            "SEM-DUP-001",
            "SEM-REF-001",
            "SEM-REF-002",
            "SEM-REF-003",
            "SEM-REF-004",
            "SEM-REF-005",
            "SEM-REF-006",
            "SEM-REF-007",
            "SEM-REF-008",
        ):
            self.assertIn(expected, rules)

    def test_self_loop_deterministic_cycle_and_empty_component_warning(self) -> None:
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
        self.assertIsNotNone(doc)
        self.assertFalse(report["valid"])
        cyc = [f for f in report["semantic_errors"] if f["rule_id"] == "SEM-CYC-002"]
        self.assertEqual(len(cyc), 1)
        self.assertEqual(cyc[0]["details"]["cycle_path"], ["comp-a", "comp-b", "comp-c", "comp-a"])
        self.assertIn("comp-a -> comp-b -> comp-c -> comp-a", cyc[0]["message"])

        self_loop = _valid_raw_doc()
        self_loop["dependencies"].append(
            {"id": "dep-self", "source_id": "comp-a", "target_id": "comp-a", "kind": "control"}
        )
        _, loop_report = validate_afir(self_loop)
        self.assertIn("SEM-CYC-001", {f["rule_id"] for f in loop_report["semantic_errors"]})

        minimal = {
            "schema_version": "1.0.0",
            "afir_id": "afir-min-01",
            "title": "Minimal",
            "objective": "Test warning",
            "paradigms": ["symbolic"],
        }
        _, min_report = validate_afir(minimal)
        self.assertTrue(min_report["valid"])
        self.assertEqual(min_report["warnings"][0]["rule_id"], "SEM-WARN-001")


if __name__ == "__main__":
    unittest.main()
