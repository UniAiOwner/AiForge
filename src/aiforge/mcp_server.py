"""Pure-stdlib stdio JSON-RPC 2.0 MCP server for AiForge v2.5 (``aiforge-mcp/1.0``).

Exposes exactly 5 canonical underscore tools (aliases prohibited):
- ``aiforge_search`` (READ, scoped FTS5 + nonce-fenced snippets)
- ``aiforge_claim_record`` (WRITE, register_claim / add_evidence, AF-03 idempotent)
- ``aiforge_afir_validate`` (READ, pure-stdlib AF-IR v1 structural/semantic validation)
- ``aiforge_afir_publish`` (WRITE, CAS + AF-03 publish -> PENDING_HUMAN_REVIEW)
- ``aiforge_afir_get`` (READ, revision fetch with content_hash verification)

Safety invariants:
- ZERO subprocesses, ZERO ``approvals`` import, ZERO ``uniforge`` import.
- Inbound/outbound frames capped at 262,144 B (256 KiB); AF-IR docs <= 204,800 B.
- JSON depth <= 16, list length <= 64, query 1..256 chars / <= 32 tokens, limit 1..10.
- 5.0 s per-call timeout; strict bool-free types; runtime ``additionalProperties: false``.
- All errors sanitized and redacted via ``aiforge.contracts.redact_sensitive``.
"""

from __future__ import annotations

import json
import math
import signal
import sys
from pathlib import Path
from typing import Any

from aiforge import afir_store, ledger, search, validator
from aiforge.canonical import canonical_json
from aiforge.config import confine_path, resolve_data_dir
from aiforge.contracts import (
    IDEMPOTENCY_KEY_RE,
    PROJECT_SCOPE_RE,
    AiForgeError,
    ErrorCode,
    make_error_envelope,
    make_ok_envelope,
    redact_obj,
)
from aiforge.fencing import sanitize_control_chars

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "aiforge-mcp", "version": "0.1.0", "contract": "aiforge-mcp/1.0"}

MAX_INBOUND_BYTES = 262_144
MAX_OUTBOUND_BYTES = 262_144
MAX_DOCUMENT_BYTES = 204_800
MAX_JSON_DEPTH = 16
MAX_LIST_LEN = 64
MAX_QUERY_CHARS = 256
MAX_QUERY_TOKENS = 32
MAX_LIMIT = 10
DEFAULT_LIMIT = 5
MAX_ID_CHARS = 128
MAX_SHORT_STR_CHARS = 512
MAX_TEXT_CHARS = 4_000
CALL_TIMEOUT_SECONDS = 5.0

_FORBIDDEN_FLAGS = frozenset(
    {
        "allow_synthetic_unverified",
        "human_approved",
        "formal_proven",
        "reproduced_independently",
        "acknowledge_counters",
        "falsification_triggered",
        "override_policy",
    }
)
_CLAIM_ALLOWED_DIRECTIONS = frozenset({"SUPPORT", "COUNTER", "METHOD_LIMITATION"})
_CLAIM_ALLOWED_SOURCE_TIERS = frozenset(
    {"PRIMARY_EXPERIMENT", "PREPRINT", "CODE_REPO", "SECONDARY_SUMMARY", "HUMAN_NOTE"}
)
_CLAIM_INITIAL_STATUSES = frozenset({"UNKNOWN", "PROPOSED"})

_TRACE_KEYS = frozenset({"request_id", "correlation_id"})
_SEARCH_KEYS = frozenset({"project_scope", "query", "limit"}) | _TRACE_KEYS
_CLAIM_BASE_KEYS = frozenset({"action", "project_scope", "claim_id", "idempotency_key"}) | _TRACE_KEYS
_CLAIM_REGISTER_KEYS = _CLAIM_BASE_KEYS | frozenset(
    {"statement", "domain", "falsification_criterion", "created_by", "initial_status"}
)
_CLAIM_EVIDENCE_KEYS = _CLAIM_BASE_KEYS | frozenset(
    {
        "direction",
        "source_tier",
        "source_ref",
        "summary",
        "uncertainty",
        "added_by",
        "experiment_run_sha256",
        "artifact_sha256",
        "method",
        "environment",
    }
)
_AFIR_VALIDATE_KEYS = frozenset({"document"}) | _TRACE_KEYS
_AFIR_PUBLISH_KEYS = frozenset(
    {"project_id", "document", "expected_rev", "idempotency_key", "actor_context"}
) | _TRACE_KEYS
_AFIR_GET_KEYS = frozenset({"project_id", "revision"}) | _TRACE_KEYS

