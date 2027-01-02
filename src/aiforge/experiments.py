"""Append-only hash-chained JSONL spine and experiment logger for AiForge (pure stdlib).

Shared helpers (`append_chained_event`, `load_chained_events`) power:
- `runs.jsonl` (`aiforge-run/0.2`, reads legacy `0.1`)
- `ledger/claims.jsonl` (`aiforge-ledger/0.2`, reads legacy `0.1`)
- `afir/events.jsonl` (`aiforge-afir-event/0.1`)

Security properties: O_NOFOLLOW opens, 0o600 files / 0o700 dirs, flock (zero
nested locks), fsync + dir_fsync, Unicode NFC, allow_nan=False, fail-closed
on torn trailing lines or chain/checksum tampering.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import subprocess
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from aiforge.canonical import canonical_json, canonical_sha256, nfc_normalize
from aiforge.config import dir_fsync, open_secure_append, open_secure_read
from aiforge.contracts import AiForgeError, ErrorCode

GENESIS_HASH = "0" * 64
SCHEMA_VERSION = "aiforge-run/0.2"
SUPPORTED_RUN_SCHEMAS = ("aiforge-run/0.1", "aiforge-run/0.2")
_REPO_ROOT = Path(__file__).resolve().parents[2]


class ChainIntegrityError(AiForgeError, ValueError):
    """Raised on corrupt/tampered/torn JSONL chains (both AiForgeError and ValueError)."""

    def __init__(self, message: str, *, details: dict[str, Any] | None = None) -> None:
        AiForgeError.__init__(
            self,
            ErrorCode.INVARIANT_VIOLATION,
            message,
            reason="CHAIN_CORRUPT",
            details=details,
        )
        self.args = (self.message,)


def _reject_nan_constant(token: str) -> Any:
    raise ValueError(f"Non-standard JSON constant not allowed: {token}")


def _legacy_canonical_sha256(payload: dict[str, Any]) -> str:
    raw = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _canonical_sha256(payload: dict[str, Any]) -> str:
    """Compute NFC canonical SHA-256 hex digest for a JSON object."""
    return canonical_sha256(payload)


def _is_hex_digest(value: Any, length: int = 64, *, lowercase_only: bool = False) -> bool:
    if not isinstance(value, str) or len(value) != length:
        return False
    chars = "0123456789abcdef" if lowercase_only else "0123456789abcdefABCDEF"
    return all(ch in chars for ch in value)


def _get_git_sha(repo_dir: Path = _REPO_ROOT) -> str:
    """Return current git HEAD commit SHA, or 'UNCOMMITTED' if unavailable."""
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(repo_dir),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return "UNCOMMITTED"
    if proc.returncode != 0:
        return "UNCOMMITTED"
    sha = proc.stdout.strip()
    if _is_hex_digest(sha, 40) or _is_hex_digest(sha, 64):
        return sha
    return "UNCOMMITTED"


def _verify_chained_lines(
    raw_text: str,
    *,
    supported_schemas: tuple[str, ...],
    hash_field: str,
    id_field: str | None = None,
    legacy_non_nfc_schemas: tuple[str, ...] = (),
) -> list[dict[str, Any]]:
    """Parse JSONL lines and verify schema, trailing newline, prev_hash, and checksum."""
    if not raw_text:
        return []
    if not raw_text.endswith("\n"):
        raise ChainIntegrityError("Truncated or torn trailing line in JSONL chain (missing newline).")

    out: list[dict[str, Any]] = []
    expected_prev = GENESIS_HASH
    for line_no, line in enumerate(raw_text.splitlines(), start=1):
        if not line.strip():
            raise ChainIntegrityError(f"Unexpected blank line at line {line_no} in JSONL chain.")
        try:
            rec = json.loads(line, parse_constant=_reject_nan_constant)
        except (json.JSONDecodeError, ValueError) as exc:
            raise ChainIntegrityError(f"Invalid JSON at line {line_no}: {type(exc).__name__}") from exc
        if not isinstance(rec, dict):
            raise ChainIntegrityError(f"Record at line {line_no} must be a JSON object.")

        schema = rec.get("schema_version")
        if schema not in supported_schemas:
            raise ChainIntegrityError(
                f"Unsupported schema_version {schema!r} at line {line_no}.",
                details={"line": line_no, "schema_version": str(schema)},
            )

        rec_id = rec.get(id_field) if id_field else rec.get("experiment_id")
        actual_prev = rec.get("prev_hash")
        if actual_prev != expected_prev:
            raise ChainIntegrityError(
                f"Chain break at line {line_no} (id={rec_id}): expected prev_hash={expected_prev}, got {actual_prev}"
            )

        recorded_sha = rec.get(hash_field)
        is_legacy = schema in legacy_non_nfc_schemas
        if not _is_hex_digest(recorded_sha, 64, lowercase_only=not is_legacy):
            raise ChainIntegrityError(f"Invalid {hash_field} at line {line_no} (id={rec_id}).")

        check = {k: v for k, v in rec.items() if k != hash_field}
        try:
            computed = _canonical_sha256(check)
        except ValueError as exc:
            raise ChainIntegrityError(f"Canonicalization error at line {line_no}: {exc}") from exc

        if recorded_sha != computed:
            if is_legacy and recorded_sha == _legacy_canonical_sha256(check):
                pass
            else:
                raise ChainIntegrityError(f"Checksum mismatch at line {line_no} (id={rec_id}).")

        expected_prev = recorded_sha
        out.append(rec)
    return out


def append_chained_event(
    path: Path | str,
    *,
    schema_version: str,
    supported_schemas: tuple[str, ...],
    hash_field: str,
    body: dict[str, Any],
    id_field: str | None = None,
    legacy_non_nfc_schemas: tuple[str, ...] = (),
    replay_fn: Callable[[list[dict[str, Any]]], dict[str, Any] | None] | None = None,
    validate_fn: Callable[[list[dict[str, Any]]], dict[str, Any] | None] | None = None,
    build_event_fn: Callable[[list[dict[str, Any]], str, str, dict[str, Any]], dict[str, Any]] | None = None,
) -> tuple[dict[str, Any], bool]:
    """Append one hash-chained NFC JSONL record atomically under LOCK_EX.

    Returns ``(record, idempotent_replay)``. Caller callbacks execute inside the
    single file lock and must NOT acquire locks on other store files.
    """
    # Validate NFC + no NaN/Infinity before creating directories or opening files.
    canonical_json(body)
    norm_body = nfc_normalize(body)
    git_sha = _get_git_sha()

    target = Path(path)
    with open_secure_append(target, mode=0o600, encoding="utf-8") as fh:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        try:
            fh.seek(0)
            existing_text = fh.read()
            existing = _verify_chained_lines(
                existing_text,
                supported_schemas=supported_schemas,
                hash_field=hash_field,
                id_field=id_field,
                legacy_non_nfc_schemas=legacy_non_nfc_schemas,
            )
            if replay_fn is not None:
                replayed = replay_fn(existing)
                if replayed is not None:
                    return dict(replayed), True
            merged_body = norm_body
            if validate_fn is not None:
                extra = validate_fn(existing)
                if extra:
                    canonical_json(extra)
                    merged_body = nfc_normalize({**norm_body, **extra})

            prev_hash = existing[-1][hash_field] if existing else GENESIS_HASH
            if build_event_fn is not None:
                record = build_event_fn(existing, prev_hash, git_sha, merged_body)
            else:
                record = {
                    "schema_version": schema_version,
                    "recorded_at_utc": datetime.now(UTC).isoformat(),
                    "git_sha": git_sha,
                    "prev_hash": prev_hash,
                    **merged_body,
                }
            record = nfc_normalize(record)
            record[hash_field] = _canonical_sha256(record)
            serialized = canonical_json(record) + "\n"

            fh.seek(0, os.SEEK_END)
            fh.write(serialized)
            fh.flush()
            os.fsync(fh.fileno())
            dir_fsync(target.parent)
        finally:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
    return record, False


def load_chained_events(
    path: Path | str,
    *,
    supported_schemas: tuple[str, ...],
    hash_field: str,
    id_field: str | None = None,
    legacy_non_nfc_schemas: tuple[str, ...] = (),
) -> list[dict[str, Any]]:
    """Read and strictly verify an append-only JSONL chain under LOCK_SH."""
    target = Path(path)
    if not target.exists() and not target.is_symlink():
        return []
    with open_secure_read(target, encoding="utf-8") as fh:
        fcntl.flock(fh.fileno(), fcntl.LOCK_SH)
        try:
            raw_text = fh.read()
        finally:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
    return _verify_chained_lines(
        raw_text,
        supported_schemas=supported_schemas,
        hash_field=hash_field,
        id_field=id_field,
        legacy_non_nfc_schemas=legacy_non_nfc_schemas,
    )


def _verify_and_parse_lines(raw_text: str) -> list[dict[str, Any]]:
    """Backwards-compatible wrapper verifying runs.jsonl lines (0.1 and 0.2)."""
    return _verify_chained_lines(
        raw_text,
        supported_schemas=SUPPORTED_RUN_SCHEMAS,
        hash_field="record_sha256",
        id_field="experiment_id",
        legacy_non_nfc_schemas=("aiforge-run/0.1",),
    )


def log_run(
    runs_path: Path | str,
    *,
    experiment_id: str,
    hypothesis: str,
    falsification_criterion: str,
    seeds: list[int],
    metrics: dict[str, Any],
    scope_condition: str = "local_cpu_only",
    verdict: str = "EXPERIMENTAL",
    notes: str = "",
) -> dict[str, Any]:
    """Append one immutable hash-chained aiforge-run/0.2 record to runs.jsonl."""
    if not isinstance(experiment_id, str) or not experiment_id.strip():
        raise ValueError("experiment_id must be non-empty")
    if not isinstance(falsification_criterion, str) or not falsification_criterion.strip():
        raise ValueError("falsification_criterion must be non-empty")
    if not seeds or not all(isinstance(s, int) and not isinstance(s, bool) for s in seeds):
        raise ValueError("seeds must be a non-empty list of ints")
    if not isinstance(metrics, dict):
        raise ValueError("metrics must be a dict")

    body: dict[str, Any] = {
        "experiment_id": experiment_id,
        "hypothesis": hypothesis,
        "falsification_criterion": falsification_criterion,
        "seeds": list(seeds),
        "metrics": metrics,
        "scope_condition": scope_condition,
        "verdict": verdict,
        "notes": notes,
    }
    record, _ = append_chained_event(
        runs_path,
        schema_version=SCHEMA_VERSION,
        supported_schemas=SUPPORTED_RUN_SCHEMAS,
        hash_field="record_sha256",
        id_field="experiment_id",
        body=body,
        legacy_non_nfc_schemas=("aiforge-run/0.1",),
    )
    return record


def read_runs(runs_path: Path | str) -> list[dict[str, Any]]:
    """Read all logged records (0.1/0.2) and verify chain and checksum continuity."""
    return load_chained_events(
        runs_path,
        supported_schemas=SUPPORTED_RUN_SCHEMAS,
        hash_field="record_sha256",
        id_field="experiment_id",
        legacy_non_nfc_schemas=("aiforge-run/0.1",),
    )
