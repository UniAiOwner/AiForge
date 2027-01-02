"""Minimal append-only hash-chained JSONL experiment logger for AiForge.

Avoids premature multi-database sprawl: one reproducible JSONL file tracks
each run with git/code metadata, seeds, metrics, prev_hash chain, and a
canonical content SHA-256.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

GENESIS_HASH = "0" * 64
_REPO_ROOT = Path(__file__).resolve().parents[2]


def _reject_nan_constant(token: str) -> Any:
    raise ValueError(f"Non-standard JSON constant not allowed: {token}")


def _canonical_sha256(payload: dict[str, Any]) -> str:
    raw = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _is_hex_digest(value: Any, length: int = 64) -> bool:
    return (
        isinstance(value, str)
        and len(value) == length
        and all(ch in "0123456789abcdefABCDEF" for ch in value)
    )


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


def _verify_and_parse_lines(raw_text: str) -> list[dict[str, Any]]:
    """Parse JSONL lines and verify record_sha256 and prev_hash chain continuity."""
    out: list[dict[str, Any]] = []
    expected_prev = GENESIS_HASH
    for line_no, line in enumerate(raw_text.splitlines(), start=1):
        if not line.strip():
            continue
        rec = json.loads(line, parse_constant=_reject_nan_constant)
        if not isinstance(rec, dict):
            raise ValueError(f"Record at line {line_no} must be a JSON object")
        actual_prev = rec.get("prev_hash")
        if actual_prev != expected_prev:
            raise ValueError(
                f"Chain break at line {line_no} for experiment_id={rec.get('experiment_id')}: "
                f"expected prev_hash={expected_prev}, got {actual_prev}"
            )
        expected_sha = rec.get("record_sha256")
        if not _is_hex_digest(expected_sha, 64):
            raise ValueError(
                f"Invalid record_sha256 at line {line_no} for experiment_id={rec.get('experiment_id')}"
            )
        check = {k: v for k, v in rec.items() if k != "record_sha256"}
        if expected_sha != _canonical_sha256(check):
            raise ValueError(
                f"Checksum mismatch at line {line_no} for experiment_id={rec.get('experiment_id')}"
            )
        expected_prev = expected_sha
        out.append(rec)
    return out


def log_run(
    runs_path: Path,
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
    """Append one immutable hash-chained experiment record to runs.jsonl and return it."""
    if not falsification_criterion.strip():
        raise ValueError("falsification_criterion must be non-empty")
    if not seeds:
        raise ValueError("seeds must be non-empty")
    # Reject NaN/Infinity early before creating or locking the runs file.
    json.dumps(metrics, ensure_ascii=False, allow_nan=False)

    git_sha = _get_git_sha()
    runs_path = Path(runs_path)
    runs_path.parent.mkdir(parents=True, exist_ok=True)
    with runs_path.open("a+", encoding="utf-8") as fh:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        try:
            fh.seek(0)
            existing_text = fh.read()
            existing = _verify_and_parse_lines(existing_text)
            prev_hash = existing[-1]["record_sha256"] if existing else GENESIS_HASH

            record: dict[str, Any] = {
                "schema_version": "aiforge-run/0.1",
                "recorded_at_utc": datetime.now(UTC).isoformat(),
                "git_sha": git_sha,
                "prev_hash": prev_hash,
                "experiment_id": experiment_id,
                "hypothesis": hypothesis,
                "falsification_criterion": falsification_criterion,
                "seeds": list(seeds),
                "metrics": metrics,
                "scope_condition": scope_condition,
                "verdict": verdict,
                "notes": notes,
            }
            record["record_sha256"] = _canonical_sha256(record)
            serialized = json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n"
            prefix = "\n" if existing_text and not existing_text.endswith("\n") else ""

            fh.seek(0, os.SEEK_END)
            fh.write(prefix + serialized)
            fh.flush()
            os.fsync(fh.fileno())
        finally:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
    return record


def read_runs(runs_path: Path) -> list[dict[str, Any]]:
    """Read all logged records and verify record_sha256 and prev_hash chain continuity."""
    runs_path = Path(runs_path)
    if not runs_path.is_file():
        return []
    with runs_path.open("r", encoding="utf-8") as fh:
        fcntl.flock(fh.fileno(), fcntl.LOCK_SH)
        try:
            raw_text = fh.read()
        finally:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
    return _verify_and_parse_lines(raw_text)