TOOLS: list[dict[str, Any]] = [
    {
        "name": "aiforge_search",
        "description": "Read-only scoped SQLite FTS5 search returning nonce-fenced untrusted snippets.",
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "project_scope": {"type": "string", "minLength": 1, "maxLength": 64},
                "query": {"type": "string", "minLength": 1, "maxLength": MAX_QUERY_CHARS},
                "limit": {"type": "integer", "minimum": 1, "maximum": MAX_LIMIT, "default": DEFAULT_LIMIT},
                "request_id": {"type": "string", "minLength": 1, "maxLength": MAX_ID_CHARS},
                "correlation_id": {"type": "string", "minLength": 1, "maxLength": MAX_ID_CHARS},
            },
            "required": ["project_scope", "query"],
        },
    },
    {
        "name": "aiforge_claim_record",
        "description": "Record a claim registration or evidence attachment in the append-only ledger (AF-03 idempotent).",
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "action": {"type": "string", "enum": ["register_claim", "add_evidence"]},
                "project_scope": {"type": "string", "minLength": 1, "maxLength": 64},
                "claim_id": {"type": "string", "minLength": 1, "maxLength": MAX_ID_CHARS},
                "idempotency_key": {"type": "string", "minLength": 1, "maxLength": MAX_ID_CHARS},
                "statement": {"type": "string", "minLength": 1, "maxLength": MAX_TEXT_CHARS},
                "domain": {"type": "string", "minLength": 1, "maxLength": MAX_SHORT_STR_CHARS},
                "falsification_criterion": {"type": "string", "minLength": 1, "maxLength": MAX_TEXT_CHARS},
                "created_by": {"type": "string", "minLength": 1, "maxLength": MAX_ID_CHARS},
                "initial_status": {"type": "string", "enum": ["UNKNOWN", "PROPOSED"]},
                "direction": {"type": "string", "enum": ["SUPPORT", "COUNTER", "METHOD_LIMITATION"]},
                "source_tier": {
                    "type": "string",
                    "enum": ["PRIMARY_EXPERIMENT", "PREPRINT", "CODE_REPO", "SECONDARY_SUMMARY", "HUMAN_NOTE"],
                },
                "source_ref": {"type": "string", "minLength": 1, "maxLength": MAX_SHORT_STR_CHARS},
                "summary": {"type": "string", "minLength": 1, "maxLength": MAX_TEXT_CHARS},
                "uncertainty": {"type": "string", "minLength": 1, "maxLength": MAX_TEXT_CHARS},
                "added_by": {"type": "string", "minLength": 1, "maxLength": MAX_ID_CHARS},
                "experiment_run_sha256": {"type": "string", "minLength": 64, "maxLength": 64},
                "artifact_sha256": {"type": "string", "minLength": 64, "maxLength": 64},
                "method": {"type": "string", "minLength": 1, "maxLength": MAX_SHORT_STR_CHARS},
                "environment": {"type": "string", "minLength": 1, "maxLength": MAX_SHORT_STR_CHARS},
                "request_id": {"type": "string", "minLength": 1, "maxLength": MAX_ID_CHARS},
                "correlation_id": {"type": "string", "minLength": 1, "maxLength": MAX_ID_CHARS},
            },
            "required": ["action", "project_scope", "claim_id", "idempotency_key"],
        },
    },
    {
        "name": "aiforge_afir_validate",
        "description": "Validate an AF-IR v1 document structurally and semantically (read-only; isError=false even if valid=false).",
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "document": {"type": "object"},
                "request_id": {"type": "string", "minLength": 1, "maxLength": MAX_ID_CHARS},
                "correlation_id": {"type": "string", "minLength": 1, "maxLength": MAX_ID_CHARS},
            },
            "required": ["document"],
        },
    },
    {
        "name": "aiforge_afir_publish",
        "description": "Validate and append an AF-IR v1 revision with CAS and AF-03 idempotency (forces PENDING_HUMAN_REVIEW).",
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "project_id": {"type": "string", "minLength": 1, "maxLength": 64},
                "document": {"type": "object"},
                "expected_rev": {"type": "integer", "minimum": 0},
                "idempotency_key": {"type": "string", "minLength": 1, "maxLength": MAX_ID_CHARS},
                "actor_context": {
                    "type": ["object", "null"],
                    "additionalProperties": False,
                    "properties": {
                        "kind": {"type": "string"},
                        "actor_id": {"type": "string"},
                    },
                },
                "request_id": {"type": "string", "minLength": 1, "maxLength": MAX_ID_CHARS},
                "correlation_id": {"type": "string", "minLength": 1, "maxLength": MAX_ID_CHARS},
            },
            "required": ["project_id", "document", "expected_rev", "idempotency_key"],
        },
    },
    {
        "name": "aiforge_afir_get",
        "description": "Fetch latest or pinned AF-IR v1 revision with content_hash verification.",
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "project_id": {"type": "string", "minLength": 1, "maxLength": 64},
                "revision": {"type": ["integer", "null"], "minimum": 1},
                "request_id": {"type": "string", "minLength": 1, "maxLength": MAX_ID_CHARS},
                "correlation_id": {"type": "string", "minLength": 1, "maxLength": MAX_ID_CHARS},
            },
            "required": ["project_id"],
        },
    },
]
_TOOL_NAMES = frozenset(t["name"] for t in TOOLS)


