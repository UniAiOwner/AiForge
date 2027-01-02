"""AF-IR v1 canonical schema and strict validator (pure stdlib, extra='forbid')."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

AFIR_SCHEMA_VERSION = "1.0.0"
ID_PATTERN = r"^[a-zA-Z0-9][a-zA-Z0-9._:-]{1,63}$"
SHA256_PATTERN = r"^[0-9a-f]{64}$"
_ID_RE = re.compile(ID_PATTERN)
_SHA256_RE = re.compile(SHA256_PATTERN)

_PRIORITIES = ("must", "should", "may")
_CONSTRAINT_CATEGORIES = ("technical", "security", "operational", "legal", "resource")
_SOURCE_TYPES = ("paper", "doc", "repo", "benchmark", "host_observation")
_TRUST_ZONES = ("human", "host", "aiforge_core", "sandbox", "external")
_VERIFICATION_METHODS = ("unit_test", "contract_test", "formal_check", "sandbox_benchmark", "manual_review")


class ParadigmKind(str, Enum):
    LLM = "llm"
    SYMBOLIC = "symbolic"
    CAUSAL = "causal"
    PROBABILISTIC = "probabilistic"
    SEARCH_PLANNING = "search_planning"
    COGNITIVE = "cognitive"
    HYBRID = "hybrid"


class DependencyKind(str, Enum):
    SYNC_CALL = "sync_call"
    ASYNC_EVENT = "async_event"
    DATA_READ = "data_read"
    DATA_WRITE = "data_write"
    CONTROL = "control"
    TRUST_BOUNDARY = "trust_boundary"


class EvidenceTrustLevel(str, Enum):
    """Aligned with Document 11 Section 7."""

    UNVERIFIED = "unverified"
    HOST_REPORTED = "host_reported"
    TEST_EVIDENCE = "test_evidence"
    INDEPENDENTLY_VERIFIED = "independently_verified"


class AFIRValidationError(ValueError):
    """Collects field-level structural schema validation failures."""

    def __init__(self, errors: list[dict[str, str]]) -> None:
        self.errors = errors
        summary = "; ".join(f"{e['loc']}: {e['msg']}" for e in errors[:5])
        super().__init__(summary or "AF-IR structural validation failed")


def _check_keys(
    raw: Any,
    loc: str,
    required: set[str],
    optional: set[str],
    errs: list[dict[str, str]],
) -> bool:
    if not isinstance(raw, dict):
        errs.append({"loc": loc, "type": "dict_type", "msg": "Input should be a valid dictionary"})
        return False
    allowed = required | optional
    for key in sorted(raw.keys(), key=str):
        if not isinstance(key, str) or key not in allowed:
            field_loc = f"{loc}.{key}" if loc else str(key)
            errs.append({"loc": field_loc, "type": "extra_forbidden", "msg": "Extra inputs are not permitted"})
    for key in sorted(required):
        if key not in raw:
            field_loc = f"{loc}.{key}" if loc else key
            errs.append({"loc": field_loc, "type": "missing", "msg": "Field required"})
    return True


def _req_str(
    raw: dict[str, Any],
    key: str,
    loc: str,
    errs: list[dict[str, str]],
    *,
    min_len: int = 1,
    max_len: int | None = None,
    pattern: re.Pattern[str] | None = None,
    choices: tuple[str, ...] | None = None,
    enum_cls: type[Enum] | None = None,
) -> Any:
    val = raw.get(key)
    floc = f"{loc}.{key}" if loc else key
    if not isinstance(val, str):
        errs.append({"loc": floc, "type": "string_type", "msg": "Input should be a valid string"})
        return None
    if len(val) < min_len or (min_len >= 1 and not val.strip()):
        errs.append({"loc": floc, "type": "string_too_short", "msg": f"String should have at least {min_len} character(s)"})
        return None
    if max_len is not None and len(val) > max_len:
        errs.append({"loc": floc, "type": "string_too_long", "msg": f"String should have at most {max_len} characters"})
        return None
    if pattern is not None and pattern.fullmatch(val) is None:
        errs.append({"loc": floc, "type": "string_pattern_mismatch", "msg": f"String should match pattern {pattern.pattern!r}"})
        return None
    if choices is not None and val not in choices:
        errs.append({"loc": floc, "type": "literal_error", "msg": f"Input should be one of {choices}"})
        return None
    if enum_cls is not None:
        try:
            return enum_cls(val)
        except ValueError:
            allowed = tuple(m.value for m in enum_cls)
            errs.append({"loc": floc, "type": "enum", "msg": f"Input should be one of {allowed}"})
            return None
    return val


def _opt_str(
    raw: dict[str, Any],
    key: str,
    loc: str,
    errs: list[dict[str, str]],
    *,
    default: str | None = None,
    min_len: int = 0,
    max_len: int | None = None,
    pattern: re.Pattern[str] | None = None,
    choices: tuple[str, ...] | None = None,
    enum_cls: type[Enum] | None = None,
) -> Any:
    if key not in raw or raw[key] is None:
        return default
    return _req_str(
        raw,
        key,
        loc,
        errs,
        min_len=min_len,
        max_len=max_len,
        pattern=pattern,
        choices=choices,
        enum_cls=enum_cls,
    )


def _opt_str_list(raw: dict[str, Any], key: str, loc: str, errs: list[dict[str, str]]) -> list[str]:
    if key not in raw:
        return []
    val = raw[key]
    floc = f"{loc}.{key}" if loc else key
    if not isinstance(val, list):
        errs.append({"loc": floc, "type": "list_type", "msg": "Input should be a valid list"})
        return []
    out: list[str] = []
    for idx, item in enumerate(val):
        if not isinstance(item, str):
            errs.append({"loc": f"{floc}.{idx}", "type": "string_type", "msg": "Input should be a valid string"})
        else:
            out.append(item)
    return out


@dataclass(frozen=True)
class Requirement:
    id: str
    title: str
    description: str
    priority: str = "must"
    component_ids: list[str] = field(default_factory=list)
    evidence_ids: list[str] = field(default_factory=list)
    verification_ids: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "priority": self.priority,
            "component_ids": list(self.component_ids),
            "evidence_ids": list(self.evidence_ids),
            "verification_ids": list(self.verification_ids),
        }


@dataclass(frozen=True)
class Constraint:
    id: str
    category: str
    statement: str
    enforced_by: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "category": self.category,
            "statement": self.statement,
            "enforced_by": self.enforced_by,
        }


@dataclass(frozen=True)
class Assumption:
    id: str
    statement: str
    owner: str
    validation_plan: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "statement": self.statement,
            "owner": self.owner,
            "validation_plan": self.validation_plan,
        }


@dataclass(frozen=True)
class EvidenceRef:
    """Reference + provenance metadata only."""

    id: str
    source_type: str
    source_locator: str
    content_sha256: str | None = None
    trust_level: EvidenceTrustLevel = EvidenceTrustLevel.UNVERIFIED
    note: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "source_type": self.source_type,
            "source_locator": self.source_locator,
            "content_sha256": self.content_sha256,
            "trust_level": self.trust_level.value,
            "note": self.note,
        }


@dataclass(frozen=True)
class Component:
    id: str
    name: str
    responsibility: str
    paradigm: ParadigmKind = ParadigmKind.HYBRID
    trust_zone: str = "aiforge_core"

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "responsibility": self.responsibility,
            "paradigm": self.paradigm.value,
            "trust_zone": self.trust_zone,
        }


@dataclass(frozen=True)
class InterfaceContract:
    id: str
    name: str
    owner_component_id: str
    protocol: str
    version: str = "1.0.0"

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "owner_component_id": self.owner_component_id,
            "protocol": self.protocol,
            "version": self.version,
        }


@dataclass(frozen=True)
class Dependency:
    id: str
    source_id: str
    target_id: str
    kind: DependencyKind
    interface_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "source_id": self.source_id,
            "target_id": self.target_id,
            "kind": self.kind.value,
            "interface_id": self.interface_id,
        }


@dataclass(frozen=True)
class DecisionRecord:
    id: str
    title: str
    decision: str
    rationale: str
    evidence_ids: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "decision": self.decision,
            "rationale": self.rationale,
            "evidence_ids": list(self.evidence_ids),
        }


@dataclass(frozen=True)
class VerificationCriterion:
    id: str
    title: str
    method: str
    pass_condition: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "method": self.method,
            "pass_condition": self.pass_condition,
        }


@dataclass(frozen=True)
class AFIRDocument:
    """Canonical AF-IR v1 engineering specification (excludes mutable revision metadata and hash)."""

    afir_id: str
    title: str
    objective: str
    paradigms: list[ParadigmKind]
    schema_version: str = AFIR_SCHEMA_VERSION
    requirements: list[Requirement] = field(default_factory=list)
    constraints: list[Constraint] = field(default_factory=list)
    assumptions: list[Assumption] = field(default_factory=list)
    evidence_refs: list[EvidenceRef] = field(default_factory=list)
    components: list[Component] = field(default_factory=list)
    interfaces: list[InterfaceContract] = field(default_factory=list)
    dependencies: list[Dependency] = field(default_factory=list)
    decisions: list[DecisionRecord] = field(default_factory=list)
    verification_criteria: list[VerificationCriterion] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "afir_id": self.afir_id,
            "title": self.title,
            "objective": self.objective,
            "paradigms": [p.value if isinstance(p, ParadigmKind) else p for p in self.paradigms],
            "requirements": [r.to_dict() for r in self.requirements],
            "constraints": [c.to_dict() for c in self.constraints],
            "assumptions": [a.to_dict() for a in self.assumptions],
            "evidence_refs": [e.to_dict() for e in self.evidence_refs],
            "components": [c.to_dict() for c in self.components],
            "interfaces": [i.to_dict() for i in self.interfaces],
            "dependencies": [d.to_dict() for d in self.dependencies],
            "decisions": [d.to_dict() for d in self.decisions],
            "verification_criteria": [v.to_dict() for v in self.verification_criteria],
        }


def _parse_list(raw: dict[str, Any], key: str, parse_item, errs: list[dict[str, str]]) -> list[Any]:
    if key not in raw:
        return []
    items = raw[key]
    if not isinstance(items, list):
        errs.append({"loc": key, "type": "list_type", "msg": "Input should be a valid list"})
        return []
    out: list[Any] = []
    for idx, item in enumerate(items):
        parsed = parse_item(item, f"{key}.{idx}", errs)
        if parsed is not None:
            out.append(parsed)
    return out


def _parse_requirement(raw: Any, loc: str, errs: list[dict[str, str]]) -> Requirement | None:
    if not _check_keys(
        raw, loc, {"id", "title", "description"}, {"priority", "component_ids", "evidence_ids", "verification_ids"}, errs
    ):
        return None
    rid = _req_str(raw, "id", loc, errs, pattern=_ID_RE)
    title = _req_str(raw, "title", loc, errs, max_len=200)
    desc = _req_str(raw, "description", loc, errs, max_len=2000)
    prio = raw["priority"] if "priority" in raw else "must"
    if "priority" in raw:
        prio = _req_str(raw, "priority", loc, errs, choices=_PRIORITIES)
    cids = _opt_str_list(raw, "component_ids", loc, errs)
    eids = _opt_str_list(raw, "evidence_ids", loc, errs)
    vids = _opt_str_list(raw, "verification_ids", loc, errs)
    if None in (rid, title, desc, prio):
        return None
    return Requirement(id=rid, title=title, description=desc, priority=prio, component_ids=cids, evidence_ids=eids, verification_ids=vids)


def _parse_constraint(raw: Any, loc: str, errs: list[dict[str, str]]) -> Constraint | None:
    if not _check_keys(raw, loc, {"id", "category", "statement"}, {"enforced_by"}, errs):
        return None
    cid = _req_str(raw, "id", loc, errs, pattern=_ID_RE)
    cat = _req_str(raw, "category", loc, errs, choices=_CONSTRAINT_CATEGORIES)
    stmt = _req_str(raw, "statement", loc, errs, max_len=1000)
    enf = _opt_str(raw, "enforced_by", loc, errs, max_len=200)
    if None in (cid, cat, stmt):
        return None
    return Constraint(id=cid, category=cat, statement=stmt, enforced_by=enf)


def _parse_assumption(raw: Any, loc: str, errs: list[dict[str, str]]) -> Assumption | None:
    if not _check_keys(raw, loc, {"id", "statement", "owner"}, {"validation_plan"}, errs):
        return None
    aid = _req_str(raw, "id", loc, errs, pattern=_ID_RE)
    stmt = _req_str(raw, "statement", loc, errs, max_len=1000)
    owner = _req_str(raw, "owner", loc, errs, max_len=120)
    plan = _opt_str(raw, "validation_plan", loc, errs, max_len=500)
    if None in (aid, stmt, owner):
        return None
    return Assumption(id=aid, statement=stmt, owner=owner, validation_plan=plan)


def _parse_evidence_ref(raw: Any, loc: str, errs: list[dict[str, str]]) -> EvidenceRef | None:
    if not _check_keys(raw, loc, {"id", "source_type", "source_locator"}, {"content_sha256", "trust_level", "note"}, errs):
        return None
    eid = _req_str(raw, "id", loc, errs, pattern=_ID_RE)
    stype = _req_str(raw, "source_type", loc, errs, choices=_SOURCE_TYPES)
    sloc = _req_str(raw, "source_locator", loc, errs, max_len=500)
    sha = _opt_str(raw, "content_sha256", loc, errs, pattern=_SHA256_RE, min_len=64, max_len=64)
    if "trust_level" in raw:
        tlevel = _req_str(raw, "trust_level", loc, errs, enum_cls=EvidenceTrustLevel)
    else:
        tlevel = EvidenceTrustLevel.UNVERIFIED
    note = _opt_str(raw, "note", loc, errs, max_len=500)
    if None in (eid, stype, sloc, tlevel):
        return None
    return EvidenceRef(id=eid, source_type=stype, source_locator=sloc, content_sha256=sha, trust_level=tlevel, note=note)


def _parse_component(raw: Any, loc: str, errs: list[dict[str, str]]) -> Component | None:
    if not _check_keys(raw, loc, {"id", "name", "responsibility"}, {"paradigm", "trust_zone"}, errs):
        return None
    cid = _req_str(raw, "id", loc, errs, pattern=_ID_RE)
    name = _req_str(raw, "name", loc, errs, max_len=120)
    resp = _req_str(raw, "responsibility", loc, errs, max_len=1000)
    paradigm = _req_str(raw, "paradigm", loc, errs, enum_cls=ParadigmKind) if "paradigm" in raw else ParadigmKind.HYBRID
    tzone = _req_str(raw, "trust_zone", loc, errs, choices=_TRUST_ZONES) if "trust_zone" in raw else "aiforge_core"
    if None in (cid, name, resp, paradigm, tzone):
        return None
    return Component(id=cid, name=name, responsibility=resp, paradigm=paradigm, trust_zone=tzone)


def _parse_interface(raw: Any, loc: str, errs: list[dict[str, str]]) -> InterfaceContract | None:
    if not _check_keys(raw, loc, {"id", "name", "owner_component_id", "protocol"}, {"version"}, errs):
        return None
    iid = _req_str(raw, "id", loc, errs, pattern=_ID_RE)
    name = _req_str(raw, "name", loc, errs, max_len=120)
    owner = _req_str(raw, "owner_component_id", loc, errs, pattern=_ID_RE)
    proto = _req_str(raw, "protocol", loc, errs, max_len=100)
    ver = _req_str(raw, "version", loc, errs, max_len=32) if "version" in raw else "1.0.0"
    if None in (iid, name, owner, proto, ver):
        return None
    return InterfaceContract(id=iid, name=name, owner_component_id=owner, protocol=proto, version=ver)


def _parse_dependency(raw: Any, loc: str, errs: list[dict[str, str]]) -> Dependency | None:
    if not _check_keys(raw, loc, {"id", "source_id", "target_id", "kind"}, {"interface_id"}, errs):
        return None
    did = _req_str(raw, "id", loc, errs, pattern=_ID_RE)
    src = _req_str(raw, "source_id", loc, errs, pattern=_ID_RE)
    dst = _req_str(raw, "target_id", loc, errs, pattern=_ID_RE)
    kind = _req_str(raw, "kind", loc, errs, enum_cls=DependencyKind)
    iface = _opt_str(raw, "interface_id", loc, errs, pattern=_ID_RE, min_len=2, max_len=64)
    if None in (did, src, dst, kind):
        return None
    return Dependency(id=did, source_id=src, target_id=dst, kind=kind, interface_id=iface)


def _parse_decision(raw: Any, loc: str, errs: list[dict[str, str]]) -> DecisionRecord | None:
    if not _check_keys(raw, loc, {"id", "title", "decision", "rationale"}, {"evidence_ids"}, errs):
        return None
    did = _req_str(raw, "id", loc, errs, pattern=_ID_RE)
    title = _req_str(raw, "title", loc, errs, max_len=200)
    dec = _req_str(raw, "decision", loc, errs, max_len=1000)
    rat = _req_str(raw, "rationale", loc, errs, max_len=1000)
    eids = _opt_str_list(raw, "evidence_ids", loc, errs)
    if None in (did, title, dec, rat):
        return None
    return DecisionRecord(id=did, title=title, decision=dec, rationale=rat, evidence_ids=eids)


def _parse_verification(raw: Any, loc: str, errs: list[dict[str, str]]) -> VerificationCriterion | None:
    if not _check_keys(raw, loc, {"id", "title", "method", "pass_condition"}, set(), errs):
        return None
    vid = _req_str(raw, "id", loc, errs, pattern=_ID_RE)
    title = _req_str(raw, "title", loc, errs, max_len=200)
    method = _req_str(raw, "method", loc, errs, choices=_VERIFICATION_METHODS)
    cond = _req_str(raw, "pass_condition", loc, errs, max_len=1000)
    if None in (vid, title, method, cond):
        return None
    return VerificationCriterion(id=vid, title=title, method=method, pass_condition=cond)


def parse_afir_document(raw: Any) -> AFIRDocument:
    """Validate and construct an AFIRDocument using strict stdlib rules."""
    errs: list[dict[str, str]] = []
    required = {"afir_id", "title", "objective", "paradigms"}
    optional = {
        "schema_version",
        "requirements",
        "constraints",
        "assumptions",
        "evidence_refs",
        "components",
        "interfaces",
        "dependencies",
        "decisions",
        "verification_criteria",
    }
    if not _check_keys(raw, "", required, optional, errs):
        raise AFIRValidationError(errs)

    schema_ver = _req_str(raw, "schema_version", "", errs, choices=(AFIR_SCHEMA_VERSION,)) if "schema_version" in raw else AFIR_SCHEMA_VERSION
    afir_id = _req_str(raw, "afir_id", "", errs, pattern=_ID_RE)
    title = _req_str(raw, "title", "", errs, max_len=200)
    objective = _req_str(raw, "objective", "", errs, max_len=2000)

    paradigms: list[ParadigmKind] = []
    raw_paradigms = raw.get("paradigms")
    if "paradigms" in raw:
        if not isinstance(raw_paradigms, list):
            errs.append({"loc": "paradigms", "type": "list_type", "msg": "Input should be a valid list"})
        elif len(raw_paradigms) < 1:
            errs.append({"loc": "paradigms", "type": "too_short", "msg": "List should have at least 1 item"})
        else:
            for idx, item in enumerate(raw_paradigms):
                if not isinstance(item, str):
                    errs.append({"loc": f"paradigms.{idx}", "type": "string_type", "msg": "Input should be a valid string"})
                else:
                    try:
                        paradigms.append(ParadigmKind(item))
                    except ValueError:
                        allowed = tuple(m.value for m in ParadigmKind)
                        errs.append({"loc": f"paradigms.{idx}", "type": "enum", "msg": f"Input should be one of {allowed}"})

    requirements = _parse_list(raw, "requirements", _parse_requirement, errs)
    constraints = _parse_list(raw, "constraints", _parse_constraint, errs)
    assumptions = _parse_list(raw, "assumptions", _parse_assumption, errs)
    evidence_refs = _parse_list(raw, "evidence_refs", _parse_evidence_ref, errs)
    components = _parse_list(raw, "components", _parse_component, errs)
    interfaces = _parse_list(raw, "interfaces", _parse_interface, errs)
    dependencies = _parse_list(raw, "dependencies", _parse_dependency, errs)
    decisions = _parse_list(raw, "decisions", _parse_decision, errs)
    verification_criteria = _parse_list(raw, "verification_criteria", _parse_verification, errs)

    if errs:
        raise AFIRValidationError(errs)

    return AFIRDocument(
        schema_version=schema_ver,
        afir_id=afir_id,
        title=title,
        objective=objective,
        paradigms=paradigms,
        requirements=requirements,
        constraints=constraints,
        assumptions=assumptions,
        evidence_refs=evidence_refs,
        components=components,
        interfaces=interfaces,
        dependencies=dependencies,
        decisions=decisions,
        verification_criteria=verification_criteria,
    )
