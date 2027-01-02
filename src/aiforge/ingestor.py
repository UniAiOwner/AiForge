"""Pure-stdlib ingestor: papers CSV + comments JSON -> corpus/quarantine JSONL.

Never hard-deletes records. Status-like comments containing tacit failure or
risk terms stay in ``corpus.jsonl`` tagged ``has_tacit_signal: true``.
Uses ``O_NOFOLLOW``, input size/NaN caps, and atomic ``0o600`` writes.
"""

from __future__ import annotations

import argparse
import csv
import errno
import json
import os
import re
import stat
from pathlib import Path
from typing import Any

from aiforge.config import atomic_write_text, confine_path, ensure_secure_dir, resolve_data_dir
from aiforge.contracts import AiForgeError, ErrorCode

MAX_INPUT_FILE_BYTES = 16 * 1024 * 1024
MAX_RECORD_TEXT_CHARS = 200_000
MAX_RECORDS = 50_000
DEFAULT_PAPERS_FILENAME = "papers.csv"
DEFAULT_COMMENTS_FILENAME = "comments.json"

TACIT_PATTERN = re.compile(
    r"\b(?:DRIFT\w*|INACCESSIBLE|FAIL\w*|bug\w*|OOM|error\w*|retract\w*|"
    r"mismatch\w*|confound\w*|bypass\w*|crash\w*|block\w*|"
    r"NOT_VERIFIED|INSUFFICIENT_EVIDENCE)\b",
    re.IGNORECASE,
)
STATUS_NOISE_PATTERN = re.compile(
    r"\b(?:scheduled\s+assurance|assurance\s+(?:recheck|revalidation|run|comment)|"
    r"exact-head\s+assurance|bounded\s+assurance|automation\s+run|"
    r"mission\s+director\s+(?:reconciliation|handoff)|"
    r"phase\s+0\s+in_progress|phase\s+1\s+not_authorized|"
    r"a4/a6\s+(?:correction|scheduled|assurance|exact-head|bounded)|"
    r"a0\s+mission\s+director|counts\s+and\s+verdicts|status\s+update|lgtm|no\s+changes)\b",
    re.IGNORECASE,
)
ARXIV_DOI_RE = re.compile(r"arxiv\.(\d{4}\.\d{4,5}(?:v\d+)?)", re.IGNORECASE)
_TEXT_FIELDS = ("Paper Title", "Abstract", "Contributions", "Limitations", "Insights", "Conclusions")


def _reject_nan_constant(token: str) -> Any:
    raise ValueError(f"Non-standard JSON constant not allowed: {token}")


def _read_text_nofollow(path: Path, max_bytes: int = MAX_INPUT_FILE_BYTES) -> str:
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise AiForgeError(
                ErrorCode.POLICY_DENIED,
                "Refusing to follow symlink input file",
                reason="PATH_CONFINEMENT_VIOLATION",
            ) from exc
        raise
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise AiForgeError(
                ErrorCode.POLICY_DENIED,
                "Input path must be a regular file",
                reason="PATH_CONFINEMENT_VIOLATION",
            )
        if st.st_size > max_bytes:
            raise AiForgeError(
                ErrorCode.RESOURCE_LIMIT,
                f"Input file exceeds {max_bytes} byte limit",
                reason="LIMIT_EXCEEDED",
            )
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = os.read(fd, 65_536)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                raise AiForgeError(
                    ErrorCode.RESOURCE_LIMIT,
                    f"Input file exceeds {max_bytes} byte limit",
                    reason="LIMIT_EXCEEDED",
                )
            chunks.append(chunk)
    finally:
        os.close(fd)
    return b"".join(chunks).decode("utf-8-sig")


def detect_tacit_terms(text: str) -> list[str]:
    """Return sorted unique lowercase tacit failure/risk terms found in text."""
    return sorted({m.group(0).lower() for m in TACIT_PATTERN.finditer(text or "")})


