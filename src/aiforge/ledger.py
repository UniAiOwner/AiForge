"""Append-only hash-chained Claim-Evidence Ledger for AiForge (pure stdlib).

Enforces evidence maturity gates and independent-review separation in code:
- Proposals start at UNKNOWN or PROPOSED (never directly VALIDATED/ESTABLISHED).
- Primary experiment evidence can be verified against experiments.py JSONL chains.
- Counter-evidence cannot be silently bypassed during promotion.
- Every event is locked (flock), fsynced, NaN-rejected, and SHA-256 hash-chained.
"""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from aiforge.experiments import (
    GENESIS_HASH,
    _canonical_sha256,
    _get_git_sha,
    _is_hex_digest,
    _reject_nan_constant,
    read_runs,
)

SCHEMA_VERSION = "aiforge-ledger/0.1"
CLAIM_STATUSES = (
    "UNKNOWN",
    "PROPOSED",
    "EXPERIMENTAL",
    "VALIDATED",
    "REPRODUCED",
    "ESTABLISHED",
    "REJECTED",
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


def _require_non_empty(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value.strip()


def _verify_event_lines(raw_text: str) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    expected_prev = GENESIS_HASH
    for line_no, line in enumerate(raw_text.splitlines(), start=1):
        if not line.strip():
            continue
        ev = json.loads(line, parse_constant=_reject_nan_constant)
        if not isinstance(ev, dict):
            raise ValueError(f"Ledger event at line {line_no} must be a JSON object")
        actual_prev = ev.get("prev_hash")
        if actual_prev != expected_prev:
            raise ValueError(
                f"Ledger chain break at line {line_no} (event_id={ev.get('event_id')}): "
                f"expected prev_hash={expected_prev}, got {actual_prev}"
            )
        recorded_sha = ev.get("event_sha256")
        if not _is_hex_digest(recorded_sha, 64):
            raise ValueError(f"Invalid event_sha256 at line {line_no}")
        check = {k: v for k, v in ev.items() if k != "event_sha256"}
        if recorded_sha != _canonical_sha256(check):
            raise ValueError(f"Ledger checksum mismatch at line {line_no}")
        expected_prev = recorded_sha
        events.append(ev)
    return events


def _materialize(events: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    claims: dict[str, dict[str, Any]] = {}
    for ev in events:
        etype = ev.get("event_type")
        cid = ev.get("claim_id")
        if etype == "CLAIM_REGISTERED":
            if cid in claims:
                raise ValueError(f"Duplicate claim_id registration: {cid}")
            claims[cid] = {
                "claim_id": cid,
                "statement": ev["statement"],
                "domain": ev["domain"],
                "project_scope": ev["project_scope"],
                "falsification_criterion": ev["falsification_criterion"],
                "created_by": ev["created_by"],
                "status": ev["initial_status"],
                "evidence": [],
                "history": [
                    {
                        "event_id": ev["event_id"],
                        "event_type": etype,
                        "status": ev["initial_status"],
                        "actor": ev["created_by"],
                        "recorded_at_utc": ev["recorded_at_utc"],
                    }
                ],
                "unacknowledged_counters": 0,
            }
        elif etype == "EVIDENCE_ADDED":
            if cid not in claims:
                raise ValueError(f"Evidence references unknown claim_id: {cid}")
            rec = claims[cid]
            rec["evidence"].append(
                {
                    "event_id": ev["event_id"],
                    "direction": ev["direction"],
                    "source_tier": ev["source_tier"],
                    "source_ref": ev["source_ref"],
                    "summary": ev["summary"],
                    "uncertainty": ev["uncertainty"],
                    "experiment_run_sha256": ev.get("experiment_run_sha256"),
                    "reproduced_independently": bool(ev.get("reproduced_independently", False)),
                    "added_by": ev["added_by"],
                    "recorded_at_utc": ev["recorded_at_utc"],
                }
            )
            if ev["direction"] == "COUNTER":
                rec["unacknowledged_counters"] += 1
        elif etype == "STATUS_CHANGED":
            if cid not in claims:
                raise ValueError(f"Status change references unknown claim_id: {cid}")
            rec = claims[cid]
            rec["status"] = ev["new_status"]
            if ev.get("acknowledge_counters"):
                rec["unacknowledged_counters"] = 0
            rec["history"].append(
                {
                    "event_id": ev["event_id"],
                    "event_type": etype,
                    "status": ev["new_status"],
                    "actor": ev["reviewer"],
                    "rationale": ev["rationale"],
                    "recorded_at_utc": ev["recorded_at_utc"],
                }
            )
        else:
            raise ValueError(f"Unknown ledger event_type: {etype}")
    return claims


def _append_event(ledger_path: Path, event_body: dict[str, Any], validate_fn=None) -> dict[str, Any]:
    ledger_path = Path(ledger_path)
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    with ledger_path.open("a+", encoding="utf-8") as fh:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        try:
            fh.seek(0)
            existing_text = fh.read()
            existing = _verify_event_lines(existing_text)
            if validate_fn is not None:
                validate_fn(existing)
            prev_hash = existing[-1]["event_sha256"] if existing else GENESIS_HASH
            event: dict[str, Any] = {
                "schema_version": SCHEMA_VERSION,
                "event_id": f"ev-{len(existing) + 1:06d}",
                "recorded_at_utc": datetime.now(UTC).isoformat(),
                "git_sha": _get_git_sha(),
                "prev_hash": prev_hash,
                **event_body,
            }
            event["event_sha256"] = _canonical_sha256(event)
            line = json.dumps(event, ensure_ascii=False, allow_nan=False) + "\n"
            prefix = "\n" if existing_text and not existing_text.endswith("\n") else ""
            fh.seek(0, os.SEEK_END)
            fh.write(prefix + line)
            fh.flush()
            os.fsync(fh.fileno())
        finally:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
    return event


def load_events(ledger_path: Path) -> list[dict[str, Any]]:
    ledger_path = Path(ledger_path)
    if not ledger_path.is_file():
        return []
    with ledger_path.open("r", encoding="utf-8") as fh:
        fcntl.flock(fh.fileno(), fcntl.LOCK_SH)
        try:
            raw_text = fh.read()
        finally:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
    return _verify_event_lines(raw_text)


def materialize_claims(ledger_path: Path) -> dict[str, dict[str, Any]]:
    return _materialize(load_events(ledger_path))


def register_claim(
    ledger_path: Path,
    *,
    claim_id: str,
    statement: str,
    domain: str,
    project_scope: str,
    falsification_criterion: str,
    created_by: str,
    initial_status: str = "PROPOSED",
) -> dict[str, Any]:
    claim_id = _require_non_empty(claim_id, "claim_id")
    statement = _require_non_empty(statement, "statement")
    domain = _require_non_empty(domain, "domain")
    project_scope = _require_non_empty(project_scope, "project_scope")
    falsification_criterion = _require_non_empty(falsification_criterion, "falsification_criterion")
    created_by = _require_non_empty(created_by, "created_by")
    if initial_status not in INITIAL_STATUSES:
        raise ValueError(f"initial_status must be one of {INITIAL_STATUSES}, got {initial_status!r}")

    def _validate(events: list[dict[str, Any]]) -> None:
        if claim_id in _materialize(events):
            raise ValueError(f"claim_id already registered: {claim_id}")

    return _append_event(
        ledger_path,
        {
            "event_type": "CLAIM_REGISTERED",
            "claim_id": claim_id,
            "statement": statement,
            "domain": domain,
            "project_scope": project_scope,
            "falsification_criterion": falsification_criterion,
            "created_by": created_by,
            "initial_status": initial_status,
        },
        validate_fn=_validate,
    )


def add_evidence(
    ledger_path: Path,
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
    runs_path: Path | None = None,
) -> dict[str, Any]:
    claim_id = _require_non_empty(claim_id, "claim_id")
    source_ref = _require_non_empty(source_ref, "source_ref")
    summary = _require_non_empty(summary, "summary")
    uncertainty = _require_non_empty(uncertainty, "uncertainty")
    added_by = _require_non_empty(added_by, "added_by")
    if direction not in EVIDENCE_DIRECTIONS:
        raise ValueError(f"direction must be one of {EVIDENCE_DIRECTIONS}")
    if source_tier not in SOURCE_TIERS:
        raise ValueError(f"source_tier must be one of {SOURCE_TIERS}")
    if not isinstance(reproduced_independently, bool):
        raise ValueError("reproduced_independently must be a bool")

    if source_tier == "PRIMARY_EXPERIMENT":
        if not _is_hex_digest(experiment_run_sha256, 64):
            raise ValueError("PRIMARY_EXPERIMENT requires a valid 64-hex experiment_run_sha256")
        if runs_path is not None:
            known = {r["record_sha256"] for r in read_runs(Path(runs_path))}
            if experiment_run_sha256 not in known:
                raise ValueError(
                    f"experiment_run_sha256 {experiment_run_sha256} not found in {runs_path}"
                )
    elif experiment_run_sha256 is not None and not _is_hex_digest(experiment_run_sha256, 64):
        raise ValueError("experiment_run_sha256 must be a valid 64-hex digest or None")

    def _validate(events: list[dict[str, Any]]) -> None:
        if claim_id not in _materialize(events):
            raise ValueError(f"Unknown claim_id: {claim_id}")

    return _append_event(
        ledger_path,
        {
            "event_type": "EVIDENCE_ADDED",
            "claim_id": claim_id,
            "direction": direction,
            "source_tier": source_tier,
            "source_ref": source_ref,
            "summary": summary,
            "uncertainty": uncertainty,
            "experiment_run_sha256": experiment_run_sha256,
            "reproduced_independently": reproduced_independently,
            "added_by": added_by,
        },
        validate_fn=_validate,
    )


def transition_status(
    ledger_path: Path,
    *,
    claim_id: str,
    new_status: str,
    reviewer: str,
    rationale: str,
    acknowledge_counters: bool = False,
    falsification_triggered: bool = False,
) -> dict[str, Any]:
    claim_id = _require_non_empty(claim_id, "claim_id")
    reviewer = _require_non_empty(reviewer, "reviewer")
    rationale = _require_non_empty(rationale, "rationale")
    if new_status not in CLAIM_STATUSES:
        raise ValueError(f"new_status must be one of {CLAIM_STATUSES}")
    if not isinstance(acknowledge_counters, bool):
        raise ValueError("acknowledge_counters must be a bool")
    if not isinstance(falsification_triggered, bool):
        raise ValueError("falsification_triggered must be a bool")

    def _validate(events: list[dict[str, Any]]) -> None:
        claims = _materialize(events)
        if claim_id not in claims:
            raise ValueError(f"Unknown claim_id: {claim_id}")
        rec = claims[claim_id]
        ev = rec["evidence"]
        has_unack_counter = rec["unacknowledged_counters"] > 0 and not acknowledge_counters

        if new_status == "VALIDATED":
            if not any(e["direction"] == "SUPPORT" and e["source_tier"] == "PRIMARY_EXPERIMENT" for e in ev):
                raise ValueError("VALIDATED requires >=1 PRIMARY_EXPERIMENT SUPPORT evidence")
            if has_unack_counter:
                raise ValueError("Unacknowledged COUNTER evidence blocks VALIDATED transition")
        elif new_status == "REPRODUCED":
            if reviewer == rec["created_by"]:
                raise ValueError("REPRODUCED requires independent reviewer (reviewer != created_by)")
            if not any(e["direction"] == "REPRODUCTION" and e["reproduced_independently"] for e in ev):
                raise ValueError("REPRODUCED requires >=1 independent REPRODUCTION evidence")
            if has_unack_counter:
                raise ValueError("Unacknowledged COUNTER evidence blocks REPRODUCED transition")
        elif new_status == "ESTABLISHED":
            if reviewer == rec["created_by"]:
                raise ValueError("ESTABLISHED requires independent reviewer (reviewer != created_by)")
            qualifying_refs = {
                e["source_ref"]
                for e in ev
                if (e["direction"] == "SUPPORT" and e["source_tier"] == "PEER_REVIEWED_PAPER")
                or (e["direction"] == "REPRODUCTION" and e["reproduced_independently"])
            }
            if len(qualifying_refs) < 2:
                raise ValueError(
                    "ESTABLISHED requires >=2 distinct peer-reviewed or independent reproduction sources"
                )
            if has_unack_counter:
                raise ValueError("Unacknowledged COUNTER evidence blocks ESTABLISHED transition")
        elif new_status == "REJECTED":
            has_counter = any(e["direction"] == "COUNTER" for e in ev)
            if not has_counter and not falsification_triggered:
                raise ValueError("REJECTED requires COUNTER evidence or falsification_triggered=True")

    return _append_event(
        ledger_path,
        {
            "event_type": "STATUS_CHANGED",
            "claim_id": claim_id,
            "new_status": new_status,
            "reviewer": reviewer,
            "rationale": rationale,
            "acknowledge_counters": acknowledge_counters,
            "falsification_triggered": falsification_triggered,
        },
        validate_fn=_validate,
    )


def _format_claim_row(rec: dict[str, Any]) -> str:
    sup = sum(1 for e in rec["evidence"] if e["direction"] == "SUPPORT")
    ctr = sum(1 for e in rec["evidence"] if e["direction"] == "COUNTER")
    rep = sum(1 for e in rec["evidence"] if e["direction"] == "REPRODUCTION")
    stmt = rec["statement"].replace("\n", " ")
    if len(stmt) > 64:
        stmt = stmt[:61] + "..."
    return f"{rec['claim_id']} | {rec['status']} | {sup}/{ctr}/{rep} | {rec['project_scope']} | {stmt}"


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
        print(f"claim_id | status | sup/ctr/rep | scope | statement (shown={min(len(rows), limit)}/{len(rows)})")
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


if __name__ == "__main__":
    raise SystemExit(main())
