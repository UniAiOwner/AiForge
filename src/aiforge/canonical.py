"""Deterministic Unicode NFC canonical JSON serialization and SHA-256 hashing (pure stdlib).

Frozen canonicalization rules:
1. Normalize all string keys and string values with Unicode NFC (reject duplicate keys after NFC).
2. For AF-IR documents, exclude mutable revision metadata and caller-supplied hash fields
   (`content_hash`, `revision`, `created_at`, `published_at`, `receipt_id`, `updated_at`).
3. Serialize with sorted dictionary keys, compact separators (`,`, `:`),
   `ensure_ascii=False`, and `allow_nan=False`.
4. Encode as UTF-8 and hash with SHA-256 (64-char lowercase hex).
"""

from __future__ import annotations

import hashlib
import json
import unicodedata
from typing import Any

EXCLUDED_METADATA_KEYS = frozenset(
    {
        "content_hash",
        "revision",
        "created_at",
        "published_at",
        "receipt_id",
        "updated_at",
    }
)
TRACE_ID_KEYS = frozenset({"request_id", "correlation_id"})


def nfc_normalize(value: Any, *, exclude_root_keys: frozenset[str] = frozenset(), _is_root: bool = True) -> Any:
    """Recursively normalize dictionary keys and string values to Unicode NFC."""
    if isinstance(value, str):
        return unicodedata.normalize("NFC", value)
    if isinstance(value, dict):
        normalized: dict[str, Any] = {}
        seen_keys: set[str] = set()
        items = sorted(value.items(), key=lambda kv: unicodedata.normalize("NFC", str(kv[0])))
        for key, item in items:
            if not isinstance(key, str):
                raise ValueError(f"Canonical JSON object keys must be strings, got {type(key).__name__}")
            norm_key = unicodedata.normalize("NFC", key)
            if norm_key in seen_keys:
                raise ValueError(f"Duplicate key after Unicode NFC normalization: {norm_key!r}")
            seen_keys.add(norm_key)
            if _is_root and norm_key in exclude_root_keys:
                continue
            normalized[norm_key] = nfc_normalize(item, _is_root=False)
        return normalized
    if isinstance(value, list):
        return [nfc_normalize(item, _is_root=False) for item in value]
    if isinstance(value, tuple):
        return [nfc_normalize(item, _is_root=False) for item in value]
    return value


def canonical_json(value: Any) -> str:
    """Return compact sorted Unicode NFC JSON string rejecting NaN/Infinity."""
    normalized = nfc_normalize(value)
    return json.dumps(
        normalized,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )


def canonical_sha256(value: Any) -> str:
    """Return lowercase 64-hex SHA-256 of canonical UTF-8 JSON bytes."""
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def _to_afir_dict(doc: Any) -> dict[str, Any]:
    if hasattr(doc, "to_dict") and callable(doc.to_dict):
        return doc.to_dict()
    if isinstance(doc, dict):
        return doc
    raise TypeError(f"Expected AFIRDocument or dict, got {type(doc).__name__}")


def canonicalize_afir_dict(raw: dict[str, Any]) -> str:
    """Return canonical JSON string from a validated or raw AF-IR dictionary."""
    if not isinstance(raw, dict):
        raise TypeError(f"Expected dict, got {type(raw).__name__}")
    normalized = nfc_normalize(raw, exclude_root_keys=EXCLUDED_METADATA_KEYS, _is_root=True)
    return json.dumps(
        normalized,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )


def canonicalize_afir(doc: Any) -> str:
    """Return deterministic canonical JSON string for an AFIRDocument or dict."""
    return canonicalize_afir_dict(_to_afir_dict(doc))


def compute_afir_hash(doc: Any) -> str:
    """Compute SHA-256 hex digest over canonical UTF-8 bytes of an AF-IR document."""
    return hashlib.sha256(canonicalize_afir(doc).encode("utf-8")).hexdigest()


def verify_afir_hash(doc: Any, expected_hash: str) -> bool:
    """Verify that a document's recomputed SHA-256 matches expected_hash."""
    return isinstance(expected_hash, str) and compute_afir_hash(doc) == expected_hash


def canonical_request_fingerprint(operation: str, project_id: str, payload: dict[str, Any]) -> str:
    """Compute AF-03 idempotency fingerprint over (operation, project_id, payload) excluding trace IDs."""
    if not isinstance(operation, str) or not isinstance(project_id, str):
        raise TypeError("operation and project_id must be strings")
    if not isinstance(payload, dict):
        raise TypeError("payload must be a dict")
    semantic_payload = {k: v for k, v in payload.items() if k not in TRACE_ID_KEYS}
    return canonical_sha256(
        {
            "operation": operation,
            "project_id": project_id,
            "payload": semantic_payload,
        }
    )
