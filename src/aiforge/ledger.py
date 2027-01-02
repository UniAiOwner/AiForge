"""Append-only hash-chained Claim-Evidence Ledger for AiForge v2.5 (pure stdlib).

Enforces epistemic maturity gates AND orthogonal human governance separation:
- `status` (CLAIM_STATUSES) tracks epistemic maturity only.
- `review_state` (REVIEW_STATES) tracks human governance only.
- Claims start at `review_state="DRAFT"`; attaching evidence forces `"PENDING_HUMAN_REVIEW"`.
- `PRIMARY_EXPERIMENT` requires mandatory `runs_path` + verified 64-hex lowercase run SHA-256.
- `reproduced_independently=True` and status promotions (except verified `FALSIFIED`
  `PRIMARY_EXPERIMENT` rejection) require a verified out-of-band `origin/main` receipt.
- Non-authoritative `agent_review_note` (max trust `host_reported`) never alters status/review_state.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from aiforge.canonical import canonical_request_fingerprint, canonical_sha256
from aiforge.contracts import (
    IDEMPOTENCY_KEY_RE,
    PROJECT_SCOPE_RE,
    AiForgeError,
    ErrorCode,
    redact_sensitive,
)
from aiforge.evidence import TrustTier
from aiforge.experiments import (
    append_chained_event,
    load_chained_events,
    read_runs,
)

SCHEMA_VERSION = "aiforge-ledger/0.2"
SUPPORTED_LEDGER_SCHEMAS = ("aiforge-ledger/0.1", "aiforge-ledger/0.2")
CLAIM_STATUSES = (
    "UNKNOWN",
    "PROPOSED",
    "EXPERIMENTAL",
    "VALIDATED",
    "REPRODUCED",
    "ESTABLISHED",
    "REJECTED",
)
REVIEW_STATES = (
    "DRAFT",
    "PENDING_HUMAN_REVIEW",
    "HUMAN_APPROVED",
    "HUMAN_REJECTED",
)
INITIAL_STATUSES = ("UNKNOWN", "PROPOSED")
EVIDENCE_DIRECTIONS = ("SUPPORT", "COUNTER", "METHOD_LIMITATION", "REPRODUCTION")
SOURCE_TIERS = (
    "PRIMARY_EXPERIMENT",
    "PEER_REVIEWED_PAPER",
    "PREPRINT",
    "CODE_REPO",
    "SECONDARY_SUMMARY",
    "HUMAN_NOTE",
)
_HEX64_LOWER_RE = re.compile(r"^[0-9a-f]{64}$")
_VERIFIED_TRUST_TIERS = frozenset(
    {
        TrustTier.TEST_EVIDENCE,
        TrustTier.FORMAL_PROOF_SCOPED,
        TrustTier.INDEPENDENTLY_VERIFIED,
    }
)
_NON_AUTHORITATIVE_TIERS = frozenset({TrustTier.UNVERIFIED, TrustTier.HOST_REPORTED})


def _require_non_empty(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            f"{name} must be a non-empty string.",
            reason="BAD_VALUE",
            details={"field": name},
        )
    return value.strip()


def _validate_scope(value: Any, field_name: str = "project_scope") -> str:
    if not isinstance(value, str) or not value.strip() or value.strip() == "*":
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            f"{field_name} must be an explicit non-wildcard scope.",
            reason="SCOPE_VIOLATION",
            details={"field": field_name},
        )
    scope = value.strip()
    if PROJECT_SCOPE_RE.fullmatch(scope) is None:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            f"Invalid {field_name} format.",
            reason="SCOPE_VIOLATION",
            details={"field": field_name},
        )
    return scope


def _validate_idempotency_key(value: str | None) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or IDEMPOTENCY_KEY_RE.fullmatch(value) is None:
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            "idempotency_key must match ^[A-Za-z0-9._:-]{1,128}$.",
            reason="BAD_VALUE",
            details={"field": "idempotency_key"},
        )
    return value


def _is_lower_sha256(value: Any) -> bool:
    return isinstance(value, str) and _HEX64_LOWER_RE.fullmatch(value) is not None


def _parse_utc_timestamp(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    raw = value.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if dt.tzinfo is None:
        return None
    return dt.astimezone(UTC)


def _collect_used_nonces(events: list[dict[str, Any]]) -> set[str]:
    nonces: set[str] = set()
    for ev in events:
        nonce = ev.get("nonce")
        if isinstance(nonce, str) and nonce.strip():
            nonces.add(nonce.strip())
    return nonces


def _make_replay_fn(
    operation: str,
    scope: str,
    idempotency_key: str | None,
    fingerprint: str | None,
):
    if idempotency_key is None or fingerprint is None:
        return None

    def _replay(events: list[dict[str, Any]]) -> dict[str, Any] | None:
        for ev in events:
            if (
                ev.get("idempotency_operation") == operation
                and ev.get("project_scope") == scope
                and ev.get("idempotency_key") == idempotency_key
            ):
                if ev.get("request_fingerprint") != fingerprint:
                    raise AiForgeError(
                        ErrorCode.DUPLICATE_REQUEST_MISMATCH,
                        "idempotency_key reused with a different request payload.",
                        reason="IDEMPOTENCY_FINGERPRINT_MISMATCH",
                        details={"operation": operation, "project_scope": scope},
                    )
                out = dict(ev)
                out["idempotent_replay"] = True
                return out
        return None

    return _replay


def _build_ledger_event(
    existing: list[dict[str, Any]],
    prev_hash: str,
    git_sha: str,
    body: dict[str, Any],
) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "event_id": f"ev-{len(existing) + 1:06d}",
        "recorded_at_utc": datetime.now(UTC).isoformat(),
        "git_sha": git_sha,
        "prev_hash": prev_hash,
        **body,
    }


def _materialize(events: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    claims: dict[str, dict[str, Any]] = {}
    for ev in events:
        etype = ev.get("event_type")
        cid = ev.get("claim_id")
        if etype == "CLAIM_REGISTERED":
            if cid in claims:
                raise AiForgeError(
                    ErrorCode.INVARIANT_VIOLATION,
                    f"Duplicate claim_id registration: {cid}",
                    reason="CHAIN_CORRUPT",
                )
            claims[cid] = {
                "claim_id": cid,
                "statement": ev["statement"],
                "domain": ev["domain"],
                "project_scope": ev["project_scope"],
                "falsification_criterion": ev["falsification_criterion"],
                "created_by": ev["created_by"],
                "status": ev["initial_status"],
                "review_state": ev.get("review_state", "DRAFT"),
                "evidence": [],
                "review_notes": [],
                "history": [
                    {
                        "event_id": ev["event_id"],
                        "event_type": etype,
                        "status": ev["initial_status"],
                        "review_state": ev.get("review_state", "DRAFT"),
                        "actor": ev["created_by"],
                        "recorded_at_utc": ev["recorded_at_utc"],
                    }
                ],
                "unacknowledged_counter_event_ids": [],
                "unacknowledged_counters": 0,
            }
        elif etype == "EVIDENCE_ADDED":
            if cid not in claims:
                raise AiForgeError(
                    ErrorCode.INVARIANT_VIOLATION,
                    f"Evidence references unknown claim_id: {cid}",
                    reason="CHAIN_CORRUPT",
                )
            rec = claims[cid]
            ev_entry = {
                "event_id": ev["event_id"],
                "direction": ev["direction"],
                "source_tier": ev["source_tier"],
                "source_ref": ev["source_ref"],
                "summary": ev["summary"],
                "uncertainty": ev["uncertainty"],
                "trust_level": ev.get("trust_level", "unverified"),
                "artifact_sha256": ev.get("artifact_sha256"),
                "experiment_run_sha256": ev.get("experiment_run_sha256"),
                "method": ev.get("method"),
                "environment": ev.get("environment"),
                "reproduced_independently": bool(ev.get("reproduced_independently", False)),
                "added_by": ev["added_by"],
                "recorded_at_utc": ev["recorded_at_utc"],
            }
            rec["evidence"].append(ev_entry)
            if ev.get("schema_version") == SCHEMA_VERSION or "review_state" in ev:
                rec["review_state"] = ev.get("review_state", "PENDING_HUMAN_REVIEW")
            if ev["direction"] == "COUNTER":
                rec["unacknowledged_counter_event_ids"].append(ev["event_id"])
                rec["unacknowledged_counters"] = len(rec["unacknowledged_counter_event_ids"])
        elif etype == "AGENT_REVIEW_NOTE":
            if cid not in claims:
                raise AiForgeError(
                    ErrorCode.INVARIANT_VIOLATION,
                    f"Review note references unknown claim_id: {cid}",
                    reason="CHAIN_CORRUPT",
                )
            rec = claims[cid]
            rec["review_notes"].append(
                {
                    "event_id": ev["event_id"],
                    "author": ev["author"],
                    "note": ev["note"],
                    "trust_level": ev.get("trust_level", "host_reported"),
                    "recorded_at_utc": ev["recorded_at_utc"],
                }
            )
        elif etype == "STATUS_CHANGED":
            if cid not in claims:
                raise AiForgeError(
                    ErrorCode.INVARIANT_VIOLATION,
                    f"Status change references unknown claim_id: {cid}",
                    reason="CHAIN_CORRUPT",
                )
            rec = claims[cid]
            rec["status"] = ev["new_status"]
            if "new_review_state" in ev:
                rec["review_state"] = ev["new_review_state"]
            ack_ids = ev.get("acknowledged_counter_event_ids")
            if isinstance(ack_ids, list) and ack_ids:
                ack_set = set(ack_ids)
                rec["unacknowledged_counter_event_ids"] = [
                    eid for eid in rec["unacknowledged_counter_event_ids"] if eid not in ack_set
                ]
                rec["unacknowledged_counters"] = len(rec["unacknowledged_counter_event_ids"])
            elif ev.get("acknowledge_counters"):
                # Legacy aiforge-ledger/0.1 replay compatibility only.
                rec["unacknowledged_counter_event_ids"] = []
                rec["unacknowledged_counters"] = 0
            rec["history"].append(
                {
                    "event_id": ev["event_id"],
                    "event_type": etype,
                    "status": ev["new_status"],
                    "review_state": rec["review_state"],
                    "actor": ev.get("reviewer") or ev.get("approver_login"),
                    "rationale": ev["rationale"],
                    "decision_id": ev.get("decision_id"),
                    "verification_mode": ev.get("verification_mode"),
                    "recorded_at_utc": ev["recorded_at_utc"],
                }
            )
        else:
            raise AiForgeError(
                ErrorCode.INVARIANT_VIOLATION,
                f"Unknown ledger event_type: {etype}",
                reason="CHAIN_CORRUPT",
            )
    return claims


def claim_subject_sha256(rec: dict[str, Any]) -> str:
    """Compute canonical SHA-256 of claim + evidence state bound by human approval receipts.

    Excludes non-authoritative `review_notes`, `history`, and mutable `review_state` so
    adding an agent note does not invalidate a receipt while adding/altering evidence does.
    """
    evidence_sorted = sorted(
        (
            {
                "event_id": e.get("event_id"),
                "direction": e.get("direction"),
                "source_tier": e.get("source_tier"),
                "source_ref": e.get("source_ref"),
                "summary": e.get("summary"),
                "uncertainty": e.get("uncertainty"),
                "trust_level": e.get("trust_level", "unverified"),
                "artifact_sha256": e.get("artifact_sha256"),
                "experiment_run_sha256": e.get("experiment_run_sha256"),
                "reproduced_independently": bool(e.get("reproduced_independently", False)),
                "added_by": e.get("added_by"),
            }
            for e in rec.get("evidence", [])
        ),
        key=lambda item: str(item.get("event_id", "")),
    )
    payload = {
        "claim_id": rec["claim_id"],
        "project_scope": rec["project_scope"],
        "statement": rec["statement"],
        "domain": rec["domain"],
        "falsification_criterion": rec["falsification_criterion"],
        "created_by": rec["created_by"],
        "status": rec["status"],
        "evidence": evidence_sorted,
        "unacknowledged_counter_event_ids": sorted(rec.get("unacknowledged_counter_event_ids", [])),
    }
    return canonical_sha256(payload)


def _verify_approval_receipt(
    receipt: Any,
    *,
    rec: dict[str, Any],
    used_nonces: set[str],
    expected_target_status: str | None = None,
    expected_action: str | None = None,
    require_counter_ack_match: bool = True,
) -> dict[str, Any]:
    if not isinstance(receipt, dict):
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Invalid approval receipt: expected object.",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    if receipt.get("verified_origin_main") is not True:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt is not verified from origin/main.",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    schema = receipt.get("schema_version")
    if schema is not None and schema != "aiforge-human-decision/1":
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            f"Unsupported approval receipt schema_version: {schema!r}.",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    approver = receipt.get("committer_login") or receipt.get("approver_login")
    decision_id = receipt.get("decision_id")
    nonce = receipt.get("nonce")
    if not isinstance(approver, str) or not approver.strip():
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt missing committer_login/approver_login.",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    if not isinstance(decision_id, str) or not decision_id.strip():
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt missing decision_id.",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    if not isinstance(nonce, str) or not nonce.strip():
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt missing nonce.",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    clean_nonce = nonce.strip()
    if clean_nonce in used_nonces:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt nonce has already been used.",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    expires_at = _parse_utc_timestamp(receipt.get("expires_at_utc"))
    if expires_at is None or expires_at <= datetime.now(UTC):
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt is missing, malformed, or expired.",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    claim_id_in_rcpt = receipt.get("claim_id")
    if claim_id_in_rcpt is not None and claim_id_in_rcpt != rec["claim_id"]:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt claim_id does not match target claim.",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    scope_in_rcpt = receipt.get("project_scope")
    if scope_in_rcpt is not None and scope_in_rcpt != rec["project_scope"]:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt project_scope does not match target claim.",
            reason="SCOPE_VIOLATION",
        )
    expected_subj = claim_subject_sha256(rec)
    if receipt.get("subject_sha256") != expected_subj:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt subject_sha256 does not match current claim/evidence hash.",
            reason="INVALID_APPROVAL_RECEIPT",
            details={"expected_subject_sha256": expected_subj},
        )
    if expected_target_status is not None and receipt.get("target_status") != expected_target_status:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt target_status does not match requested status.",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    if expected_action is not None:
        if receipt.get("target_action") != expected_action and not (
            expected_action == "REPRODUCTION" and receipt.get("target_status") == "REPRODUCED"
        ):
            raise AiForgeError(
                ErrorCode.POLICY_DENIED,
                f"Approval receipt does not authorize action {expected_action}.",
                reason="INVALID_APPROVAL_RECEIPT",
            )

    ack_ids = receipt.get("acknowledge_counter_event_ids", [])
    if not isinstance(ack_ids, list) or not all(isinstance(x, str) for x in ack_ids):
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt acknowledge_counter_event_ids must be a list of strings.",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    if len(ack_ids) != len(set(ack_ids)):
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt contains duplicate acknowledge_counter_event_ids.",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    if require_counter_ack_match:
        unack = sorted(rec["unacknowledged_counter_event_ids"])
        ack_sorted = sorted(ack_ids)
        if ack_sorted != unack:
            missing = sorted(set(unack) - set(ack_sorted))
            extra = sorted(set(ack_sorted) - set(unack))
            if missing:
                raise AiForgeError(
                    ErrorCode.EVIDENCE_INSUFFICIENT,
                    "Unacknowledged COUNTER evidence is not matched by approval receipt.",
                    reason="UNACKNOWLEDGED_COUNTER",
                    details={"missing_counter_event_ids": missing},
                )
            raise AiForgeError(
                ErrorCode.POLICY_DENIED,
                "Approval receipt references unknown or already-acknowledged counter IDs.",
                reason="INVALID_APPROVAL_RECEIPT",
                details={"extra_counter_event_ids": extra},
            )

    ver_mode = receipt.get("verification_class") or receipt.get("verification_mode") or "github_receipt_single_account"
    return {
        "decision_id": decision_id.strip(),
        "approver_login": approver.strip(),
        "nonce": clean_nonce,
        "acknowledge_counter_event_ids": sorted(ack_ids),
        "approval_receipt_digest": canonical_sha256(receipt),
        "verification_mode": str(ver_mode),
        "decision": str(receipt.get("decision", "APPROVE")).upper(),
    }


def load_events(ledger_path: Path | str) -> list[dict[str, Any]]:
    """Load and strictly verify ledger JSONL events (0.1 and 0.2)."""
    return load_chained_events(
        ledger_path,
        supported_schemas=SUPPORTED_LEDGER_SCHEMAS,
        hash_field="event_sha256",
        id_field="event_id",
        legacy_non_nfc_schemas=("aiforge-ledger/0.1",),
    )


def materialize_claims(ledger_path: Path | str) -> dict[str, dict[str, Any]]:
    return _materialize(load_events(ledger_path))


def used_nonces(ledger_path: Path | str) -> set[str]:
    """Return all approval receipt nonces already consumed in the ledger."""
    return _collect_used_nonces(load_events(ledger_path))


def register_claim(
    ledger_path: Path | str,
    *,
    claim_id: str,
    statement: str,
    domain: str,
    project_scope: str,
    falsification_criterion: str,
    created_by: str,
    initial_status: str = "PROPOSED",
    idempotency_key: str | None = None,
    request_id: str | None = None,
    correlation_id: str | None = None,
) -> dict[str, Any]:
    claim_id = _require_non_empty(claim_id, "claim_id")
    statement = _require_non_empty(statement, "statement")
    domain = _require_non_empty(domain, "domain")
    project_scope = _validate_scope(project_scope)
    falsification_criterion = _require_non_empty(falsification_criterion, "falsification_criterion")
    created_by = _require_non_empty(created_by, "created_by")
    idem_key = _validate_idempotency_key(idempotency_key)
    if initial_status not in INITIAL_STATUSES:
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            f"initial_status must be one of {INITIAL_STATUSES}, got {initial_status!r}",
            reason="BAD_VALUE",
            details={"field": "initial_status"},
        )

    body: dict[str, Any] = {
        "event_type": "CLAIM_REGISTERED",
        "claim_id": claim_id,
        "statement": statement,
        "domain": domain,
        "project_scope": project_scope,
        "falsification_criterion": falsification_criterion,
        "created_by": created_by,
        "initial_status": initial_status,
        "review_state": "DRAFT",
    }
    fingerprint: str | None = None
    if idem_key is not None:
        fingerprint = canonical_request_fingerprint("claim_register", project_scope, body)
        body["idempotency_operation"] = "claim_register"
        body["idempotency_key"] = idem_key
        body["request_fingerprint"] = fingerprint
    if request_id is not None:
        body["request_id"] = request_id
    if correlation_id is not None:
        body["correlation_id"] = correlation_id

    def _validate(events: list[dict[str, Any]]) -> None:
        if claim_id in _materialize(events):
            raise AiForgeError(
                ErrorCode.INVALID_ARGUMENT,
                f"claim_id already registered: {claim_id}",
                reason="BAD_VALUE",
                details={"claim_id": claim_id},
            )

    event, replayed = append_chained_event(
        ledger_path,
        schema_version=SCHEMA_VERSION,
        supported_schemas=SUPPORTED_LEDGER_SCHEMAS,
        hash_field="event_sha256",
        id_field="event_id",
        body=body,
        legacy_non_nfc_schemas=("aiforge-ledger/0.1",),
        replay_fn=_make_replay_fn("claim_register", project_scope, idem_key, fingerprint),
        validate_fn=_validate,
        build_event_fn=_build_ledger_event,
    )
    out = dict(event)
    out["idempotent_replay"] = replayed
    return out


def add_evidence(
    ledger_path: Path | str,
    *,
    claim_id: str,
    direction: str,
    source_tier: str,
    source_ref: str,
    summary: str,
    uncertainty: str,
    added_by: str,
    experiment_run_sha256: str | None = None,
    reproduced_independently: bool = False,
    runs_path: Path | str | None = None,
    project_scope: str | None = None,
    trust_level: str | None = None,
    artifact_sha256: str | None = None,
    method: str | None = None,
    environment: str | None = None,
    approval_receipt: dict[str, Any] | None = None,
    idempotency_key: str | None = None,
    request_id: str | None = None,
    correlation_id: str | None = None,
) -> dict[str, Any]:
    claim_id = _require_non_empty(claim_id, "claim_id")
    source_ref = _require_non_empty(source_ref, "source_ref")
    summary = _require_non_empty(summary, "summary")
    uncertainty = _require_non_empty(uncertainty, "uncertainty")
    added_by = _require_non_empty(added_by, "added_by")
    checked_scope = _validate_scope(project_scope) if project_scope is not None else None
    idem_key = _validate_idempotency_key(idempotency_key)

    if direction not in EVIDENCE_DIRECTIONS:
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            f"direction must be one of {EVIDENCE_DIRECTIONS}",
            reason="BAD_VALUE",
            details={"field": "direction"},
        )
    if source_tier not in SOURCE_TIERS:
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            f"source_tier must be one of {SOURCE_TIERS}",
            reason="BAD_VALUE",
            details={"field": "source_tier"},
        )
    if not isinstance(reproduced_independently, bool):
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            "reproduced_independently must be a bool.",
            reason="BAD_TYPE",
            details={"field": "reproduced_independently"},
        )

    # Resolve & enforce trust tier guards ported from phase3/service.py:336-341,442-453.
    default_tier = TrustTier.TEST_EVIDENCE.value if source_tier == "PRIMARY_EXPERIMENT" else TrustTier.UNVERIFIED.value
    requested_tier_str = default_tier if trust_level is None else trust_level
    try:
        tier = TrustTier(requested_tier_str)
    except ValueError as exc:
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            f"Invalid trust_level: {requested_tier_str!r}",
            reason="BAD_VALUE",
            details={"field": "trust_level"},
        ) from exc

    resolved_artifact_sha = artifact_sha256.strip() if isinstance(artifact_sha256, str) else artifact_sha256
    resolved_method = method.strip() if isinstance(method, str) else method
    resolved_env = environment.strip() if isinstance(environment, str) else environment

    # Enforce mandatory runs_path verification for PRIMARY_EXPERIMENT.
    matched_run: dict[str, Any] | None = None
    if source_tier == "PRIMARY_EXPERIMENT":
        if runs_path is None:
            raise AiForgeError(
                ErrorCode.EVIDENCE_INSUFFICIENT,
                "PRIMARY_EXPERIMENT requires runs_path for hash verification.",
                reason="MISSING_PRIMARY_EVIDENCE",
            )
        if not _is_lower_sha256(experiment_run_sha256):
            raise AiForgeError(
                ErrorCode.EVIDENCE_INSUFFICIENT,
                "PRIMARY_EXPERIMENT requires a valid 64-char lowercase hex experiment_run_sha256.",
                reason="MISSING_OR_INVALID_RUN_SHA256",
            )
        for run_rec in read_runs(Path(runs_path)):
            if run_rec.get("record_sha256") == experiment_run_sha256:
                matched_run = run_rec
                break
        if matched_run is None:
            raise AiForgeError(
                ErrorCode.EVIDENCE_INSUFFICIENT,
                "experiment_run_sha256 not found in verified runs.jsonl chain.",
                reason="MISSING_OR_INVALID_RUN_SHA256",
            )
        if resolved_artifact_sha is None:
            resolved_artifact_sha = experiment_run_sha256
        if not resolved_method:
            resolved_method = "aiforge_experiment_run"
        if not resolved_env:
            resolved_env = str(matched_run.get("scope_condition") or "local_cpu_only")
    elif experiment_run_sha256 is not None and not _is_lower_sha256(experiment_run_sha256):
        raise AiForgeError(
            ErrorCode.EVIDENCE_INSUFFICIENT,
            "experiment_run_sha256 must be a valid 64-char lowercase hex digest or None.",
            reason="MISSING_OR_INVALID_RUN_SHA256",
        )

    # Non-primary sources cannot self-assert verified/formal/test trust levels (service.py:336-341).
    if tier in _VERIFIED_TRUST_TIERS:
        if tier == TrustTier.INDEPENDENTLY_VERIFIED and approval_receipt is None:
            raise AiForgeError(
                ErrorCode.POLICY_DENIED,
                "independently_verified trust_level requires a verified human approval receipt.",
                reason="TRUST_TIER_DENIED",
                details={"trust_level": tier.value},
            )
        if source_tier != "PRIMARY_EXPERIMENT" and tier != TrustTier.INDEPENDENTLY_VERIFIED:
            raise AiForgeError(
                ErrorCode.POLICY_DENIED,
                "External source ingestion cannot self-assert verified trust levels.",
                reason="TRUST_TIER_DENIED",
                details={"trust_level": tier.value, "source_tier": source_tier},
            )
        # service.py:442-453: verified tiers require 64-hex lowercase SHA-256 + method + environment.
        if not _is_lower_sha256(resolved_artifact_sha):
            raise AiForgeError(
                ErrorCode.EVIDENCE_INSUFFICIENT,
                "Verified/formal/test trust levels require a 64-char lowercase SHA-256 artifact_sha256.",
                reason="MISSING_OR_INVALID_RUN_SHA256",
                details={"trust_level": tier.value},
            )
        if not resolved_method or not resolved_env:
            raise AiForgeError(
                ErrorCode.EVIDENCE_INSUFFICIENT,
                "method and environment are required for verified/formal/test evidence.",
                reason="MISSING_PRIMARY_EVIDENCE",
                details={"trust_level": tier.value},
            )

    if source_tier == "PEER_REVIEWED_PAPER" and not _is_lower_sha256(resolved_artifact_sha):
        raise AiForgeError(
            ErrorCode.EVIDENCE_INSUFFICIENT,
            "PEER_REVIEWED_PAPER requires a 64-char lowercase SHA-256 artifact_sha256.",
            reason="MISSING_PRIMARY_EVIDENCE",
            details={"source_tier": source_tier},
        )

    if reproduced_independently and direction != "REPRODUCTION":
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            "reproduced_independently=True is only valid with direction='REPRODUCTION'.",
            reason="BAD_VALUE",
            details={"field": "direction"},
        )
    if reproduced_independently and approval_receipt is None:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "reproduced_independently=True requires a verified origin/main approval receipt.",
            reason="HUMAN_APPROVAL_REQUIRED",
        )

    # Resolve target scope for AF-03 scoping before locking; re-verified inside lock.
    existing_preview = load_events(ledger_path)
    claims_preview = _materialize(existing_preview)
    if claim_id not in claims_preview:
        raise AiForgeError(
            ErrorCode.NOT_FOUND,
            f"Unknown claim_id: {claim_id}",
            reason="RESOURCE_NOT_FOUND",
            details={"claim_id": claim_id},
        )
    actual_scope = claims_preview[claim_id]["project_scope"]
    if checked_scope is not None and actual_scope != checked_scope:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Claim belongs to a different project_scope.",
            reason="SCOPE_VIOLATION",
            details={"claim_id": claim_id},
        )

    body: dict[str, Any] = {
        "event_type": "EVIDENCE_ADDED",
        "claim_id": claim_id,
        "project_scope": actual_scope,
        "direction": direction,
        "source_tier": source_tier,
        "source_ref": source_ref,
        "summary": summary,
        "uncertainty": uncertainty,
        "trust_level": tier.value,
        "artifact_sha256": resolved_artifact_sha,
        "experiment_run_sha256": experiment_run_sha256,
        "method": resolved_method,
        "environment": resolved_env,
        "reproduced_independently": reproduced_independently,
        "added_by": added_by,
        "review_state": "PENDING_HUMAN_REVIEW",
    }
    fingerprint: str | None = None
    if idem_key is not None:
        fingerprint = canonical_request_fingerprint("claim_add_evidence", actual_scope, body)
        body["idempotency_operation"] = "claim_add_evidence"
        body["idempotency_key"] = idem_key
        body["request_fingerprint"] = fingerprint
    if request_id is not None:
        body["request_id"] = request_id
    if correlation_id is not None:
        body["correlation_id"] = correlation_id

    def _validate(events: list[dict[str, Any]]) -> dict[str, Any] | None:
        claims = _materialize(events)
        if claim_id not in claims:
            raise AiForgeError(
                ErrorCode.NOT_FOUND,
                f"Unknown claim_id: {claim_id}",
                reason="RESOURCE_NOT_FOUND",
                details={"claim_id": claim_id},
            )
        rec = claims[claim_id]
        if checked_scope is not None and rec["project_scope"] != checked_scope:
            raise AiForgeError(
                ErrorCode.POLICY_DENIED,
                "Claim belongs to a different project_scope.",
                reason="SCOPE_VIOLATION",
                details={"claim_id": claim_id},
            )
        if reproduced_independently or tier == TrustTier.INDEPENDENTLY_VERIFIED:
            rcpt_meta = _verify_approval_receipt(
                approval_receipt,
                rec=rec,
                used_nonces=_collect_used_nonces(events),
                expected_action="REPRODUCTION" if reproduced_independently else None,
                require_counter_ack_match=False,
            )
            return {
                "decision_id": rcpt_meta["decision_id"],
                "approver_login": rcpt_meta["approver_login"],
                "nonce": rcpt_meta["nonce"],
                "approval_receipt_digest": rcpt_meta["approval_receipt_digest"],
                "verification_mode": rcpt_meta["verification_mode"],
            }
        return None

    event, replayed = append_chained_event(
        ledger_path,
        schema_version=SCHEMA_VERSION,
        supported_schemas=SUPPORTED_LEDGER_SCHEMAS,
        hash_field="event_sha256",
        id_field="event_id",
        body=body,
        legacy_non_nfc_schemas=("aiforge-ledger/0.1",),
        replay_fn=_make_replay_fn("claim_add_evidence", actual_scope, idem_key, fingerprint),
        validate_fn=_validate,
        build_event_fn=_build_ledger_event,
    )
    out = dict(event)
    out["idempotent_replay"] = replayed
    return out


def add_agent_review_note(
    ledger_path: Path | str,
    *,
    claim_id: str,
    note: str,
    author: str,
    project_scope: str | None = None,
    trust_level: str = TrustTier.HOST_REPORTED.value,
    idempotency_key: str | None = None,
    request_id: str | None = None,
    correlation_id: str | None = None,
) -> dict[str, Any]:
    """Record a non-authoritative agent review note (max trust host_reported; never alters state)."""
    claim_id = _require_non_empty(claim_id, "claim_id")
    note = _require_non_empty(note, "note")
    author = _require_non_empty(author, "author")
    checked_scope = _validate_scope(project_scope) if project_scope is not None else None
    idem_key = _validate_idempotency_key(idempotency_key)

    try:
        tier = TrustTier(trust_level)
    except ValueError as exc:
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            f"Invalid trust_level: {trust_level!r}",
            reason="BAD_VALUE",
            details={"field": "trust_level"},
        ) from exc
    if tier not in _NON_AUTHORITATIVE_TIERS:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "agent_review_note trust_level cannot exceed host_reported.",
            reason="TRUST_TIER_DENIED",
            details={"trust_level": tier.value},
        )

    existing_preview = load_events(ledger_path)
    claims_preview = _materialize(existing_preview)
    if claim_id not in claims_preview:
        raise AiForgeError(
            ErrorCode.NOT_FOUND,
            f"Unknown claim_id: {claim_id}",
            reason="RESOURCE_NOT_FOUND",
            details={"claim_id": claim_id},
        )
    actual_scope = claims_preview[claim_id]["project_scope"]
    if checked_scope is not None and actual_scope != checked_scope:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Claim belongs to a different project_scope.",
            reason="SCOPE_VIOLATION",
            details={"claim_id": claim_id},
        )

    body: dict[str, Any] = {
        "event_type": "AGENT_REVIEW_NOTE",
        "claim_id": claim_id,
        "project_scope": actual_scope,
        "author": author,
        "note": note,
        "trust_level": tier.value,
    }
    fingerprint: str | None = None
    if idem_key is not None:
        fingerprint = canonical_request_fingerprint("claim_review_note", actual_scope, body)
        body["idempotency_operation"] = "claim_review_note"
        body["idempotency_key"] = idem_key
        body["request_fingerprint"] = fingerprint
    if request_id is not None:
        body["request_id"] = request_id
    if correlation_id is not None:
        body["correlation_id"] = correlation_id

    def _validate(events: list[dict[str, Any]]) -> None:
        claims = _materialize(events)
        if claim_id not in claims:
            raise AiForgeError(
                ErrorCode.NOT_FOUND,
                f"Unknown claim_id: {claim_id}",
                reason="RESOURCE_NOT_FOUND",
                details={"claim_id": claim_id},
            )
        if checked_scope is not None and claims[claim_id]["project_scope"] != checked_scope:
            raise AiForgeError(
                ErrorCode.POLICY_DENIED,
                "Claim belongs to a different project_scope.",
                reason="SCOPE_VIOLATION",
                details={"claim_id": claim_id},
            )

    event, replayed = append_chained_event(
        ledger_path,
        schema_version=SCHEMA_VERSION,
        supported_schemas=SUPPORTED_LEDGER_SCHEMAS,
        hash_field="event_sha256",
        id_field="event_id",
        body=body,
        legacy_non_nfc_schemas=("aiforge-ledger/0.1",),
        replay_fn=_make_replay_fn("claim_review_note", actual_scope, idem_key, fingerprint),
        validate_fn=_validate,
        build_event_fn=_build_ledger_event,
    )
    out = dict(event)
    out["idempotent_replay"] = replayed
    return out


def transition_status(
    ledger_path: Path | str,
    *,
    claim_id: str,
    new_status: str,
    rationale: str,
    approval_receipt: dict[str, Any] | None = None,
    runs_path: Path | str | None = None,
    project_scope: str | None = None,
    idempotency_key: str | None = None,
    request_id: str | None = None,
    correlation_id: str | None = None,
) -> dict[str, Any]:
    """Transition epistemic claim status using a verified origin/main approval receipt.

    The sole non-receipt path is `new_status="REJECTED"` backed by a verified
    `FALSIFIED` `PRIMARY_EXPERIMENT` record present in `runs_path`.
    """
    claim_id = _require_non_empty(claim_id, "claim_id")
    rationale = _require_non_empty(rationale, "rationale")
    checked_scope = _validate_scope(project_scope) if project_scope is not None else None
    idem_key = _validate_idempotency_key(idempotency_key)
    if new_status not in CLAIM_STATUSES:
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            f"new_status must be one of {CLAIM_STATUSES}",
            reason="BAD_VALUE",
            details={"field": "new_status"},
        )

    verified_falsified_runs: set[str] = set()
    if runs_path is not None:
        for run_rec in read_runs(Path(runs_path)):
            if run_rec.get("verdict") == "FALSIFIED" and _is_lower_sha256(run_rec.get("record_sha256")):
                verified_falsified_runs.add(run_rec["record_sha256"])

    existing_preview = load_events(ledger_path)
    claims_preview = _materialize(existing_preview)
    if claim_id not in claims_preview:
        raise AiForgeError(
            ErrorCode.NOT_FOUND,
            f"Unknown claim_id: {claim_id}",
            reason="RESOURCE_NOT_FOUND",
            details={"claim_id": claim_id},
        )
    actual_scope = claims_preview[claim_id]["project_scope"]
    if checked_scope is not None and actual_scope != checked_scope:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Claim belongs to a different project_scope.",
            reason="SCOPE_VIOLATION",
            details={"claim_id": claim_id},
        )

    body: dict[str, Any] = {
        "event_type": "STATUS_CHANGED",
        "claim_id": claim_id,
        "project_scope": actual_scope,
        "new_status": new_status,
        "rationale": rationale,
    }
    fingerprint: str | None = None
    if idem_key is not None:
        fp_payload: dict[str, Any] = {
            "event_type": "STATUS_CHANGED",
            "claim_id": claim_id,
            "project_scope": actual_scope,
            "new_status": new_status,
            "rationale": rationale,
            "receipt_digest": canonical_sha256(approval_receipt) if isinstance(approval_receipt, dict) else None,
        }
        fingerprint = canonical_request_fingerprint("claim_transition", actual_scope, fp_payload)
        body["idempotency_operation"] = "claim_transition"
        body["idempotency_key"] = idem_key
        body["request_fingerprint"] = fingerprint
    if request_id is not None:
        body["request_id"] = request_id
    if correlation_id is not None:
        body["correlation_id"] = correlation_id

    def _validate(events: list[dict[str, Any]]) -> dict[str, Any] | None:
        claims = _materialize(events)
        if claim_id not in claims:
            raise AiForgeError(
                ErrorCode.NOT_FOUND,
                f"Unknown claim_id: {claim_id}",
                reason="RESOURCE_NOT_FOUND",
                details={"claim_id": claim_id},
            )
        rec = claims[claim_id]
        if checked_scope is not None and rec["project_scope"] != checked_scope:
            raise AiForgeError(
                ErrorCode.POLICY_DENIED,
                "Claim belongs to a different project_scope.",
                reason="SCOPE_VIOLATION",
                details={"claim_id": claim_id},
            )
        ev = rec["evidence"]

        falsified_by_run = any(
            e["source_tier"] == "PRIMARY_EXPERIMENT"
            and e.get("experiment_run_sha256") in verified_falsified_runs
            for e in ev
        )

        if approval_receipt is None:
            if new_status == "REJECTED" and falsified_by_run:
                return {
                    "reviewer": "aiforge-falsification-gate",
                    "new_review_state": "PENDING_HUMAN_REVIEW",
                    "acknowledged_counter_event_ids": [],
                    "verification_mode": "verified_falsified_run",
                }
            raise AiForgeError(
                ErrorCode.POLICY_DENIED,
                "Status transition requires a verified origin/main human approval receipt.",
                reason="HUMAN_APPROVAL_REQUIRED",
            )

        rcpt_meta = _verify_approval_receipt(
            approval_receipt,
            rec=rec,
            used_nonces=_collect_used_nonces(events),
            expected_target_status=new_status,
            require_counter_ack_match=True,
        )
        if rcpt_meta["decision"] == "REJECT" and new_status != "REJECTED":
            raise AiForgeError(
                ErrorCode.POLICY_DENIED,
                "REJECT receipt can only transition claim to REJECTED.",
                reason="INVALID_APPROVAL_RECEIPT",
            )

        # Enforce epistemic maturity gates ON TOP of verified human receipt.
        if new_status == "VALIDATED":
            if not any(e["direction"] == "SUPPORT" and e["source_tier"] == "PRIMARY_EXPERIMENT" for e in ev):
                raise AiForgeError(
                    ErrorCode.EVIDENCE_INSUFFICIENT,
                    "VALIDATED requires >=1 PRIMARY_EXPERIMENT SUPPORT evidence.",
                    reason="MISSING_PRIMARY_EVIDENCE",
                )
        elif new_status == "REPRODUCED":
            if not any(e["direction"] == "REPRODUCTION" and e["reproduced_independently"] for e in ev):
                raise AiForgeError(
                    ErrorCode.EVIDENCE_INSUFFICIENT,
                    "REPRODUCED requires >=1 independent REPRODUCTION evidence.",
                    reason="MISSING_PRIMARY_EVIDENCE",
                )
        elif new_status == "ESTABLISHED":
            qualifying_refs = {
                e["source_ref"]
                for e in ev
                if (e["direction"] == "SUPPORT" and e["source_tier"] == "PEER_REVIEWED_PAPER")
                or (e["direction"] == "REPRODUCTION" and e["reproduced_independently"])
            }
            if len(qualifying_refs) < 2:
                raise AiForgeError(
                    ErrorCode.EVIDENCE_INSUFFICIENT,
                    "ESTABLISHED requires >=2 distinct peer-reviewed or independent reproduction sources.",
                    reason="MISSING_PRIMARY_EVIDENCE",
                )
        elif new_status == "REJECTED":
            has_counter = any(e["direction"] == "COUNTER" for e in ev)
            if not has_counter and not falsified_by_run and rcpt_meta["decision"] != "REJECT":
                raise AiForgeError(
                    ErrorCode.EVIDENCE_INSUFFICIENT,
                    "REJECTED requires COUNTER evidence, a verified FALSIFIED run, or a REJECT decision receipt.",
                    reason="MISSING_PRIMARY_EVIDENCE",
                )

        return {
            "reviewer": rcpt_meta["approver_login"],
            "approver_login": rcpt_meta["approver_login"],
            "decision_id": rcpt_meta["decision_id"],
            "nonce": rcpt_meta["nonce"],
            "approval_receipt_digest": rcpt_meta["approval_receipt_digest"],
            "verification_mode": rcpt_meta["verification_mode"],
            "acknowledged_counter_event_ids": rcpt_meta["acknowledge_counter_event_ids"],
            "new_review_state": "HUMAN_REJECTED" if new_status == "REJECTED" else "HUMAN_APPROVED",
        }

    event, replayed = append_chained_event(
        ledger_path,
        schema_version=SCHEMA_VERSION,
        supported_schemas=SUPPORTED_LEDGER_SCHEMAS,
        hash_field="event_sha256",
        id_field="event_id",
        body=body,
        legacy_non_nfc_schemas=("aiforge-ledger/0.1",),
        replay_fn=_make_replay_fn("claim_transition", actual_scope, idem_key, fingerprint),
        validate_fn=_validate,
        build_event_fn=_build_ledger_event,
    )
    out = dict(event)
    out["idempotent_replay"] = replayed
    return out


def _format_claim_row(rec: dict[str, Any]) -> str:
    sup = sum(1 for e in rec["evidence"] if e["direction"] == "SUPPORT")
    ctr = sum(1 for e in rec["evidence"] if e["direction"] == "COUNTER")
    rep = sum(1 for e in rec["evidence"] if e["direction"] == "REPRODUCTION")
    stmt = rec["statement"].replace("\n", " ")
    if len(stmt) > 56:
        stmt = stmt[:53] + "..."
    return (
        f"{rec['claim_id']} | {rec['status']} | {rec.get('review_state', 'DRAFT')} "
        f"| {sup}/{ctr}/{rep} | {rec['project_scope']} | {stmt}"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AiForge Claim-Evidence Ledger CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="List materialized claims (<=10 lines)")
    p_list.add_argument("--ledger", type=Path, default=Path("ledger/claims.jsonl"))
    p_list.add_argument("--scope", default=None)
    p_list.add_argument("--limit", type=int, default=8)

    p_show = sub.add_parser("show", help="Show one claim and its evidence provenance")
    p_show.add_argument("claim_id")
    p_show.add_argument("--ledger", type=Path, default=Path("ledger/claims.jsonl"))

    p_verify = sub.add_parser("verify", help="Verify SHA-256 chain continuity")
    p_verify.add_argument("--ledger", type=Path, default=Path("ledger/claims.jsonl"))

    args = parser.parse_args(argv)
    try:
        if args.cmd == "verify":
            events = load_events(args.ledger)
            claims = _materialize(events)
            print(f"OK | events={len(events)} | claims={len(claims)} | path={args.ledger}")
            return 0
        if args.cmd == "list":
            claims = materialize_claims(args.ledger)
            rows = [
                rec for rec in claims.values()
                if args.scope is None or rec["project_scope"] == args.scope
            ]
            limit = max(1, min(args.limit, 8))
            print(
                "claim_id | status | review_state | sup/ctr/rep | scope | statement "
                f"(shown={min(len(rows), limit)}/{len(rows)})"
            )
            for rec in rows[:limit]:
                print(_format_claim_row(rec))
            return 0
        claims = materialize_claims(args.ledger)
        rec = claims.get(args.claim_id)
        if rec is None:
            print(f"NOT_FOUND | claim_id={args.claim_id}", file=sys.stderr)
            return 1
        print(json.dumps(rec, indent=2, ensure_ascii=False))
        return 0
    except AiForgeError as exc:
        print(f"ERROR | {exc.code.value} | {redact_sensitive(exc.message)}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
