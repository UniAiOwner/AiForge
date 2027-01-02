"""Structural and semantic/referential validation for AF-IR v1 (pure stdlib).

Structural validation (schema types, required fields, extra-forbid) is strictly
separated from semantic/referential validation (duplicate IDs, broken refs,
self-dependencies, and deterministic 3-color DFS cycle detection).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from aiforge.afir_schema import AFIR_SCHEMA_VERSION, AFIRDocument, AFIRValidationError, parse_afir_document
from aiforge.canonical import compute_afir_hash

VALIDATOR_VERSION = "2.5.0"


@dataclass(frozen=True)
class ValidationFinding:
    rule_id: str
    layer: Literal["structural", "semantic"]
    severity: Literal["error", "warning"]
    message: str
    entity_ids: list[str] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "layer": self.layer,
            "severity": self.severity,
            "message": self.message,
            "entity_ids": list(self.entity_ids),
            "details": dict(self.details),
        }


@dataclass(frozen=True)
class ValidationReport:
    valid: bool
    validator_version: str
    structural_errors: list[ValidationFinding]
    semantic_errors: list[ValidationFinding]
    warnings: list[ValidationFinding]
    canonical_hash_preview: str | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "validator_version": self.validator_version,
            "structural_errors": [f.to_dict() for f in self.structural_errors],
            "semantic_errors": [f.to_dict() for f in self.semantic_errors],
            "warnings": [f.to_dict() for f in self.warnings],
            "canonical_hash_preview": self.canonical_hash_preview,
        }


def validate_structural(raw_document: Any) -> tuple[AFIRDocument | None, list[ValidationFinding]]:
    """Layer 1: Structural & schema validation only."""
    findings: list[ValidationFinding] = []
    if not isinstance(raw_document, dict):
        findings.append(
            ValidationFinding(
                rule_id="STRUCT-001",
                layer="structural",
                severity="error",
                message="AF-IR document must be a JSON object.",
            )
        )
        return None, findings

    if "schema_version" in raw_document and raw_document["schema_version"] != AFIR_SCHEMA_VERSION:
        schema_ver = raw_document["schema_version"]
        findings.append(
            ValidationFinding(
                rule_id="STRUCT-002",
                layer="structural",
                severity="error",
                message=f"Unsupported AF-IR schema_version '{schema_ver}'; expected '{AFIR_SCHEMA_VERSION}'.",
                details={"schema_version": schema_ver},
            )
        )
        return None, findings

    try:
        doc = parse_afir_document(raw_document)
        return doc, findings
    except AFIRValidationError as exc:
        for err in exc.errors:
            loc = err.get("loc", "")
            findings.append(
                ValidationFinding(
                    rule_id="STRUCT-003",
                    layer="structural",
                    severity="error",
                    message=f"Schema error at '{loc}': {err.get('msg')}",
                    details={"loc": loc, "type": err.get("type")},
                )
            )
        return None, findings


def _detect_dependency_cycles(doc: AFIRDocument) -> list[list[str]]:
    """Deterministic 3-color DFS returning sorted unique cycle paths."""
    adj: dict[str, list[str]] = {}
    for comp in doc.components:
        adj.setdefault(comp.id, [])
    for dep in doc.dependencies:
        if dep.source_id in adj and dep.target_id in adj:
            adj[dep.source_id].append(dep.target_id)
    for node in adj:
        adj[node] = sorted(set(adj[node]))

    white, gray, black = 0, 1, 2
    color: dict[str, int] = {node: white for node in adj}
    stack: list[str] = []
    cycles: list[list[str]] = []
    seen_canonical_cycles: set[tuple[str, ...]] = set()

    def dfs(node: str) -> None:
        color[node] = gray
        stack.append(node)
        for nxt in adj[node]:
            if color[nxt] == gray:
                idx = stack.index(nxt)
                cycle_path = stack[idx:] + [nxt]
                ring = cycle_path[:-1]
                min_pos = min(range(len(ring)), key=lambda i: ring[i])
                canon = tuple(ring[min_pos:] + ring[:min_pos])
                if canon not in seen_canonical_cycles:
                    seen_canonical_cycles.add(canon)
                    cycles.append(cycle_path)
            elif color[nxt] == white:
                dfs(nxt)
        stack.pop()
        color[node] = black

    for node in sorted(adj.keys()):
        if color[node] == white:
            dfs(node)

    return cycles


def validate_semantic(doc: AFIRDocument) -> tuple[list[ValidationFinding], list[ValidationFinding]]:
    """Layer 2: Duplicate IDs, referential integrity, and deterministic cycle detection."""
    errors: list[ValidationFinding] = []
    warnings: list[ValidationFinding] = []

    collections: list[tuple[str, list[Any]]] = [
        ("requirements", doc.requirements),
        ("constraints", doc.constraints),
        ("assumptions", doc.assumptions),
        ("evidence_refs", doc.evidence_refs),
        ("components", doc.components),
        ("interfaces", doc.interfaces),
        ("dependencies", doc.dependencies),
        ("decisions", doc.decisions),
        ("verification_criteria", doc.verification_criteria),
    ]

    global_ids: dict[str, str] = {}
    for col_name, items in collections:
        for item in items:
            if item.id in global_ids:
                errors.append(
                    ValidationFinding(
                        rule_id="SEM-DUP-001",
                        layer="semantic",
                        severity="error",
                        message=f"Duplicate ID '{item.id}' in '{col_name}' (already used in '{global_ids[item.id]}').",
                        entity_ids=[item.id],
                    )
                )
            else:
                global_ids[item.id] = col_name

    comp_ids = {c.id for c in doc.components}
    ev_ids = {e.id for e in doc.evidence_refs}
    iface_ids = {i.id for i in doc.interfaces}
    ver_ids = {v.id for v in doc.verification_criteria}

    for req in doc.requirements:
        for cid in req.component_ids:
            if cid not in comp_ids:
                errors.append(
                    ValidationFinding(
                        rule_id="SEM-REF-001",
                        layer="semantic",
                        severity="error",
                        message=f"Requirement '{req.id}' references missing component '{cid}'.",
                        entity_ids=[req.id, cid],
                    )
                )
        for eid in req.evidence_ids:
            if eid not in ev_ids:
                errors.append(
                    ValidationFinding(
                        rule_id="SEM-REF-002",
                        layer="semantic",
                        severity="error",
                        message=f"Requirement '{req.id}' references missing evidence '{eid}'.",
                        entity_ids=[req.id, eid],
                    )
                )
        for vid in req.verification_ids:
            if vid not in ver_ids:
                errors.append(
                    ValidationFinding(
                        rule_id="SEM-REF-003",
                        layer="semantic",
                        severity="error",
                        message=f"Requirement '{req.id}' references missing verification criterion '{vid}'.",
                        entity_ids=[req.id, vid],
                    )
                )

    for iface in doc.interfaces:
        if iface.owner_component_id not in comp_ids:
            errors.append(
                ValidationFinding(
                    rule_id="SEM-REF-004",
                    layer="semantic",
                    severity="error",
                    message=f"Interface '{iface.id}' references missing owner component '{iface.owner_component_id}'.",
                    entity_ids=[iface.id, iface.owner_component_id],
                )
            )

    for dec in doc.decisions:
        for eid in dec.evidence_ids:
            if eid not in ev_ids:
                errors.append(
                    ValidationFinding(
                        rule_id="SEM-REF-005",
                        layer="semantic",
                        severity="error",
                        message=f"Decision '{dec.id}' references missing evidence '{eid}'.",
                        entity_ids=[dec.id, eid],
                    )
                )

    for dep in doc.dependencies:
        if dep.source_id not in comp_ids:
            errors.append(
                ValidationFinding(
                    rule_id="SEM-REF-006",
                    layer="semantic",
                    severity="error",
                    message=f"Dependency '{dep.id}' references missing source component '{dep.source_id}'.",
                    entity_ids=[dep.id, dep.source_id],
                )
            )
        if dep.target_id not in comp_ids:
            errors.append(
                ValidationFinding(
                    rule_id="SEM-REF-007",
                    layer="semantic",
                    severity="error",
                    message=f"Dependency '{dep.id}' references missing target component '{dep.target_id}'.",
                    entity_ids=[dep.id, dep.target_id],
                )
            )
        if dep.source_id == dep.target_id:
            errors.append(
                ValidationFinding(
                    rule_id="SEM-CYC-001",
                    layer="semantic",
                    severity="error",
                    message=f"Dependency '{dep.id}' is a self-loop on component '{dep.source_id}': {dep.source_id} -> {dep.target_id}.",
                    entity_ids=[dep.id, dep.source_id],
                    details={"cycle_path": [dep.source_id, dep.target_id]},
                )
            )
        if dep.interface_id is not None and dep.interface_id not in iface_ids:
            errors.append(
                ValidationFinding(
                    rule_id="SEM-REF-008",
                    layer="semantic",
                    severity="error",
                    message=f"Dependency '{dep.id}' references missing interface '{dep.interface_id}'.",
                    entity_ids=[dep.id, dep.interface_id],
                )
            )

    for cycle_path in _detect_dependency_cycles(doc):
        path_str = " -> ".join(cycle_path)
        errors.append(
            ValidationFinding(
                rule_id="SEM-CYC-002",
                layer="semantic",
                severity="error",
                message=f"Dependency cycle detected: {path_str}",
                entity_ids=cycle_path[:-1],
                details={"cycle_path": cycle_path},
            )
        )

    if not doc.components:
        warnings.append(
            ValidationFinding(
                rule_id="SEM-WARN-001",
                layer="semantic",
                severity="warning",
                message="AF-IR document has no architecture components defined.",
            )
        )

    return errors, warnings


def validate_afir_report(raw_document: Any) -> tuple[AFIRDocument | None, ValidationReport]:
    """Run structural and semantic validation returning (doc | None, ValidationReport)."""
    doc, structural_errors = validate_structural(raw_document)
    if doc is None:
        return None, ValidationReport(
            valid=False,
            validator_version=VALIDATOR_VERSION,
            structural_errors=structural_errors,
            semantic_errors=[],
            warnings=[],
            canonical_hash_preview=None,
        )

    semantic_errors, warnings = validate_semantic(doc)
    is_valid = len(structural_errors) == 0 and len(semantic_errors) == 0
    return doc, ValidationReport(
        valid=is_valid,
        validator_version=VALIDATOR_VERSION,
        structural_errors=structural_errors,
        semantic_errors=semantic_errors,
        warnings=warnings,
        canonical_hash_preview=compute_afir_hash(doc),
    )


def validate_afir(raw_document: Any) -> tuple[AFIRDocument | None, dict[str, Any]]:
    """Run structural and semantic validation returning (doc | None, summary_dict)."""
    doc, report = validate_afir_report(raw_document)
    return doc, report.to_dict()