class _CallTimeoutError(Exception):
    pass


def _reject_nan_constant(token: str) -> Any:
    raise ValueError(f"Non-standard JSON constant not allowed: {token}")


def _strict_object_pairs_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, val in pairs:
        if key in out:
            raise ValueError(f"Duplicate JSON key: {key}")
        out[key] = val
    return out


def _check_depth(value: Any, max_depth: int = MAX_JSON_DEPTH) -> bool:
    """Iterative depth check; returns False if nesting exceeds max_depth."""
    stack: list[tuple[Any, int]] = [(value, 1 if isinstance(value, (dict, list)) else 0)]
    while stack:
        item, depth = stack.pop()
        if depth > max_depth:
            return False
        if isinstance(item, dict):
            for child in item.values():
                if isinstance(child, (dict, list)):
                    stack.append((child, depth + 1))
        elif isinstance(item, list):
            for child in item:
                if isinstance(child, (dict, list)):
                    stack.append((child, depth + 1))
    return True


def _check_list_lengths(value: Any, max_len: int = MAX_LIST_LEN) -> None:
    """Iterative list-length guard raising RESOURCE_LIMIT/LIMIT_EXCEEDED."""
    stack: list[Any] = [value]
    while stack:
        item = stack.pop()
        if isinstance(item, list):
            if len(item) > max_len:
                raise AiForgeError(
                    ErrorCode.RESOURCE_LIMIT,
                    f"List exceeds maximum length of {max_len}.",
                    reason="LIMIT_EXCEEDED",
                    details={"length": len(item), "max_length": max_len},
                )
            stack.extend(item)
        elif isinstance(item, dict):
            stack.extend(item.values())


def _jsonrpc_error(msg_id: Any, code: int, message: str) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": msg_id,
        "error": {"code": code, "message": message},
    }


def _safe_id(msg: dict[str, Any]) -> str | int | float | None:
    msg_id = msg.get("id")
    if isinstance(msg_id, bool):
        return None
    if isinstance(msg_id, (str, int, float, type(None))):
        if isinstance(msg_id, float) and not math.isfinite(msg_id):
            return None
        return msg_id
    return None


def _reject_unknown_keys(args: dict[str, Any], allowed: frozenset[str]) -> None:
    extra = sorted(set(args.keys()) - allowed)
    if extra:
        forbidden_hit = [k for k in extra if k in _FORBIDDEN_FLAGS]
        detail_msg = (
            f"Forbidden or unknown arguments: {', '.join(extra)}"
            if forbidden_hit
            else f"Unknown arguments: {', '.join(extra)}"
        )
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            detail_msg,
            reason="UNKNOWN_ARGUMENT",
            details={"unknown": extra},
        )


def _require_str(
    args: dict[str, Any],
    key: str,
    *,
    max_len: int = MAX_SHORT_STR_CHARS,
    min_len: int = 1,
    allow_whitespace_only: bool = False,
) -> str:
    if key not in args:
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            f"Missing required argument: {key}",
            reason="BAD_VALUE",
            details={"field": key},
        )
    val = args[key]
    if not isinstance(val, str):
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            f"{key} must be a string.",
            reason="BAD_TYPE",
            details={"field": key},
        )
    if len(val) > max_len:
        raise AiForgeError(
            ErrorCode.RESOURCE_LIMIT,
            f"{key} exceeds {max_len} characters.",
            reason="LIMIT_EXCEEDED",
            details={"field": key, "max_length": max_len},
        )
    if len(val) < min_len or (not allow_whitespace_only and not val.strip()):
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            f"{key} must be a non-empty string.",
            reason="BAD_VALUE",
            details={"field": key},
        )
    return val


