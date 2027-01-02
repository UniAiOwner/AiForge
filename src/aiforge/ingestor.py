"""Pure-stdlib ingestor: CSV papers + Issue #48 JSON -> corpus/quarantine JSONL.

Never hard-deletes records. Status-like comments containing tacit failure or
risk terms stay in `corpus.jsonl` tagged `has_tacit_signal: true`.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_DIR = REPO_ROOT / "data"
DEFAULT_RAW_DIR = DEFAULT_DATA_DIR / "raw"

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
    """Load SciSpace papers CSV into normalized raw records."""
    records: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        for idx, row in enumerate(csv.DictReader(fh), start=1):
            doi = (row.get("DOI") or "").strip()
            doc_id = _paper_doc_id(doi, idx)
            if doc_id in seen_ids:
                doc_id = f"{doc_id}_{idx}"
            seen_ids.add(doc_id)
            parts = [f"{k}: {(row.get(k) or '').strip()}" for k in _TEXT_FIELDS if (row.get(k) or "").strip()]
            if doi:
                parts.insert(1, f"DOI: {doi}")
            records.append({
                "doc_id": doc_id,
                "project_scope": project_scope,
                "source_type": "paper_csv",
                "source_ref": doi or (row.get("SciSpace Link") or ""),
                "title": " ".join((row.get("Paper Title") or "").split()),
                "text": "\n".join(parts),
                "date": (row.get("Date") or "").strip(),
                "raw_metadata": {
                    "first_author": (row.get("First Author") or "").strip(),
                    "journal": (row.get("Journal") or "").strip(),
                    "pdf_link": (row.get("PDF Link") or "").strip(),
                    "scispace_link": (row.get("SciSpace Link") or "").strip(),
                },
            })
    return records


def load_issue_comments_json(path: Path, project_scope: str = "uniai_issue48") -> list[dict[str, Any]]:
    """Load GitHub issue comments JSON array into normalized raw records."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError(f"Expected JSON list of comments in {path}")
    records: list[dict[str, Any]] = []
    for idx, item in enumerate(data, start=1):
        cid = item.get("id", idx)
        body = (item.get("body") or "").strip()
        first_line = body.splitlines()[0].lstrip("# ").strip() if body else f"Issue #48 comment {cid}"
        user = (item.get("user") or {}).get("login", "") if isinstance(item.get("user"), dict) else ""
        created = str(item.get("created_at") or "")
        records.append({
            "doc_id": f"issue48:{cid}",
            "project_scope": project_scope,
            "source_type": "github_issue_comment",
            "source_ref": str(item.get("html_url") or f"issue48#{cid}"),
            "title": first_line[:140],
            "text": body,
            "date": created[:10],
            "raw_metadata": {"comment_id": cid, "user": user, "created_at": created, "updated_at": str(item.get("updated_at") or "")},
        })
    return records


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def ingest(raw_dir: Path = DEFAULT_RAW_DIR, out_dir: Path = DEFAULT_DATA_DIR) -> dict[str, int]:
    """Ingest raw sources into corpus.jsonl + quarantine.jsonl with zero data loss."""
    raw_records: list[dict[str, Any]] = []
    if (raw_dir / "scispace_papers.csv").exists():
        raw_records.extend(load_papers_csv(raw_dir / "scispace_papers.csv"))
    if (raw_dir / "issue_48_sample.json").exists():
        raw_records.extend(load_issue_comments_json(raw_dir / "issue_48_sample.json"))

    corpus: list[dict[str, Any]] = []
    quarantine: list[dict[str, Any]] = []
    tacit_count = rescued = 0
    for rec in raw_records:
        c = classify_record(rec)
        tacit_count += int(c["has_tacit_signal"])
        rescued += int(c["rescued_from_status_noise"])
        (quarantine if c["classification"] == "QUARANTINED_STATUS_NOISE" else corpus).append(c)

    _write_jsonl(out_dir / "corpus.jsonl", corpus)
    _write_jsonl(out_dir / "quarantine.jsonl", quarantine)
    return {
        "total": len(raw_records),
        "corpus": len(corpus),
        "quarantine": len(quarantine),
        "tacit_signal": tacit_count,
        "rescued_from_noise": rescued,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ingest raw CSV/JSON into corpus & quarantine JSONL.")
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_DATA_DIR)
    args = parser.parse_args(argv)
    s = ingest(raw_dir=args.raw_dir, out_dir=args.out_dir)
    print(f"ingested total={s['total']} corpus={s['corpus']} quarantine={s['quarantine']} tacit={s['tacit_signal']} rescued={s['rescued_from_noise']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