def is_status_noise(text: str, source_type: str = "github_issue_comment") -> bool:
    """Identify boilerplate status comments eligible for quarantine."""
    if source_type == "paper_csv":
        return False
    stripped = (text or "").strip()
    if not stripped or STATUS_NOISE_PATTERN.search(stripped):
        return True
    return len(stripped) < 40 and "http" not in stripped.lower() and "doi" not in stripped.lower()


def classify_record(record: dict[str, Any]) -> dict[str, Any]:
    """Tag tacit signals and route between IDEA_EVIDENCE and quarantine."""
    out = dict(record)
    tacit_terms = detect_tacit_terms(f"{out.get('title', '')}\n{out.get('text', '')}")
    has_tacit = bool(tacit_terms)
    status_noise = is_status_noise(out.get("text", ""), str(out.get("source_type", "")))
    out["has_tacit_signal"] = has_tacit
    out["tacit_terms"] = tacit_terms
    out["rescued_from_status_noise"] = bool(status_noise and has_tacit)
    out["classification"] = "QUARANTINED_STATUS_NOISE" if (status_noise and not has_tacit) else "IDEA_EVIDENCE"
    return out


def _paper_doc_id(doi: str, index: int) -> str:
    match = ARXIV_DOI_RE.search(doi or "")
    if match:
        return f"paper:{match.group(1)}"
    clean = re.sub(r"[^A-Za-z0-9._-]+", "_", (doi or "").strip()).strip("_")
    return f"paper:{clean}" if clean else f"paper:row{index:02d}"


def load_papers_csv(path: Path, project_scope: str = "papers_csv") -> list[dict[str, Any]]:
    """Load papers CSV into normalized raw records with size and symlink guards."""
    raw_text = _read_text_nofollow(path)
    records: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    reader = csv.DictReader(raw_text.splitlines())
    for idx, row in enumerate(reader, start=1):
        if idx > MAX_RECORDS:
            raise AiForgeError(
                ErrorCode.RESOURCE_LIMIT,
                f"CSV exceeds {MAX_RECORDS} record limit",
                reason="LIMIT_EXCEEDED",
            )
        doi = (row.get("DOI") or "").strip()
        doc_id = _paper_doc_id(doi, idx)
        if doc_id in seen_ids:
            doc_id = f"{doc_id}_{idx}"
        seen_ids.add(doc_id)
        parts = [f"{k}: {(row.get(k) or '').strip()}" for k in _TEXT_FIELDS if (row.get(k) or "").strip()]
        if doi:
            parts.insert(1, f"DOI: {doi}")
        text = "\n".join(parts)[:MAX_RECORD_TEXT_CHARS]
        records.append({
            "doc_id": doc_id,
            "project_scope": project_scope,
            "source_type": "paper_csv",
            "source_ref": doi or (row.get("SciSpace Link") or ""),
            "title": " ".join((row.get("Paper Title") or "").split())[:512],
            "text": text,
            "date": (row.get("Date") or "").strip()[:32],
            "raw_metadata": {
                "first_author": (row.get("First Author") or "").strip()[:256],
                "journal": (row.get("Journal") or "").strip()[:256],
                "pdf_link": (row.get("PDF Link") or "").strip()[:512],
                "scispace_link": (row.get("SciSpace Link") or "").strip()[:512],
            },
        })
    return records


