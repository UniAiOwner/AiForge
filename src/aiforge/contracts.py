"""Core contracts, error taxonomy, and request/response envelopes (Doc 11 aligned)."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


SCHEMA_VERSION = "1.0.0"


class ErrorCode(str, Enum):
    """Stable error taxonomy aligned with Foundation Document 11 Section 9."""

    INVALID_ARGUMENT = "INVALID_ARGUMENT"
    SCHEMA_UNSUPPORTED = "SCHEMA_UNSUPPORTED"
    NOT_FOUND = "NOT_FOUND"
    CONFLICT_STALE_REVISION = "CONFLICT_STALE_REVISION"
    DUPLICATE_REQUEST_MISMATCH = "DUPLICATE_REQUEST_MISMATCH"
    FORBIDDEN = "FORBIDDEN"
    POLICY_DENIED = "POLICY_DENIED"
    EVIDENCE_INSUFFICIENT = "EVIDENCE_INSUFFICIENT"
    INVARIANT_VIOLATION = "INVARIANT_VIOLATION"
    RESOURCE_LIMIT = "RESOURCE_LIMIT"
    TEMPORARY_UNAVAILABLE = "TEMPORARY_UNAVAILABLE"
    OUTCOME_UNKNOWN = "OUTCOME_UNKNOWN"
    INTERNAL_ERROR = "INTERNAL_ERROR"


class AiForgeError(Exception):
    """Structured domain/application error with safe external representation."""

    def __init__(
        self,
        code: ErrorCode,
        message: str,
        *,
        retryable: bool = False,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable
        self.details = details or {}


class ActorContext(BaseModel):
    """Host-asserted actor context (descriptive metadata, not cryptographic auth)."""

    model_config = ConfigDict(extra="forbid")

    kind: str = Field(
        default="antigravity",
        pattern=r"^(human|antigravity|aiforge_service|external_source)$",
    )
    actor_id: str = Field(default="local-session", min_length=1, max_length=128)


class ErrorDetail(BaseModel):
    """Safe structured error payload."""

    model_config = ConfigDict(extra="forbid")

    code: ErrorCode
    message: str
    retryable: bool = False
    details: dict[str, Any] = Field(default_factory=dict)
    correlation_id: str


class ProvenanceRecord(BaseModel):
    """Describes what the service actually validated."""

    model_config = ConfigDict(extra="forbid")

    validated_by: str = "aiforge-core"
    service_version: str = "0.1.0"
    verified_at: str
    checks_performed: list[str] = Field(default_factory=list)


class ResponseEnvelope(BaseModel):
    """Common MCP response envelope aligned with Document 11 Section 5."""

    model_config = ConfigDict(extra="forbid")

    schema_version: str = SCHEMA_VERSION
    status: str
    request_id: str
    receipt_id: str
    correlation_id: str
    resource_id: str | None = None
    revision: int | None = None
    result: dict[str, Any] | None = None
    error: ErrorDetail | None = None
    warnings: list[str] = Field(default_factory=list)
    provenance: ProvenanceRecord


def utc_now_iso() -> str:
    """Return ISO-8601 UTC timestamp with second/microsecond precision."""
    return datetime.now(timezone.utc).isoformat()


def new_id(prefix: str = "") -> str:
    """Generate a unique identifier with optional prefix."""
    raw = str(uuid4())
    return f"{prefix}-{raw}" if prefix else raw
