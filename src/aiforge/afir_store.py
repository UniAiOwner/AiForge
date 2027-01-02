"""Append-only hash-chained AF-IR event store for AiForge v2.5 (pure stdlib).

Stores immutable `AFIR_PUBLISHED` events in `afir/events.jsonl` (`aiforge-afir-event/0.1`)
with CAS revision checking, AF-03 idempotency replay/mismatch detection, and forced
`review_state="PENDING_HUMAN_REVIEW"`.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from aiforge.canonical import canonical_json, canonical_request_fingerprint, compute_afir_hash
from aiforge.contracts import (
    IDEMPOTENCY_KEY_RE,
    PROJECT_SCOPE_RE,
    AiForgeError,
    ErrorCode,
    validate_actor_context,
)
from aiforge.experiments import append_chained_event, load_chained_events
from aiforge.validator import validate_afir

SCHEMA_VERSION = "aiforge-afir-event/0.1"
SUPPORTED_AFIR_SCHEMAS = (SCHEMA_VERSION,)
MAX_DOCUMENT_BYTES = 204_800


def _validate_project_id(project_id: Any) -> str:
    if not isinstance(project_id, str) or not project_id.strip() or project_id.strip() == "*":
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "project_id must be an explicit non-wildcard identifier.",
            reason="SCOPE_VIOLATION",
            details={"field": "project_id"},
        )
    clean = project_id.strip()
    if PROJECT_SCOPE_RE.fullmatch(clean) is None:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Invalid project_id format.",
            reason="SCOPE_VIOLATION",
            details={"field": "project_id"},
        )
    return clean


def _validate_non_neg_int(value: Any, field_name: str, *, minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            f"{field_name} must be an integer (bool not allowed).",
            reason="BAD_TYPE",
            details={"field": field_name},
        )
    if value < minimum:
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            f"{field_name} must be >= {minimum}.",
            reason="BAD_VALUE",
            details={"field": field_name},
        )
    return value


def _validate_idempotency_key(value: Any) -> str:
    if not isinstance(value, str):
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            "idempotency_key must be a string.",
            reason="BAD_TYPE",
            details={"field": "idempotency_key"},
        )
    if IDEMPOTENCY_KEY_RE.fullmatch(value) is None:
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            "idempotency_key must match ^[A-Za-z0-9._:-]{1,128}$.",
            reason="BAD_VALUE",
            details={"field": "idempotency_key"},
        )
    return value


def _build_afir_event(
    existing: list[dict[str, Any]],
    prev_hash: str,
    git_sha: str,
    body: dict[str, Any],
) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "event_id": f"af-{len(existing) + 1:06d}",
        "recorded_at_utc": datetime.now(UTC).isoformat(),
        "git_sha": git_sha,
        "prev_hash": prev_hash,
        **body,
    }


def _publish_response(event: dict[str, Any], *, idempotent_replay: bool, warnings: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {
        "event_id": event["event_id"],
        "project_id": event["project_id"],
        "afir_id": event["afir_id"],
        "revision": event["revision"],
        "parent_revision": event["parent_revision"],
        "content_hash": event["content_hash"],
        "event_sha256": event["event_sha256"],
        "validator_version": event["validator_version"],
        "review_state": event["review_state"],
        "recorded_at_utc": event["recorded_at_utc"],
        "idempotent_replay": idempotent_replay,
        "warnings": list(warnings) if warnings else [],
    }


def publish_afir(
    events_path: Path | str,
    *,
    project_id: str,
    document: dict[str, Any],
    expected_rev: int,
    idempotency_key: str,
    actor_context: dict[str, Any] | None = None,
    request_id: str | None = None,
    correlation_id: str | None = None,
) -> dict[str, Any]:
    """Validate and append an immutable AF-IR revision with CAS and AF-03 idempotency."""
    clean_project = _validate_project_id(project_id)
    exp_rev = _validate_non_neg_int(expected_rev, "expected_rev", minimum=0)
    clean_idem = _validate_idempotency_key(idempotency_key)
    actor = validate_actor_context(actor_context).to_dict()

    if not isinstance(document, dict):
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            "document must be a JSON object.",
            reason="BAD_TYPE",
            details={"field": "document"},
        )
    try:
        raw_bytes = len(canonical_json(document).encode("utf-8"))
    except (TypeError, ValueError) as exc:
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            f"document cannot be canonically serialized: {exc}",
            reason="BAD_VALUE",
            details={"field": "document"},
        ) from exc
    if raw_bytes > MAX_DOCUMENT_BYTES:
        raise AiForgeError(
            ErrorCode.RESOURCE_LIMIT,
            f"AF-IR document exceeds {MAX_DOCUMENT_BYTES} byte limit.",
            reason="LIMIT_EXCEEDED",
            details={"byte_length": raw_bytes, "max_bytes": MAX_DOCUMENT_BYTES},
        )

    parsed_doc, report = validate_afir(document)
    if parsed_doc is None or not report["valid"]:
        raise AiForgeError(
            ErrorCode.INVARIANT_VIOLATION,
            "AF-IR document failed validation and cannot be published.",
            reason="AFIR_INVALID",
            details=report,
        )

    doc_dict = parsed_doc.to_dict()
    content_hash = compute_afir_hash(parsed_doc)
    fingerprint = canonical_request_fingerprint(
        "afir_publish",
        clean_project,
        {
            "document": doc_dict,
            "expected_rev": exp_rev,
            "actor_context": actor,
        },
    )

    body: dict[str, Any] = {
        "event_type": "AFIR_PUBLISHED",
        "project_id": clean_project,
        "afir_id": doc_dict["afir_id"],
        "revision": exp_rev + 1,
        "parent_revision": exp_rev,
        "content_hash": content_hash,
        "validator_version": report["validator_version"],
        "review_state": "PENDING_HUMAN_REVIEW",
        "actor_context": actor,
        "idempotency_operation": "afir_publish",
        "idempotency_key": clean_idem,
        "request_fingerprint": fingerprint,
        "document": doc_dict,
    }
    if request_id is not None:
        body["request_id"] = request_id
    if correlation_id is not None:
        body["correlation_id"] = correlation_id

    def _replay(events: list[dict[str, Any]]) -> dict[str, Any] | None:
        for ev in events:
            if (
                ev.get("idempotency_operation") == "afir_publish"
                and ev.get("project_id") == clean_project
                and ev.get("idempotency_key") == clean_idem
            ):
                if ev.get("request_fingerprint") != fingerprint:
                    raise AiForgeError(
                        ErrorCode.DUPLICATE_REQUEST_MISMATCH,
                        "idempotency_key reused with a different AF-IR payload.",
                        reason="IDEMPOTENCY_FINGERPRINT_MISMATCH",
                        details={"project_id": clean_project},
                    )
                return ev
        return None

    def _validate(events: list[dict[str, Any]]) -> None:
        project_revs = [
            ev["revision"]
            for ev in events
            if ev.get("event_type") == "AFIR_PUBLISHED" and ev.get("project_id") == clean_project
        ]
        current_rev = max(project_revs) if project_revs else 0
        if exp_rev != current_rev:
            raise AiForgeError(
                ErrorCode.CONFLICT_STALE_REVISION,
                f"Expected revision {exp_rev}, but current revision for {clean_project} is {current_rev}.",
                reason="STALE_EXPECTED_REV",
                details={"expected_rev": exp_rev, "current_rev": current_rev, "project_id": clean_project},
            )

    event, replayed = append_chained_event(
        events_path,
        schema_version=SCHEMA_VERSION,
        supported_schemas=SUPPORTED_AFIR_SCHEMAS,
        hash_field="event_sha256",
        id_field="event_id",
        body=body,
        replay_fn=_replay,
        validate_fn=_validate,
        build_event_fn=_build_afir_event,
    )
    return _publish_response(event, idempotent_replay=replayed, warnings=report["warnings"])


def get_afir(
    events_path: Path | str,
    *,
    project_id: str,
    revision: int | None = None,
) -> dict[str, Any]:
    """Fetch a published AF-IR revision and verify both chain integrity and content_hash."""
    clean_project = _validate_project_id(project_id)
    target_rev = _validate_non_neg_int(revision, "revision", minimum=1) if revision is not None else None

    events = load_chained_events(
        events_path,
        supported_schemas=SUPPORTED_AFIR_SCHEMAS,
        hash_field="event_sha256",
        id_field="event_id",
    )
    proj_events = [
        ev
        for ev in events
        if ev.get("event_type") == "AFIR_PUBLISHED" and ev.get("project_id") == clean_project
    ]
    if not proj_events:
        raise AiForgeError(
            ErrorCode.NOT_FOUND,
            f"No AF-IR revisions found for project {clean_project!r}.",
            reason="RESOURCE_NOT_FOUND",
            details={"project_id": clean_project},
        )

    if target_rev is None:
        selected = max(proj_events, key=lambda ev: int(ev["revision"]))
    else:
        matches = [ev for ev in proj_events if ev.get("revision") == target_rev]
        if not matches:
            raise AiForgeError(
                ErrorCode.NOT_FOUND,
                f"AF-IR revision {target_rev} not found for project {clean_project!r}.",
                reason="RESOURCE_NOT_FOUND",
                details={"project_id": clean_project, "revision": target_rev},
            )
        selected = matches[-1]

    doc = selected.get("document")
    recorded_hash = selected.get("content_hash")
    try:
        actual_hash = compute_afir_hash(doc)
    except (TypeError, ValueError) as exc:
        raise AiForgeError(
            ErrorCode.INVARIANT_VIOLATION,
            f"Stored AF-IR document failed canonical hashing: {exc}",
            reason="HASH_MISMATCH",
        ) from exc
    if actual_hash != recorded_hash:
        raise AiForgeError(
            ErrorCode.INVARIANT_VIOLATION,
            "AF-IR content_hash mismatch detected.",
            reason="HASH_MISMATCH",
            details={"project_id": clean_project, "revision": selected.get("revision")},
        )

    return {
        "event_id": selected["event_id"],
        "project_id": selected["project_id"],
        "afir_id": selected["afir_id"],
        "revision": selected["revision"],
        "parent_revision": selected["parent_revision"],
        "content_hash": recorded_hash,
        "hash_verified": True,
        "event_sha256": selected["event_sha256"],
        "validator_version": selected["validator_version"],
        "review_state": selected["review_state"],
        "recorded_at_utc": selected["recorded_at_utc"],
        "document": doc,
    }