def _optional_str(
    args: dict[str, Any],
    key: str,
    *,
    max_len: int = MAX_SHORT_STR_CHARS,
) -> str | None:
    if key not in args or args[key] is None:
        return None
    return _require_str(args, key, max_len=max_len)


def _require_scope(args: dict[str, Any], key: str = "project_scope") -> str:
    if key not in args:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            f"{key} is required and must be a single valid scope.",
            reason="SCOPE_VIOLATION",
            details={"field": key},
        )
    val = args[key]
    if not isinstance(val, str) or not val or val == "*" or PROJECT_SCOPE_RE.fullmatch(val) is None:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            f"{key} must be an explicit non-wildcard identifier.",
            reason="SCOPE_VIOLATION",
            details={"field": key},
        )
    return val


def _require_idempotency_key(args: dict[str, Any]) -> str:
    key = _require_str(args, "idempotency_key", max_len=MAX_ID_CHARS)
    if IDEMPOTENCY_KEY_RE.fullmatch(key) is None:
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            "idempotency_key must match ^[A-Za-z0-9._:-]{1,128}$.",
            reason="BAD_VALUE",
            details={"field": "idempotency_key"},
        )
    return key


def _require_strict_int(
    args: dict[str, Any],
    key: str,
    *,
    min_value: int,
    max_value: int | None = None,
    over_max_code: ErrorCode = ErrorCode.RESOURCE_LIMIT,
) -> int:
    if key not in args:
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            f"Missing required integer argument: {key}",
            reason="BAD_VALUE",
            details={"field": key},
        )
    val = args[key]
    if isinstance(val, bool) or not isinstance(val, int):
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            f"{key} must be an integer (bool not allowed).",
            reason="BAD_TYPE",
            details={"field": key},
        )
    if val < min_value:
        raise AiForgeError(
            over_max_code if over_max_code == ErrorCode.RESOURCE_LIMIT else ErrorCode.INVALID_ARGUMENT,
            f"{key} must be >= {min_value}.",
            reason="LIMIT_EXCEEDED" if over_max_code == ErrorCode.RESOURCE_LIMIT else "BAD_VALUE",
            details={"field": key},
        )
    if max_value is not None and val > max_value:
        raise AiForgeError(
            over_max_code,
            f"{key} must be <= {max_value}.",
            reason="LIMIT_EXCEEDED" if over_max_code == ErrorCode.RESOURCE_LIMIT else "BAD_VALUE",
            details={"field": key, "max_value": max_value},
        )
    return val


def _require_document(args: dict[str, Any]) -> dict[str, Any]:
    if "document" not in args:
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            "Missing required argument: document",
            reason="BAD_VALUE",
            details={"field": "document"},
        )
    doc = args["document"]
    if not isinstance(doc, dict):
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            "document must be a JSON object.",
            reason="BAD_TYPE",
            details={"field": "document"},
        )
    _check_list_lengths(doc)
    try:
        size = len(canonical_json(doc).encode("utf-8"))
    except (TypeError, ValueError) as exc:
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            f"document cannot be canonically serialized: {exc}",
            reason="BAD_VALUE",
            details={"field": "document"},
        ) from exc
    if size > MAX_DOCUMENT_BYTES:
        raise AiForgeError(
            ErrorCode.RESOURCE_LIMIT,
            f"AF-IR document exceeds {MAX_DOCUMENT_BYTES} byte limit.",
            reason="LIMIT_EXCEEDED",
            details={"byte_length": size, "max_bytes": MAX_DOCUMENT_BYTES},
        )
    return doc


def _extract_trace_ids(args: dict[str, Any]) -> tuple[str | None, str | None]:
    req_id = _optional_str(args, "request_id", max_len=MAX_ID_CHARS)
    corr_id = _optional_str(args, "correlation_id", max_len=MAX_ID_CHARS)
    return req_id, corr_id


