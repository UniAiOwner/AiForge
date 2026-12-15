"""AF-IR v1 canonical Pydantic v2 schema (Phase 1 lean core)."""

from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


AFIR_SCHEMA_VERSION = "1.0.0"
ID_PATTERN = r"^[a-zA-Z0-9][a-zA-Z0-9._:-]{1,63}$"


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


class Requirement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=ID_PATTERN)
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=2000)
    priority: Literal["must", "should", "may"] = "must"
    component_ids: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    verification_ids: list[str] = Field(default_factory=list)


class Constraint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=ID_PATTERN)
    category: Literal["technical", "security", "operational", "legal", "resource"]
    statement: str = Field(min_length=1, max_length=1000)
    enforced_by: str | None = Field(default=None, max_length=200)


class Assumption(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=ID_PATTERN)
    statement: str = Field(min_length=1, max_length=1000)
    owner: str = Field(min_length=1, max_length=120)
    validation_plan: str | None = Field(default=None, max_length=500)


class EvidenceRef(BaseModel):
    """Reference + provenance metadata only (Phase 1 boundary)."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=ID_PATTERN)
    source_type: Literal["paper", "doc", "repo", "benchmark", "host_observation"]
    source_locator: str = Field(min_length=1, max_length=500)
    content_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    trust_level: EvidenceTrustLevel = EvidenceTrustLevel.UNVERIFIED
    note: str | None = Field(default=None, max_length=500)


class Component(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=ID_PATTERN)
    name: str = Field(min_length=1, max_length=120)
    responsibility: str = Field(min_length=1, max_length=1000)
    paradigm: ParadigmKind = ParadigmKind.HYBRID
    trust_zone: Literal["human", "host", "aiforge_core", "sandbox", "external"] = "aiforge_core"


class InterfaceContract(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=ID_PATTERN)
    name: str = Field(min_length=1, max_length=120)
    owner_component_id: str = Field(pattern=ID_PATTERN)
    protocol: str = Field(min_length=1, max_length=100)
    version: str = Field(default="1.0.0", min_length=1, max_length=32)


class Dependency(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=ID_PATTERN)
    source_id: str = Field(pattern=ID_PATTERN)
    target_id: str = Field(pattern=ID_PATTERN)
    kind: DependencyKind
    interface_id: str | None = Field(default=None, pattern=ID_PATTERN)


class DecisionRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=ID_PATTERN)
    title: str = Field(min_length=1, max_length=200)
    decision: str = Field(min_length=1, max_length=1000)
    rationale: str = Field(min_length=1, max_length=1000)
    evidence_ids: list[str] = Field(default_factory=list)


class VerificationCriterion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=ID_PATTERN)
    title: str = Field(min_length=1, max_length=200)
    method: Literal["unit_test", "contract_test", "formal_check", "sandbox_benchmark", "manual_review"]
    pass_condition: str = Field(min_length=1, max_length=1000)


class AFIRDocument(BaseModel):
    """Canonical AF-IR v1 engineering specification (excludes mutable revision metadata and hash)."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0.0"] = AFIR_SCHEMA_VERSION
    afir_id: str = Field(pattern=ID_PATTERN)
    title: str = Field(min_length=1, max_length=200)
    objective: str = Field(min_length=1, max_length=2000)
    paradigms: list[ParadigmKind] = Field(min_length=1)
    requirements: list[Requirement] = Field(default_factory=list)
    constraints: list[Constraint] = Field(default_factory=list)
    assumptions: list[Assumption] = Field(default_factory=list)
    evidence_refs: list[EvidenceRef] = Field(default_factory=list)
    components: list[Component] = Field(default_factory=list)
    interfaces: list[InterfaceContract] = Field(default_factory=list)
    dependencies: list[Dependency] = Field(default_factory=list)
    decisions: list[DecisionRecord] = Field(default_factory=list)
    verification_criteria: list[VerificationCriterion] = Field(default_factory=list)
