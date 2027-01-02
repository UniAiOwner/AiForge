"""CLI-only out-of-band human approval receipt verifier (``aiforge-human-decision/1``).

STRICTLY CLI-ONLY: NEVER import this module from ``aiforge.mcp_server``.

Threat-model / honest governance disclosure:
- Verifies receipts committed to ``origin/main`` at
  ``.aiforge/approvals/<decision_id>.json`` (never reads local worktree files
  and never trusts caller-supplied ``human_approved`` flags).
- Because a single-account VM environment may hold ``sudo NOPASSWD: ALL`` and a
  repository push token, single-account GitHub receipts are classified honestly
  as ``github_receipt_single_account``. That blocks accidental bugs, prompt
  injection, and spoofed caller flags — NOT a compromised VM holding the push
  token. True human-only separation requires a separate non-VM human GitHub
  account + protected branch ruleset, offline commit signing, or a passkey
  Environment approval gate.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from aiforge import ledger
from aiforge.contracts import AiForgeError, ErrorCode, redact_sensitive

APPROVAL_SCHEMA_VERSION = "aiforge-human-decision/1"
APPROVAL_POLICY_VERSION = "v2.5"
APPROVAL_CLASSIFICATION = "github_receipt_single_account"
REPO_ROOT = Path(__file__).resolve().parents[2]
APPROVALS_REL_DIR = ".aiforge/approvals"

_DECISION_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_SCOPE_RE = re.compile(r"^[A-Za-z0-9._:-]{1,64}$")
_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
_HEX32_RE = re.compile(r"^[0-9a-f]{32}$")
_GH_REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_GH_REMOTE_RE = re.compile(r"github\.com[:/]([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+?)(?:\.git)?$")

_ALLOWED_DECISIONS = frozenset({"APPROVE", "REJECT"})
_ALLOWED_TARGET_STATUSES = frozenset(
    {"UNKNOWN", "PROPOSED", "EXPERIMENTAL", "VALIDATED", "REPRODUCED", "ESTABLISHED", "REJECTED"}
)
_REQUIRED_KEYS = frozenset(
    {
        "schema_version",
        "decision_id",
        "decision",
        "target_status",
        "claim_id",
        "subject_sha256",
        "project_scope",
        "policy_version",
        "acknowledge_counter_event_ids",
        "nonce",
        "decided_at_utc",
        "expires_at_utc",
        "rationale",
    }
)
_MAX_RECEIPT_BYTES = 32_768
_MAX_RATIONALE_CHARS = 2_000


def _reject_nan_constant(token: str) -> Any:
    raise ValueError(f"Non-standard JSON constant not allowed: {token}")


def _strict_object_pairs_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, val in pairs:
        if key in out:
            raise ValueError(f"Duplicate JSON key: {key}")
        out[key] = val
    return out


def _parse_rfc3339_utc(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            f"Approval receipt {field} must be an RFC3339 timestamp string",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError as exc:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            f"Approval receipt {field} is not valid RFC3339",
            reason="INVALID_APPROVAL_RECEIPT",
        ) from exc
    if dt.tzinfo is None:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            f"Approval receipt {field} must include explicit UTC offset",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    return dt.astimezone(timezone.utc)


def _validate_decision_id(decision_id: str) -> str:
    if (
        not isinstance(decision_id, str)
        or not _DECISION_ID_RE.match(decision_id)
        or ".." in decision_id
    ):
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Invalid decision_id format",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    return decision_id


def _infer_github_repo(repo_root: Path) -> str | None:
    try:
        proc = subprocess.run(
            ["git", "remote", "get-url", "origin"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    match = _GH_REMOTE_RE.search(proc.stdout.strip())
    return match.group(1) if match else None


def fetch_origin_main_receipt(
    decision_id: str,
    *,
    repo_root: Path = REPO_ROOT,
    github_repo: str | None = None,
    do_fetch: bool = False,
) -> dict[str, Any]:
    """Read receipt strictly from ``origin/main`` and commit login via GitHub API.

    Never reads from the local working tree. Returns ``{"raw_json", "commit_sha",
    "committer_login"}``.
    """
    safe_id = _validate_decision_id(decision_id)
    rel_path = f"{APPROVALS_REL_DIR}/{safe_id}.json"

    if do_fetch:
        fetch_proc = subprocess.run(
            ["git", "fetch", "origin", "main"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        if fetch_proc.returncode != 0:
            raise AiForgeError(
                ErrorCode.POLICY_DENIED,
                "Failed to fetch origin/main for approval verification",
                reason="INVALID_APPROVAL_RECEIPT",
            )

    show_proc = subprocess.run(
        ["git", "show", f"origin/main:{rel_path}"],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    if show_proc.returncode != 0 or not show_proc.stdout.strip():
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            f"Approval receipt not found on origin/main: {safe_id}",
            reason="HUMAN_APPROVAL_REQUIRED",
        )
    raw_json = show_proc.stdout
    if len(raw_json.encode("utf-8")) > _MAX_RECEIPT_BYTES:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt exceeds maximum byte limit",
            reason="INVALID_APPROVAL_RECEIPT",
        )

    log_proc = subprocess.run(
        ["git", "log", "-1", "--format=%H", "origin/main", "--", rel_path],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    commit_sha = log_proc.stdout.strip() if log_proc.returncode == 0 else ""
    if not re.fullmatch(r"[0-9a-f]{40}", commit_sha):
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Could not resolve origin/main commit SHA for approval receipt",
            reason="INVALID_APPROVAL_RECEIPT",
        )

    repo_slug = github_repo if github_repo is not None else _infer_github_repo(repo_root)
    committer_login = ""
    if repo_slug and _GH_REPO_RE.match(repo_slug):
        gh_proc = subprocess.run(
            ["gh", "api", f"repos/{repo_slug}/commits/{commit_sha}"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        if gh_proc.returncode == 0 and gh_proc.stdout.strip():
            try:
                meta = json.loads(gh_proc.stdout, parse_constant=_reject_nan_constant)
                if isinstance(meta, dict):
                    committer = meta.get("committer") or {}
                    author = meta.get("author") or {}
                    # Prefer GitHub-attributed committer login, else author login.
                    login = committer.get("login") or author.get("login") or ""
                    if isinstance(login, str):
                        committer_login = login.strip()
            except (json.JSONDecodeError, ValueError):
                committer_login = ""

    return {
        "raw_json": raw_json,
        "commit_sha": commit_sha,
        "committer_login": committer_login,
    }


def _parse_and_validate_schema(raw_json: str, expected_decision_id: str) -> dict[str, Any]:
    if not isinstance(raw_json, str):
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt payload must be a JSON string",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    if len(raw_json.encode("utf-8")) > _MAX_RECEIPT_BYTES:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt exceeds maximum byte limit",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    try:
        doc = json.loads(
            raw_json,
            parse_constant=_reject_nan_constant,
            object_pairs_hook=_strict_object_pairs_hook,
        )
    except (json.JSONDecodeError, ValueError) as exc:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt is not valid strict JSON",
            reason="INVALID_APPROVAL_RECEIPT",
        ) from exc

    if not isinstance(doc, dict):
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt must be a JSON object",
            reason="INVALID_APPROVAL_RECEIPT",
        )

    extra = sorted(set(doc) - _REQUIRED_KEYS)
    missing = sorted(_REQUIRED_KEYS - set(doc))
    if extra:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            f"Approval receipt contains unexpected keys: {extra}",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    if missing:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            f"Approval receipt missing required keys: {missing}",
            reason="INVALID_APPROVAL_RECEIPT",
        )

    if doc["schema_version"] != APPROVAL_SCHEMA_VERSION:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Unsupported approval receipt schema_version",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    if doc["policy_version"] != APPROVAL_POLICY_VERSION:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Unsupported approval receipt policy_version",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    if doc["decision_id"] != expected_decision_id:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt decision_id mismatch",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    if doc["decision"] not in _ALLOWED_DECISIONS:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt decision must be APPROVE or REJECT",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    if doc["target_status"] not in _ALLOWED_TARGET_STATUSES:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt target_status is invalid",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    if doc["decision"] == "REJECT" and doc["target_status"] != "REJECTED":
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "REJECT decision must target status REJECTED",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    if not isinstance(doc["claim_id"], str) or not (1 <= len(doc["claim_id"]) <= 128):
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Invalid approval receipt claim_id",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    if not isinstance(doc["project_scope"], str) or not _SCOPE_RE.match(doc["project_scope"]):
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Invalid approval receipt project_scope",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    if not isinstance(doc["subject_sha256"], str) or not _HEX64_RE.match(doc["subject_sha256"]):
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Invalid approval receipt subject_sha256",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    if not isinstance(doc["nonce"], str) or not _HEX32_RE.match(doc["nonce"]):
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Invalid approval receipt nonce (must be 32 lowercase hex chars)",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    acks = doc["acknowledge_counter_event_ids"]
    if (
        not isinstance(acks, list)
        or not all(isinstance(x, str) and x for x in acks)
        or len(acks) != len(set(acks))
    ):
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "acknowledge_counter_event_ids must be a list of unique non-empty strings",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    if not isinstance(doc["rationale"], str) or len(doc["rationale"]) > _MAX_RATIONALE_CHARS:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt rationale must be a bounded string",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    return doc


def _extract_unacked_counter_ids(claim_record: dict[str, Any]) -> list[str]:
    raw = claim_record.get("unacknowledged_counter_event_ids")
    if isinstance(raw, list):
        return sorted(str(x) for x in raw)
    alt = claim_record.get("unacknowledged_counters")
    if isinstance(alt, list):
        return sorted(str(x) for x in alt)
    return []


def verify_approval_receipt(
    decision_id: str,
    claim_record: dict[str, Any],
    *,
    allowlist: set[str] | frozenset[str],
    used_nonces: set[str] | frozenset[str],
    now_utc: datetime | None = None,
    repo_root: Path = REPO_ROOT,
    github_repo: str | None = None,
    do_fetch: bool = False,
    receipt_fetcher: Callable[[str], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Verify an out-of-band ``origin/main`` receipt against all 6 governance gates."""
    safe_id = _validate_decision_id(decision_id)
    normalized_allow = {login.strip().lower() for login in allowlist if isinstance(login, str) and login.strip()}
    if not normalized_allow:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Pinned reviewer allowlist must be non-empty",
            reason="INVALID_APPROVAL_RECEIPT",
        )

    # Gate 1: receipt exists on origin/main (or mocked origin/main fetcher in unit tests).
    fetched = (
        receipt_fetcher(safe_id)
        if receipt_fetcher is not None
        else fetch_origin_main_receipt(
            safe_id,
            repo_root=repo_root,
            github_repo=github_repo,
            do_fetch=do_fetch,
        )
    )
    if not isinstance(fetched, dict) or not fetched.get("raw_json"):
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            f"Approval receipt not found on origin/main: {safe_id}",
            reason="HUMAN_APPROVAL_REQUIRED",
        )

    # Gate 2: committer/merger login from commit metadata (NOT JSON body) in allowlist.
    committer_login = str(fetched.get("committer_login") or "").strip()
    if not committer_login or committer_login.lower() not in normalized_allow:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval commit login is missing or not in pinned allowlist",
            reason="INVALID_APPROVAL_RECEIPT",
        )

    doc = _parse_and_validate_schema(str(fetched["raw_json"]), safe_id)

    if doc["claim_id"] != claim_record.get("claim_id"):
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt claim_id does not match target claim",
            reason="INVALID_APPROVAL_RECEIPT",
        )
    if doc["project_scope"] != claim_record.get("project_scope"):
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt project_scope does not match target claim",
            reason="SCOPE_VIOLATION",
        )

    # Gate 3: subject_sha256 matches current canonical claim+evidence digest.
    expected_subject = ledger.claim_subject_sha256(claim_record)
    if doc["subject_sha256"] != expected_subject:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt subject_sha256 does not match current claim digest",
            reason="INVALID_APPROVAL_RECEIPT",
        )

    # Gate 4: unexpired expires_at_utc (>= decided_at_utc and > now_utc).
    decided_at = _parse_rfc3339_utc(doc["decided_at_utc"], "decided_at_utc")
    expires_at = _parse_rfc3339_utc(doc["expires_at_utc"], "expires_at_utc")
    ref_now = (now_utc or datetime.now(timezone.utc)).astimezone(timezone.utc)
    if expires_at < decided_at or expires_at <= ref_now:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt is expired",
            reason="INVALID_APPROVAL_RECEIPT",
        )

    # Gate 5: nonce unused in ledger.
    if doc["nonce"] in used_nonces:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt nonce was already consumed",
            reason="INVALID_APPROVAL_RECEIPT",
        )

    # Gate 6: exact match of acknowledge_counter_event_ids.
    expected_counters = _extract_unacked_counter_ids(claim_record)
    receipt_counters = sorted(doc["acknowledge_counter_event_ids"])
    if receipt_counters != expected_counters:
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Approval receipt acknowledge_counter_event_ids does not exactly match open counters",
            reason="INVALID_APPROVAL_RECEIPT",
        )

    return {
        "verified_origin_main": True,
        "verification_class": APPROVAL_CLASSIFICATION,
        "decision_id": doc["decision_id"],
        "decision": doc["decision"],
        "target_status": doc["target_status"],
        "claim_id": doc["claim_id"],
        "subject_sha256": doc["subject_sha256"],
        "project_scope": doc["project_scope"],
        "policy_version": doc["policy_version"],
        "acknowledge_counter_event_ids": receipt_counters,
        "nonce": doc["nonce"],
        "committer_login": committer_login,
        "commit_sha": str(fetched.get("commit_sha") or ""),
        "decided_at_utc": doc["decided_at_utc"],
        "expires_at_utc": doc["expires_at_utc"],
        "rationale": doc["rationale"],
    }