def _handle_search(args: dict[str, Any], data_dir: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    _reject_unknown_keys(args, _SEARCH_KEYS)
    req_id, corr_id = _extract_trace_ids(args)
    scope = _require_scope(args, "project_scope")
    query = _require_str(args, "query", max_len=MAX_QUERY_CHARS)
    if "limit" in args:
        limit = _require_strict_int(args, "limit", min_value=1, max_value=MAX_LIMIT)
    else:
        limit = DEFAULT_LIMIT
    db_path = confine_path(data_dir, "search.db")
    raw_hits = search.search(
        query,
        project_scope=scope,
        db_path=db_path,
        limit=limit,
        require_scope=True,
        max_limit=MAX_LIMIT,
        data_root=data_dir,
        deadline_sec=CALL_TIMEOUT_SECONDS,
    )
    hits = [
        {
            "rank": h["rank"],
            "doc_id": h["doc_id"],
            "project_scope": h["project_scope"],
            "score": h["score"],
            "title": h["title"],
            "source_ref": h["source_ref"],
            "date": h["date"],
            "has_tacit_signal": h["has_tacit_signal"],
            "fenced_snippet": h["fenced_snippet"],
        }
        for h in raw_hits
    ]
    payload = redact_obj(
        {
            "hits": hits,
            "total_returned": len(hits),
            "scope": scope,
            "truncated": len(hits) == limit,
        }
    )
    return payload, {"request_id": req_id, "correlation_id": corr_id, "checks": ["scope_check", "readonly_fts5", "fencing"]}


def _handle_claim_record(args: dict[str, Any], data_dir: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    # Reject globally forbidden flags before branching on action.
    forbidden = sorted(set(args.keys()) & _FORBIDDEN_FLAGS)
    if forbidden:
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            f"Forbidden arguments: {', '.join(forbidden)}",
            reason="UNKNOWN_ARGUMENT",
            details={"unknown": forbidden},
        )
    if "action" not in args:
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            "Missing required argument: action",
            reason="BAD_VALUE",
            details={"field": "action"},
        )
    action = args["action"]
    if action not in ("register_claim", "add_evidence"):
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            "action must be 'register_claim' or 'add_evidence'.",
            reason="BAD_VALUE",
            details={"field": "action"},
        )
    if action == "register_claim":
        _reject_unknown_keys(args, _CLAIM_REGISTER_KEYS)
    else:
        _reject_unknown_keys(args, _CLAIM_EVIDENCE_KEYS)

    req_id, corr_id = _extract_trace_ids(args)
    scope = _require_scope(args, "project_scope")
    claim_id = _require_str(args, "claim_id", max_len=MAX_ID_CHARS)
    idem_key = _require_idempotency_key(args)
    ledger_path = confine_path(data_dir, "ledger/claims.jsonl")

    if action == "register_claim":
        statement = _require_str(args, "statement", max_len=MAX_TEXT_CHARS)
        domain = _require_str(args, "domain", max_len=MAX_SHORT_STR_CHARS)
        falsification_criterion = _require_str(args, "falsification_criterion", max_len=MAX_TEXT_CHARS)
        created_by = _optional_str(args, "created_by", max_len=MAX_ID_CHARS) or "antigravity"
        initial_status = _optional_str(args, "initial_status", max_len=32) or "PROPOSED"
        if initial_status not in _CLAIM_INITIAL_STATUSES:
            raise AiForgeError(
                ErrorCode.INVALID_ARGUMENT,
                f"initial_status must be one of {sorted(_CLAIM_INITIAL_STATUSES)}.",
                reason="BAD_VALUE",
                details={"field": "initial_status"},
            )
        ev = ledger.register_claim(
            ledger_path,
            claim_id=claim_id,
            statement=statement,
            domain=domain,
            project_scope=scope,
            falsification_criterion=falsification_criterion,
            created_by=created_by,
            initial_status=initial_status,
            idempotency_key=idem_key,
            request_id=req_id,
            correlation_id=corr_id,
        )
        payload = {
            "event_id": ev["event_id"],
            "claim_id": ev["claim_id"],
            "action": action,
            "status": ev["initial_status"],
            "review_state": ev["review_state"],
            "event_sha256": ev["event_sha256"],
            "idempotent_replay": bool(ev.get("idempotent_replay", False)),
        }
        return payload, {"request_id": req_id, "correlation_id": corr_id, "resource_id": claim_id, "checks": ["af03_idempotency", "ledger_chain"]}

    direction = _require_str(args, "direction", max_len=32)
    if direction not in _CLAIM_ALLOWED_DIRECTIONS:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED if direction == "REPRODUCTION" else ErrorCode.INVALID_ARGUMENT,
            f"direction must be one of {sorted(_CLAIM_ALLOWED_DIRECTIONS)}.",
            reason="HUMAN_APPROVAL_REQUIRED" if direction == "REPRODUCTION" else "BAD_VALUE",
            details={"field": "direction"},
        )
    source_tier = _require_str(args, "source_tier", max_len=32)
    if source_tier not in _CLAIM_ALLOWED_SOURCE_TIERS:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED if source_tier == "PEER_REVIEWED_PAPER" else ErrorCode.INVALID_ARGUMENT,
            f"source_tier must be one of {sorted(_CLAIM_ALLOWED_SOURCE_TIERS)}.",
            reason="TRUST_TIER_DENIED" if source_tier == "PEER_REVIEWED_PAPER" else "BAD_VALUE",
            details={"field": "source_tier"},
        )
    source_ref = _require_str(args, "source_ref", max_len=MAX_SHORT_STR_CHARS)
    raw_summary = _require_str(args, "summary", max_len=MAX_TEXT_CHARS)
    uncertainty = _require_str(args, "uncertainty", max_len=MAX_TEXT_CHARS)
    added_by = _optional_str(args, "added_by", max_len=MAX_ID_CHARS) or "antigravity"
    run_sha = _optional_str(args, "experiment_run_sha256", max_len=64)
    artifact_sha = _optional_str(args, "artifact_sha256", max_len=64)
    method = _optional_str(args, "method", max_len=MAX_SHORT_STR_CHARS)
    environment = _optional_str(args, "environment", max_len=MAX_SHORT_STR_CHARS)
    clean_summary = sanitize_control_chars(raw_summary)
    if not clean_summary.strip():
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            "summary must be a non-empty string after sanitization.",
            reason="BAD_VALUE",
            details={"field": "summary"},
        )
    runs_path = confine_path(data_dir, "runs.jsonl")

    ev = ledger.add_evidence(
        ledger_path,
        claim_id=claim_id,
        direction=direction,
        source_tier=source_tier,
        source_ref=source_ref,
        summary=clean_summary,
        uncertainty=uncertainty,
        added_by=added_by,
        experiment_run_sha256=run_sha,
        runs_path=runs_path,
        project_scope=scope,
        artifact_sha256=artifact_sha,
        method=method,
        environment=environment,
        idempotency_key=idem_key,
        request_id=req_id,
        correlation_id=corr_id,
    )
    claim_state = ledger.materialize_claims(ledger_path)[claim_id]
    payload = {
        "event_id": ev["event_id"],
        "claim_id": claim_id,
        "action": action,
        "status": claim_state["status"],
        "review_state": ev["review_state"],
        "event_sha256": ev["event_sha256"],
        "idempotent_replay": bool(ev.get("idempotent_replay", False)),
    }
    return payload, {"request_id": req_id, "correlation_id": corr_id, "resource_id": claim_id, "checks": ["af03_idempotency", "runs_sha256_gate", "fencing"]}


