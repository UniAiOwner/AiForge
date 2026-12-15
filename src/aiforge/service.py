"""Application service layer for AiForge Phase 1 (Doc 11 aligned)."""

from __future__ import annotations

import re
from typing import Any

from .contracts import (
    SCHEMA_VERSION,
    ActorContext,
    AiForgeError,
    ErrorCode,
    ErrorDetail,
    ProvenanceRecord,
    ResponseEnvelope,
    new_id,
    utc_now_iso,
)
from .storage import AiForgeStore
from .validator import validate_afir


SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,62}[a-z0-9]$")


class AiForgeCoreService:
    """Coordinates validation, storage, envelopes, and provenance."""

    def __init__(self, store: AiForgeStore) -> None:
        self.store = store

    def _ok(
        self,
        *,
        request_id: str,
        correlation_id: str,
        resource_id: str | None,
        revision: int | None,
        result: dict[str, Any],
        checks: list[str],
        warnings: list[str] | None = None,
    ) -> ResponseEnvelope:
        return ResponseEnvelope(
            schema_version=SCHEMA_VERSION,
            status="ok",
            request_id=request_id,
            receipt_id=new_id("rcpt"),
            correlation_id=correlation_id,
            resource_id=resource_id,
            revision=revision,
            result=result,
            warnings=warnings or [],
            provenance=ProvenanceRecord(
                verified_at=utc_now_iso(),
                checks_performed=checks,
            ),
        )

    def _err(
        self,
        *,
        request_id: str,
        correlation_id: str,
        err: AiForgeError,
    ) -> ResponseEnvelope:
        return ResponseEnvelope(
            schema_version=SCHEMA_VERSION,
            status="error",
            request_id=request_id,
            receipt_id=new_id("rcpt"),
            correlation_id=correlation_id,
            error=ErrorDetail(
                code=err.code,
                message=err.message,
                retryable=err.retryable,
                details=err.details,
                correlation_id=correlation_id,
            ),
            provenance=ProvenanceRecord(
                verified_at=utc_now_iso(),
                checks_performed=["error_boundary"],
            ),
        )

    def project_create(
        self,
        *,
        slug: str,
        name: str,
        purpose: str,
        idempotency_key: str,
        tags: list[str] | None = None,
        constraints: list[str] | None = None,
        request_id: str | None = None,
        correlation_id: str | None = None,
    ) -> ResponseEnvelope:
        req_id = request_id or new_id("req")
        corr_id = correlation_id or new_id("corr")
        try:
            clean_slug = slug.strip()
            clean_name = name.strip()
            clean_purpose = purpose.strip()
            clean_idem = idempotency_key.strip()
            if not SLUG_RE.match(clean_slug):
                raise AiForgeError(
                    ErrorCode.INVALID_ARGUMENT,
                    "slug must be 3-64 lowercase alphanumeric characters or hyphens.",
                    details={"field": "slug"},
                )
            if not clean_name or len(clean_name) > 200:
                raise AiForgeError(
                    ErrorCode.INVALID_ARGUMENT,
                    "name must be 1-200 non-whitespace characters.",
                    details={"field": "name"},
                )
            if not clean_purpose or len(clean_purpose) > 2000:
                raise AiForgeError(
                    ErrorCode.INVALID_ARGUMENT,
                    "purpose must be 1-2000 non-whitespace characters.",
                    details={"field": "purpose"},
                )
            if not clean_idem or len(clean_idem) > 128:
                raise AiForgeError(
                    ErrorCode.INVALID_ARGUMENT,
                    "idempotency_key must be 1-128 non-whitespace characters.",
                    details={"field": "idempotency_key"},
                )

            project, replayed = self.store.create_project(
                slug=clean_slug,
                name=clean_name,
                purpose=clean_purpose,
                tags=tags or [],
                constraints=constraints or [],
                idempotency_key=clean_idem,
            )
            return self._ok(
                request_id=req_id,
                correlation_id=corr_id,
                resource_id=project.project_id,
                revision=project.current_revision,
                result={"project": project.to_dict(), "idempotent_replay": replayed},
                checks=["schema_validation", "slug_uniqueness", "sqlite_wal_commit"],
            )
        except AiForgeError as exc:
            return self._err(request_id=req_id, correlation_id=corr_id, err=exc)

    def project_get_context(
        self,
        *,
        project_id: str,
        request_id: str | None = None,
        correlation_id: str | None = None,
    ) -> ResponseEnvelope:
        req_id = request_id or new_id("req")
        corr_id = correlation_id or new_id("corr")
        try:
            if not project_id.strip():
                raise AiForgeError(
                    ErrorCode.INVALID_ARGUMENT,
                    "project_id is required.",
                    details={"field": "project_id"},
                )
            project = self.store.get_project(project_id.strip())
            current_afir_summary: dict[str, Any] | None = None
            if project.current_revision > 0:
                rev = self.store.get_afir_revision(
                    project_id=project.project_id,
                    revision_number=project.current_revision,
                )
                current_afir_summary = {
                    "revision_id": rev.revision_id,
                    "revision_number": rev.revision_number,
                    "afir_id": rev.afir_id,
                    "content_hash": rev.content_hash,
                    "hash_verified": rev.hash_verified,
                }
            return self._ok(
                request_id=req_id,
                correlation_id=corr_id,
                resource_id=project.project_id,
                revision=project.current_revision,
                result={
                    "project": project.to_dict(),
                    "current_afir": current_afir_summary,
                },
                checks=["project_lookup", "afir_hash_verification"],
            )
        except AiForgeError as exc:
            return self._err(request_id=req_id, correlation_id=corr_id, err=exc)

    def afir_validate(
        self,
        *,
        document: dict[str, Any],
        request_id: str | None = None,
        correlation_id: str | None = None,
    ) -> ResponseEnvelope:
        req_id = request_id or new_id("req")
        corr_id = correlation_id or new_id("corr")
        _, report = validate_afir(document)
        return self._ok(
            request_id=req_id,
            correlation_id=corr_id,
            resource_id=document.get("afir_id") if isinstance(document, dict) else None,
            revision=None,
            result=report.to_dict(),
            checks=["structural_validation", "semantic_referential_validation", "cycle_detection"],
            warnings=[w.message for w in report.warnings],
        )

    def afir_publish(
        self,
        *,
        project_id: str,
        document: dict[str, Any],
        expected_parent_revision: int,
        idempotency_key: str,
        actor_context: dict[str, Any] | None = None,
        request_id: str | None = None,
        correlation_id: str | None = None,
    ) -> ResponseEnvelope:
        req_id = request_id or new_id("req")
        corr_id = correlation_id or new_id("corr")
        try:
            if expected_parent_revision < 0:
                raise AiForgeError(
                    ErrorCode.INVALID_ARGUMENT,
                    "expected_parent_revision must be >= 0.",
                    details={"field": "expected_parent_revision"},
                )
            if not idempotency_key.strip():
                raise AiForgeError(
                    ErrorCode.INVALID_ARGUMENT,
                    "idempotency_key is required.",
                    details={"field": "idempotency_key"},
                )
            actor = ActorContext.model_validate(actor_context or {})
            parsed_doc, report = validate_afir(document)
            if parsed_doc is None or not report.valid:
                raise AiForgeError(
                    ErrorCode.INVARIANT_VIOLATION,
                    "AF-IR document failed validation and cannot be published.",
                    details=report.to_dict(),
                )
            rev, replayed = self.store.publish_afir_revision(
                project_id=project_id.strip(),
                document=parsed_doc,
                expected_parent_revision=expected_parent_revision,
                idempotency_key=idempotency_key.strip(),
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
            )
            return self._ok(
                request_id=req_id,
                correlation_id=corr_id,
                resource_id=rev.revision_id,
                revision=rev.revision_number,
                result={"revision": rev.to_dict(), "idempotent_replay": replayed},
                checks=[
                    "structural_validation",
                    "semantic_referential_validation",
                    "cycle_detection",
                    "cas_revision_commit",
                    "sha256_canonical_hash",
                ],
                warnings=[w.message for w in report.warnings],
            )
        except AiForgeError as exc:
            return self._err(request_id=req_id, correlation_id=corr_id, err=exc)
        except Exception as exc:
            return self._err(
                request_id=req_id,
                correlation_id=corr_id,
                err=AiForgeError(
                    ErrorCode.INVALID_ARGUMENT,
                    f"Invalid request parameters: {type(exc).__name__}",
                ),
            )

    def afir_get(
        self,
        *,
        project_id: str,
        revision_number: int | None = None,
        request_id: str | None = None,
        correlation_id: str | None = None,
    ) -> ResponseEnvelope:
        req_id = request_id or new_id("req")
        corr_id = correlation_id or new_id("corr")
        try:
            if not project_id.strip():
                raise AiForgeError(
                    ErrorCode.INVALID_ARGUMENT,
                    "project_id is required.",
                    details={"field": "project_id"},
                )
            rev = self.store.get_afir_revision(
                project_id=project_id.strip(),
                revision_number=revision_number,
            )
            return self._ok(
                request_id=req_id,
                correlation_id=corr_id,
                resource_id=rev.revision_id,
                revision=rev.revision_number,
                result={"revision": rev.to_dict()},
                checks=["revision_lookup", "sha256_integrity_verification"],
            )
        except AiForgeError as exc:
            return self._err(request_id=req_id, correlation_id=corr_id, err=exc)