def load_issue_comments_json(path: Path, project_scope: str = "issue_comments") -> list[dict[str, Any]]:
    """Load issue comments JSON array into normalized raw records (rejects NaN/Inf)."""
    raw_text = _read_text_nofollow(path)
    try:
        data = json.loads(raw_text, parse_constant=_reject_nan_constant)
    except (json.JSONDecodeError, ValueError) as exc:
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            "Comments JSON is invalid or contains NaN/Infinity",
            reason="BAD_VALUE",
        ) from exc
    if not isinstance(data, list):
        raise ValueError(f"Expected JSON list of comments in {path}")
    if len(data) > MAX_RECORDS:
        raise AiForgeError(
            ErrorCode.RESOURCE_LIMIT,
            f"Comments JSON exceeds {MAX_RECORDS} record limit",
            reason="LIMIT_EXCEEDED",
        )
    records: list[dict[str, Any]] = []
    for idx, item in enumerate(data, start=1):
        if not isinstance(item, dict):
            raise AiForgeError(
                ErrorCode.INVALID_ARGUMENT,
                "Each comment entry must be a JSON object",
                reason="BAD_TYPE",
            )
        cid = item.get("id", idx)
        body = str(item.get("body") or "").strip()[:MAX_RECORD_TEXT_CHARS]
        first_line = body.splitlines()[0].lstrip("# ").strip() if body else f"comment {cid}"
        user = (item.get("user") or {}).get("login", "") if isinstance(item.get("user"), dict) else ""
        created = str(item.get("created_at") or "")
        records.append({
            "doc_id": f"comment:{cid}",
            "project_scope": project_scope,
            "source_type": "github_issue_comment",
            "source_ref": str(item.get("html_url") or f"comment#{cid}")[:512],
            "title": first_line[:140],
            "text": body,
            "date": created[:10],
            "raw_metadata": {
                "comment_id": cid,
                "user": str(user)[:128],
                "created_at": created[:64],
                "updated_at": str(item.get("updated_at") or "")[:64],
            },
        })
    return records


def _write_jsonl_atomic(out_dir: Path, filename: str, rows: list[dict[str, Any]]) -> None:
    ensure_secure_dir(out_dir)
    target = confine_path(out_dir, filename)
    lines = [
        json.dumps(row, ensure_ascii=False, allow_nan=False)
        for row in rows
    ]
    payload = ("\n".join(lines) + "\n") if lines else ""
    atomic_write_text(target, payload)


def ingest(
    raw_dir: Path | None = None,
    out_dir: Path | None = None,
    *,
    papers_csv: Path | None = None,
    comments_json: Path | None = None,
) -> dict[str, int]:
    """Ingest raw sources into corpus.jsonl + quarantine.jsonl with zero data loss."""
    data_dir = out_dir if out_dir is not None else resolve_data_dir()
    src_dir = raw_dir if raw_dir is not None else (data_dir / "raw")
    csv_path = papers_csv if papers_csv is not None else (src_dir / DEFAULT_PAPERS_FILENAME)
    json_path = comments_json if comments_json is not None else (src_dir / DEFAULT_COMMENTS_FILENAME)

    raw_records: list[dict[str, Any]] = []
    if csv_path.exists() or csv_path.is_symlink():
        raw_records.extend(load_papers_csv(csv_path))
    if json_path.exists() or json_path.is_symlink():
        raw_records.extend(load_issue_comments_json(json_path))

    corpus: list[dict[str, Any]] = []
    quarantine: list[dict[str, Any]] = []
    tacit_count = rescued = 0
    for rec in raw_records:
        c = classify_record(rec)
        tacit_count += int(c["has_tacit_signal"])
        rescued += int(c["rescued_from_status_noise"])
        (quarantine if c["classification"] == "QUARANTINED_STATUS_NOISE" else corpus).append(c)

    _write_jsonl_atomic(data_dir, "corpus.jsonl", corpus)
    _write_jsonl_atomic(data_dir, "quarantine.jsonl", quarantine)
    return {
        "total": len(raw_records),
        "corpus": len(corpus),
        "quarantine": len(quarantine),
        "tacit_signal": tacit_count,
        "rescued_from_noise": rescued,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ingest raw CSV/JSON into corpus & quarantine JSONL.")
    parser.add_argument("--raw-dir", type=Path, default=None)
    parser.add_argument("--out-dir", type=Path, default=None)
    parser.add_argument("--papers-csv", type=Path, default=None)
    parser.add_argument("--comments-json", type=Path, default=None)
    args = parser.parse_args(argv)
    s = ingest(
        raw_dir=args.raw_dir,
        out_dir=args.out_dir,
        papers_csv=args.papers_csv,
        comments_json=args.comments_json,
    )
    print(
        f"ingested total={s['total']} corpus={s['corpus']} "
        f"quarantine={s['quarantine']} tacit={s['tacit_signal']} rescued={s['rescued_from_noise']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
