"""Pure-stdlib SQLite FTS5 search with Romanized Hinglish normalization.

Zero external deps (no sqlite-vec, model2vec, or torch). FTS5 bm25() returns
negative values (more negative = better); sort ASC and report score = -bm25
(never abs()). Zero temporal decay on stable facts/papers.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_DIR = REPO_ROOT / "data"
DEFAULT_CORPUS_PATH = DEFAULT_DATA_DIR / "corpus.jsonl"
DEFAULT_DB_PATH = DEFAULT_DATA_DIR / "search.db"

_DEVANAGARI_RE = re.compile(r"^[\u0900-\u097F]+$")
_TOKEN_RE = re.compile(r"[\u0900-\u097F]+|[A-Za-z0-9]+(?:[._:/-][A-Za-z0-9]+)*")
_ID_SPLIT_RE = re.compile(r"[._:/-]+")
_VOWEL_REPEAT_RE = re.compile(r"([aeiou])\1+")
_ARXIV_DOI_RE = re.compile(r"arxiv\.(\d{4}\.\d{4,5}(?:v\d+)?)", re.IGNORECASE)

HINGLISH_MAP: dict[str, str] = {
    "samjh": "samajh", "samajh": "samajh", "smjh": "samajh",
    "kya": "kya", "kyaa": "kya",
    "nhi": "nahi", "nahi": "nahi", "nahin": "nahi",
    "btao": "batao", "batao": "batao",
    "kre": "karo", "kare": "karo", "karo": "karo",
    "hai": "hai", "h": "hai", "hain": "hai",
    "kyu": "kyu", "kyun": "kyu",
    "mein": "mein", "me": "mein",
    "chahiye": "chahiye", "chahie": "chahiye",
    "kaise": "kaise", "kese": "kaise",
    "galti": "galti", "galati": "galti",
    "yaad": "yaad", "yad": "yaad",
    "pata": "pata", "pta": "pata",
    "rha": "raha", "raha": "raha",
    "hoga": "hoga", "hga": "hoga",
}


def normalize_token(token: str) -> str:
    """Normalize Romanized Hinglish/English tokens; keep Devanagari intact."""
    tok = token.strip()
    if not tok or _DEVANAGARI_RE.match(tok):
        return tok
    low = tok.lower()
    if low in HINGLISH_MAP:
        return HINGLISH_MAP[low]
    if low.isalpha():
        collapsed = _VOWEL_REPEAT_RE.sub(r"\1", low)
        return HINGLISH_MAP.get(collapsed, collapsed)
    return low


def tokenize(text: str) -> list[str]:
    """Extract intact Devanagari words, DOIs/arXiv IDs, and alphanumeric tokens."""
    return _TOKEN_RE.findall(text or "")


def _expand_raw_tokens(tokens: list[str]) -> list[str]:
    out: list[str] = []
    for tok in tokens:
        if _DEVANAGARI_RE.match(tok):
            out.append(tok)
            continue
        out.append(tok.lower())
        if (m := _ARXIV_DOI_RE.search(tok)):
            out.append(m.group(1).lower())
        if _ID_SPLIT_RE.search(tok):
            out.extend(p.lower() for p in _ID_SPLIT_RE.split(tok) if p)
    return out


def _char_ngrams(tokens: list[str], min_n: int = 3, max_n: int = 5) -> list[str]:
    """Generate deduplicated char 3-5-grams on alpha/Devanagari words (skips IDs/hex)."""
    grams: set[str] = set()
    for tok in tokens:
        if len(tok) >= min_n and (tok.isalpha() or _DEVANAGARI_RE.match(tok)):
            for n in range(min_n, max_n + 1):
                grams.update(tok[i : i + n] for i in range(len(tok) - n + 1))
    return sorted(grams)


def _fts_quote(term: str) -> str:
    return '"' + term.replace('"', '""') + '"'


def _ensure_0600(path: Path) -> None:
    if path.exists():
        os.chmod(path, 0o600)


def _connect_rw(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    os.close(os.open(db_path, os.O_CREAT | os.O_RDWR, 0o600))
    _ensure_0600(db_path)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn


def build_index(corpus_path: Path = DEFAULT_CORPUS_PATH, db_path: Path = DEFAULT_DB_PATH) -> int:
    """Build WAL-mode 0600 SQLite FTS5 index from corpus JSONL."""
    docs = [json.loads(line) for line in corpus_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    conn = _connect_rw(db_path)
    try:
        with conn:
            conn.execute("DROP TABLE IF EXISTS docs_fts")
            conn.execute("DROP TABLE IF EXISTS docs")
            conn.execute(
                "CREATE TABLE docs (doc_id TEXT PRIMARY KEY, project_scope TEXT NOT NULL, title TEXT NOT NULL, "
                "source_ref TEXT NOT NULL, source_type TEXT NOT NULL, date TEXT NOT NULL, "
                "has_tacit_signal INTEGER NOT NULL DEFAULT 0, text TEXT NOT NULL)"
            )
            conn.execute(
                'CREATE VIRTUAL TABLE docs_fts USING fts5(doc_id UNINDEXED, project_scope UNINDEXED, '
                'raw_tokens, norm_tokens, char_ngrams, tokenize="unicode61 remove_diacritics 0 tokenchars \'.:_/-\'")'
            )
            for doc in docs:
                doc_id, scope = str(doc["doc_id"]), str(doc["project_scope"])
                title, ref, body = str(doc.get("title") or ""), str(doc.get("source_ref") or ""), str(doc.get("text") or "")
                raw_exp = _expand_raw_tokens(tokenize(f"{doc_id} {ref} {title} {body}"))
                norm_toks = [normalize_token(t) for t in raw_exp if t]
                ngrams = _char_ngrams(list(dict.fromkeys(norm_toks)))
                conn.execute("INSERT INTO docs VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
                    doc_id, scope, title, ref, str(doc.get("source_type") or ""),
                    str(doc.get("date") or ""), int(bool(doc.get("has_tacit_signal"))), body))
                conn.execute("INSERT INTO docs_fts VALUES (?, ?, ?, ?, ?)", (
                    doc_id, scope, " ".join(raw_exp), " ".join(norm_toks), " ".join(ngrams)))
        conn.execute("PRAGMA wal_checkpoint(PASSIVE);")
    finally:
        conn.close()
    for suffix in ("", "-wal", "-shm"):
        _ensure_0600(Path(f"{db_path}{suffix}"))
    return len(docs)


def _build_fts_query(query: str) -> str:
    clauses: list[str] = []
    seen: set[tuple[str, str]] = set()
    for tok in tokenize(query):
        raw_t = tok if _DEVANAGARI_RE.match(tok) else tok.lower()
        norm_t = normalize_token(tok)
        for col, term in (("raw_tokens", raw_t), ("norm_tokens", norm_t)):
            if term and (col, term) not in seen:
                seen.add((col, term))
                clauses.append(f"{col}:{_fts_quote(term)}")
        for g in ([] if _DEVANAGARI_RE.match(norm_t) else _char_ngrams([norm_t], 3, 5)):
            if ("char_ngrams", g) not in seen:
                seen.add(("char_ngrams", g))
                clauses.append(f"char_ngrams:{_fts_quote(g)}")
    return " OR ".join(clauses)


def _make_snippet(title: str, text: str, query_norms: set[str], max_len: int = 72) -> str:
    candidate = " ".join((title or text).split())
    for line in (text or "").splitlines():
        clean = " ".join(line.split())
        if clean and (query_norms & {normalize_token(t) for t in tokenize(clean)}):
            candidate = clean
            break
    return candidate if len(candidate) <= max_len else candidate[: max_len - 3].rstrip() + "..."


def search(query: str, project_scope: str | None, db_path: Path = DEFAULT_DB_PATH, limit: int = 5) -> list[dict[str, Any]]:
    """Search FTS5 with explicit `project_scope` (`None` = all scopes).

    Orders ASC on SQLite FTS5 bm25() (more negative = better) and exposes
    positive `score = -bm25_raw` (no abs(), no temporal decay).
    """
    fts_query = _build_fts_query(query) if limit > 0 else ""
    if not fts_query:
        return []
    sql = (
        "SELECT d.doc_id, d.project_scope, d.title, d.source_ref, d.date, d.has_tacit_signal, d.text, "
        "bm25(docs_fts, 0.0, 0.0, 4.0, 3.0, 0.15) AS bm25_raw "
        "FROM docs_fts JOIN docs d ON d.doc_id = docs_fts.doc_id WHERE docs_fts MATCH ?"
    )
    params: list[Any] = [fts_query]
    if project_scope is not None:
        sql += " AND docs_fts.project_scope = ?"
        params.append(project_scope)
    sql += " ORDER BY bm25_raw ASC, d.doc_id ASC LIMIT ?"
    params.append(limit)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(sql, params).fetchall()
    finally:
        conn.close()
    q_norms = {normalize_token(t) for t in tokenize(query)}
    return [{
        "rank": i, "doc_id": r["doc_id"], "project_scope": r["project_scope"],
        "bm25": float(r["bm25_raw"]), "score": -float(r["bm25_raw"]),
        "title": r["title"], "source_ref": r["source_ref"], "date": r["date"],
        "has_tacit_signal": bool(r["has_tacit_signal"]),
        "snippet": _make_snippet(r["title"], r["text"], q_norms),
    } for i, r in enumerate(rows, start=1)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Offline SQLite FTS5 search for AiForge.")
    parser.add_argument("query", nargs="?", default="")
    parser.add_argument("--scope", default=None)
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS_PATH)
    args = parser.parse_args(argv)
    if args.build:
        print(f"indexed docs={build_index(args.corpus, args.db)} db={args.db}")
        if not args.query:
            return 0
    if not args.query.strip():
        parser.error("query is required unless --build is passed")
    results = search(args.query, project_scope=args.scope, db_path=args.db, limit=max(1, min(args.limit, 9)))
    scope_label = args.scope if args.scope is not None else "ALL"
    print(f"rank | doc_id | scope | score | snippet (scope={scope_label}, hits={len(results)})")
    for r in results[:9]:
        print(f"{r['rank']} | {r['doc_id']} | {r['project_scope']} | {r['score']:.3f} | {r['snippet']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