def _collect_claim_and_nonces(ledger_path: Path, claim_id: str) -> tuple[dict[str, Any], set[str]]:
    claims = ledger.materialize_claims(ledger_path)
    if claim_id not in claims:
        raise AiForgeError(
            ErrorCode.NOT_FOUND,
            f"Claim not found: {claim_id}",
            reason="RESOURCE_NOT_FOUND",
        )
    return claims[claim_id], ledger.used_nonces(ledger_path)


def _parse_allowlist(values: list[str]) -> set[str]:
    out: set[str] = set()
    for raw in values:
        for part in raw.split(","):
            s = part.strip()
            if s:
                out.add(s)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="CLI-only origin/main human approval receipt verifier (never MCP-exposed)."
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    for cmd_name in ("verify", "apply"):
        sp = sub.add_parser(cmd_name)
        sp.add_argument("--decision-id", required=True)
        sp.add_argument("--ledger", type=Path, required=True)
        sp.add_argument("--claim-id", required=True)
        sp.add_argument("--allowlist", action="append", required=True, help="Comma-separated GitHub logins.")
        sp.add_argument("--repo", default=None, help="GitHub owner/repo for commit API attribution.")
        sp.add_argument("--repo-root", type=Path, default=REPO_ROOT)
        sp.add_argument("--fetch", action="store_true", help="Run git fetch origin main first.")
        if cmd_name == "apply":
            sp.add_argument("--runs", type=Path, default=None, help="Optional runs.jsonl path.")
    args = parser.parse_args(argv)

    try:
        claim_rec, used_nonces = _collect_claim_and_nonces(args.ledger, args.claim_id)
        verified = verify_approval_receipt(
            args.decision_id,
            claim_rec,
            allowlist=_parse_allowlist(args.allowlist),
            used_nonces=used_nonces,
            repo_root=args.repo_root,
            github_repo=args.repo,
            do_fetch=bool(args.fetch),
        )
        if args.cmd == "apply":
            res = ledger.transition_status(
                args.ledger,
                claim_id=verified["claim_id"],
                new_status=verified["target_status"],
                runs_path=args.runs,
                approval_receipt=verified,
                rationale=verified["rationale"],
            )
            print(json.dumps({"status": "applied", "verification_class": APPROVAL_CLASSIFICATION, "result": res}, allow_nan=False))
        else:
            print(json.dumps({"status": "verified", "receipt": verified}, allow_nan=False))
        return 0
    except AiForgeError as exc:
        err = {
            "status": "error",
            "code": exc.code.value,
            "reason": exc.reason,
            "message": redact_sensitive(exc.message),
        }
        print(json.dumps(err, allow_nan=False), file=sys.stderr)
        return 1
    except Exception:
        print(json.dumps({"status": "error", "code": "INTERNAL_ERROR", "message": "Internal error"}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
