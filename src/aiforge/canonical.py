"""Deterministic canonical JSON serialization and SHA-256 hashing for AF-IR v1.

Frozen canonicalization rules (Phase 1):
1. Normalize all string keys and string values with Unicode NFC.
2. Exclude mutable revision metadata and any caller-supplied hash fields
   (`content_hash`, `revision`, `created_at`, `published_at`, `receipt_id`).
3. Serialize with sorted dictionary keys, compact separators (`,`, `:`),
   `ensure_ascii=False`, and `allow_nan=False`.
4. Encode as UTF-8 and hash with SHA-256 (64-char lowercase hex).
"""

from __future__ import annotations

import hashlib
import json
import unicodedata
from typing import Any

from .afir_schema import AFIRDocument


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


def _normalize_value(value: Any, *, is_root: bool = False) -> Any:
    if isinstance(value, str):
        return unicodedata.normalize("NFC", value)
    if isinstance(value, dict):
        normalized: dict[str, Any] = {}
        for key in sorted(value.keys(), key=lambda k: unicodedata.normalize("NFC", str(k))):
            norm_key = unicodedata.normalize("NFC", str(key))
            if is_root and norm_key in EXCLUDED_METADATA_KEYS:
                continue
            normalized[norm_key] = _normalize_value(value[key], is_root=False)
        return normalized
    if isinstance(value, list):
        return [_normalize_value(item, is_root=False) for item in value]
    return value


def canonicalize_afir_dict(raw: dict[str, Any]) -> str:
    """Return canonical JSON string from a validated or raw AF-IR dictionary."""
    normalized = _normalize_value(raw, is_root=True)
    return json.dumps(
        normalized,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )


def canonicalize_afir(doc: AFIRDocument) -> str:
    """Return deterministic canonical JSON string for an AFIRDocument."""
    return canonicalize_afir_dict(doc.model_dump(mode="json"))


def compute_afir_hash(doc: AFIRDocument) -> str:
    """Compute SHA-256 hex digest over canonical UTF-8 bytes of an AFIRDocument."""
    canonical_json = canonicalize_afir(doc)
    return hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()


def verify_afir_hash(doc: AFIRDocument, expected_hash: str) -> bool:
    """Verify that a document's recomputed SHA-256 matches expected_hash."""
    return compute_afir_hash(doc) == expected_hash