def _handle_afir_validate(args: dict[str, Any], _data_dir: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    _reject_unknown_keys(args, _AFIR_VALIDATE_KEYS)
    req_id, corr_id = _extract_trace_ids(args)
    document = _require_document(args)
    _doc, report = validator.validate_afir(document)
    return report, {"request_id": req_id, "correlation_id": corr_id, "checks": ["afir_structural", "afir_semantic"]}


def _handle_afir_publish(args: dict[str, Any], data_dir: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    _reject_unknown_keys(args, _AFIR_PUBLISH_KEYS)
    req_id, corr_id = _extract_trace_ids(args)
    project_id = _require_scope(args, "project_id")
    document = _require_document(args)
    expected_rev = _require_strict_int(
        args, "expected_rev", min_value=0, over_max_code=ErrorCode.INVALID_ARGUMENT
    )
    idem_key = _require_idempotency_key(args)
    actor_context = args.get("actor_context")
    if actor_context is not None and not isinstance(actor_context, dict):
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            "actor_context must be an object or null.",
            reason="BAD_TYPE",
            details={"field": "actor_context"},
        )
    events_path = confine_path(data_dir, "afir/events.jsonl")
    res = afir_store.publish_afir(
        events_path,
        project_id=project_id,
        document=document,
        expected_rev=expected_rev,
        idempotency_key=idem_key,
        actor_context=actor_context,
        request_id=req_id,
        correlation_id=corr_id,
    )
    return res, {
        "request_id": req_id,
        "correlation_id": corr_id,
        "resource_id": res["afir_id"],
        "revision": res["revision"],
        "checks": ["afir_validation", "cas_revision", "af03_idempotency"],
    }


def _handle_afir_get(args: dict[str, Any], data_dir: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    _reject_unknown_keys(args, _AFIR_GET_KEYS)
    req_id, corr_id = _extract_trace_ids(args)
    project_id = _require_scope(args, "project_id")
    revision: int | None = None
    if "revision" in args and args["revision"] is not None:
        revision = _require_strict_int(
            args, "revision", min_value=1, over_max_code=ErrorCode.INVALID_ARGUMENT
        )
    events_path = confine_path(data_dir, "afir/events.jsonl")
    res = afir_store.get_afir(events_path, project_id=project_id, revision=revision)
    return res, {
        "request_id": req_id,
        "correlation_id": corr_id,
        "resource_id": res["afir_id"],
        "revision": res["revision"],
        "checks": ["chain_verify", "content_hash_verify"],
    }


_HANDLERS = {
    "aiforge_search": _handle_search,
    "aiforge_claim_record": _handle_claim_record,
    "aiforge_afir_validate": _handle_afir_validate,
    "aiforge_afir_publish": _handle_afir_publish,
    "aiforge_afir_get": _handle_afir_get,
}


def _tool_error_response(
    msg_id: Any,
    error: AiForgeError | ErrorCode,
    message: str | None = None,
    *,
    reason: str | None = None,
    retryable: bool | None = None,
    details: dict[str, Any] | None = None,
    request_id: str | None = None,
    correlation_id: str | None = None,
) -> dict[str, Any]:
    env = make_error_envelope(
        error,
        message,
        reason=reason,
        retryable=retryable,
        details=details,
        request_id=request_id,
        correlation_id=correlation_id,
    )
    return {
        "jsonrpc": "2.0",
        "id": msg_id,
        "result": {
            "content": [{"type": "text", "text": json.dumps(env, ensure_ascii=False, allow_nan=False)}],
            "structuredContent": env,
            "isError": True,
        },
    }


def _run_with_timeout(seconds: float, fn, *args, **kwargs):
    def _alarm_handler(_signum: int, _frame: Any) -> None:
        raise _CallTimeoutError()

    if not hasattr(signal, "setitimer"):
        return fn(*args, **kwargs)
    prev_handler = signal.getsignal(signal.SIGALRM)
    prev_timer = signal.setitimer(signal.ITIMER_REAL, 0.0)
    try:
        signal.signal(signal.SIGALRM, _alarm_handler)
        signal.setitimer(signal.ITIMER_REAL, seconds)
        return fn(*args, **kwargs)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0.0)
        signal.signal(signal.SIGALRM, prev_handler)
        if prev_timer != (0.0, 0.0):
            signal.setitimer(signal.ITIMER_REAL, prev_timer[0], prev_timer[1])


def _enforce_outbound_cap(msg_id: Any, resp: dict[str, Any]) -> bytes:
    encoded = (json.dumps(resp, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
    if len(encoded) <= MAX_OUTBOUND_BYTES:
        return encoded
    fallback = _tool_error_response(
        msg_id,
        ErrorCode.RESOURCE_LIMIT,
        f"Response exceeds {MAX_OUTBOUND_BYTES} byte outbound frame limit.",
        reason="LIMIT_EXCEEDED",
        retryable=False,
        details={"max_bytes": MAX_OUTBOUND_BYTES},
    )
    return (json.dumps(fallback, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def _handle_rpc(msg: Any) -> dict[str, Any] | None:
    if not isinstance(msg, dict):
        return _jsonrpc_error(None, -32600, "Invalid Request")
    if not _check_depth(msg, MAX_JSON_DEPTH):
        return _jsonrpc_error(_safe_id(msg), -32600, "Invalid Request: nesting depth exceeded")
    msg_id = _safe_id(msg)
    if msg.get("jsonrpc") != "2.0":
        return _jsonrpc_error(msg_id, -32600, "Invalid Request: jsonrpc must be '2.0'")
    method = msg.get("method")
    if not isinstance(method, str) or not method:
        return _jsonrpc_error(msg_id, -32600, "Invalid Request")
    if "params" in msg and msg["params"] is not None and not isinstance(msg["params"], dict):
        return _jsonrpc_error(msg_id, -32602, "Invalid params")

    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": SERVER_INFO,
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = msg.get("params")
        if not isinstance(params, dict):
            return _jsonrpc_error(msg_id, -32602, "Invalid params")
        name = params.get("name")
        if not isinstance(name, str) or not name:
            return _jsonrpc_error(msg_id, -32602, "Invalid params: tool name must be a string")
        if "arguments" in params:
            args = params["arguments"]
            if not isinstance(args, dict):
                return _jsonrpc_error(msg_id, -32602, "Invalid params: arguments must be an object")
        else:
            args = {}
        if name not in _TOOL_NAMES:
            return _tool_error_response(
                msg_id,
                ErrorCode.NOT_FOUND,
                f"Unknown tool: {name}",
                reason="UNKNOWN_TOOL",
                retryable=False,
            )

        req_id = args.get("request_id") if isinstance(args.get("request_id"), str) else None
        corr_id = args.get("correlation_id") if isinstance(args.get("correlation_id"), str) else None
        try:
            _check_list_lengths(args)
            data_dir = resolve_data_dir()
            handler = _HANDLERS[name]
            payload, meta = _run_with_timeout(CALL_TIMEOUT_SECONDS, handler, args, data_dir)
            env = make_ok_envelope(
                payload,
                request_id=meta.get("request_id"),
                correlation_id=meta.get("correlation_id"),
                resource_id=meta.get("resource_id"),
                revision=meta.get("revision"),
                checks=meta.get("checks"),
            )
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(env, ensure_ascii=False, allow_nan=False)}],
                    "structuredContent": env,
                    "isError": False,
                },
            }
        except _CallTimeoutError:
            return _tool_error_response(
                msg_id,
                ErrorCode.TEMPORARY_UNAVAILABLE,
                f"Tool call exceeded {CALL_TIMEOUT_SECONDS}s timeout.",
                reason="TIMEOUT",
                retryable=True,
                request_id=req_id,
                correlation_id=corr_id,
            )
        except AiForgeError as exc:
            return _tool_error_response(
                msg_id,
                exc,
                request_id=req_id,
                correlation_id=corr_id,
            )
        except Exception:
            return _tool_error_response(
                msg_id,
                ErrorCode.INTERNAL_ERROR,
                "Internal server error",
                reason="UNEXPECTED_ERROR",
                retryable=False,
                request_id=req_id,
                correlation_id=corr_id,
            )
    return _jsonrpc_error(msg_id, -32601, f"Method not found: {method}")


def _drain_oversized_line(stream) -> None:
    while True:
        chunk = stream.readline(MAX_INBOUND_BYTES)
        if not chunk or chunk.endswith(b"\n"):
            break


def main() -> None:
    stdin_buf = sys.stdin.buffer
    stdout_buf = sys.stdout.buffer
    while True:
        raw_line = stdin_buf.readline(MAX_INBOUND_BYTES + 1)
        if not raw_line:
            break
        if len(raw_line) > MAX_INBOUND_BYTES and not raw_line.endswith(b"\n"):
            _drain_oversized_line(stdin_buf)
            err = _jsonrpc_error(None, -32600, "Invalid Request: frame exceeds 262144 bytes")
            stdout_buf.write(_enforce_outbound_cap(None, err))
            stdout_buf.flush()
            continue
        stripped_bytes = raw_line.rstrip(b"\r\n")
        if len(stripped_bytes) > MAX_INBOUND_BYTES:
            err = _jsonrpc_error(None, -32600, "Invalid Request: frame exceeds 262144 bytes")
            stdout_buf.write(_enforce_outbound_cap(None, err))
            stdout_buf.flush()
            continue
        if not stripped_bytes.strip():
            continue
        try:
            text = stripped_bytes.decode("utf-8", errors="strict")
            msg = json.loads(
                text,
                parse_constant=_reject_nan_constant,
                object_pairs_hook=_strict_object_pairs_hook,
            )
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
            err = _jsonrpc_error(None, -32700, "Parse error")
            stdout_buf.write(_enforce_outbound_cap(None, err))
            stdout_buf.flush()
            continue
        except RecursionError:
            err = _jsonrpc_error(None, -32600, "Invalid Request: nesting depth exceeded")
            stdout_buf.write(_enforce_outbound_cap(None, err))
            stdout_buf.flush()
            continue
        resp = _handle_rpc(msg)
        if resp is not None:
            stdout_buf.write(_enforce_outbound_cap(_safe_id(msg) if isinstance(msg, dict) else None, resp))
            stdout_buf.flush()


if __name__ == "__main__":
    main()
