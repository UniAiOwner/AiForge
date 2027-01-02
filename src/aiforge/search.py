"""Pure-stdlib SQLite FTS5 search with Romanized Hinglish normalization.

Zero external deps (no sqlite-vec, model2vec, or torch). FTS5 bm25() returns
negative values (more negative = better); sort ASC and report score = -bm25
(never abs()). Zero temporal decay on stable facts/papers.
Search opens SQLite strictly read-only (``?mode=ro``, ``uri=True``) with
``O_NOFOLLOW``, ``confine_path``, ``busy_timeout=1000``, and token/length caps.
"""

from __future__ import annotations

import argparse
import errno
import json
import os
import re
import sqlite3
import stat
import time
import urllib.parse
from pathlib import Path
from typing import Any

from aiforge.config import confine_path, ensure_secure_dir, resolve_data_dir
from aiforge.contracts import AiForgeError, ErrorCode
from aiforge.fencing import wrap_untrusted_excerpt

MAX_QUERY_CHARS = 256
MAX_QUERY_TOKENS = 32
MAX_LIMIT_MCP = 10
MAX_LIMIT_CLI = 9
BUSY_TIMEOUT_MS = 1000
MAX_CORPUS_BYTES = 32 * 1024 * 1024
SCOPE_RE = re.compile(r"^[A-Za-z0-9._:-]{1,64}$")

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


def _reject_nan_constant(token: str) -> Any:
    raise ValueError(f"Non-standard JSON constant not allowed: {token}")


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


def _ensure_0600_nosymlink(path: Path) -> None:
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return
    if stat.S_ISLNK(st.st_mode):
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Refusing symlink SQLite file",
            reason="PATH_CONFINEMENT_VIOLATION",
        )
    if stat.S_ISREG(st.st_mode):
        os.chmod(path, 0o600)


def _check_regular_nofollow(path: Path, *, allow_missing: bool = False) -> bool:
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
    except FileNotFoundError:
        if allow_missing:
            return False
        raise AiForgeError(
            ErrorCode.NOT_FOUND,
            "Search index not found",
            reason="SEARCH_INDEX_MISSING",
        )
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise AiForgeError(
                ErrorCode.POLICY_DENIED,
                "Refusing to follow symlink search database",
                reason="PATH_CONFINEMENT_VIOLATION",
            ) from exc
        raise
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise AiForgeError(
                ErrorCode.POLICY_DENIED,
                "Search database path must be a regular file",
                reason="PATH_CONFINEMENT_VIOLATION",
            )
    finally:
        os.close(fd)
    return True


def _check_sidecars_not_symlinks(db_path: Path) -> None:
    for suffix in ("-wal", "-shm"):
        side = Path(f"{db_path}{suffix}")
        try:
            st = os.lstat(side)
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(st.st_mode):
            raise AiForgeError(
                ErrorCode.POLICY_DENIED,
                "Refusing symlink SQLite sidecar file",
                reason="PATH_CONFINEMENT_VIOLATION",
            )


def _confine_if_needed(db_path: Path, data_root: Path | None) -> Path:
    if "\x00" in str(db_path):
        raise AiForgeError(
            ErrorCode.POLICY_DENIED,
            "Null byte in search path",
            reason="PATH_CONFINEMENT_VIOLATION",
        )
    if data_root is not None:
        return confine_path(data_root, db_path)
    return db_path


def _connect_rw(db_path: Path) -> sqlite3.Connection:
    ensure_secure_dir(db_path.parent)
    _check_sidecars_not_symlinks(db_path)
    flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(db_path, flags, 0o600)
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise AiForgeError(
                ErrorCode.POLICY_DENIED,
                "Refusing to follow symlink search database",
                reason="PATH_CONFINEMENT_VIOLATION",
            ) from exc
        raise
    try:
        os.fchmod(fd, 0o600)
    finally:
        os.close(fd)
    conn = sqlite3.connect(str(db_path), timeout=BUSY_TIMEOUT_MS / 1000.0)
    conn.row_factory = sqlite3.Row
    conn.execute(f"PRAGMA busy_timeout = {BUSY_TIMEOUT_MS};")
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn


def _connect_ro(
    db_path: Path,
    *,
    data_root: Path | None = None,
    timeout_ms: int = BUSY_TIMEOUT_MS,
    progress_deadline: float | None = None,
) -> sqlite3.Connection:
    target = _confine_if_needed(db_path, data_root)
    _check_regular_nofollow(target, allow_missing=False)
    _check_sidecars_not_symlinks(target)
    resolved = target.resolve(strict=True)
    uri = f"file:{urllib.parse.quote(str(resolved))}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=max(0.1, timeout_ms / 1000.0))
    conn.row_factory = sqlite3.Row
    conn.execute(f"PRAGMA busy_timeout = {int(timeout_ms)};")
    conn.execute("PRAGMA query_only = ON;")
    if progress_deadline is not None:
        conn.set_progress_handler(
            lambda: 1 if time.monotonic() > progress_deadline else 0,
            1000,
        )
    return conn


def _read_corpus_docs(corpus_path: Path) -> list[dict[str, Any]]:
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(corpus_path, flags)
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise AiForgeError(
                ErrorCode.POLICY_DENIED,
                "Refusing to follow symlink corpus file",
                reason="PATH_CONFINEMENT_VIOLATION",
            ) from exc
        raise
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_size > MAX_CORPUS_BYTES:
            raise AiForgeError(
                ErrorCode.RESOURCE_LIMIT if st.st_size > MAX_CORPUS_BYTES else ErrorCode.POLICY_DENIED,
                "Corpus file invalid or exceeds size cap",
                reason="LIMIT_EXCEEDED" if st.st_size > MAX_CORPUS_BYTES else "PATH_CONFINEMENT_VIOLATION",
            )
        raw = os.read(fd, MAX_CORPUS_BYTES + 1)
    finally:
        os.close(fd)
    if len(raw) > MAX_CORPUS_BYTES:
        raise AiForgeError(
            ErrorCode.RESOURCE_LIMIT,
            "Corpus file exceeds size cap",
            reason="LIMIT_EXCEEDED",
        )
    text = raw.decode("utf-8")
    return [
        json.loads(line, parse_constant=_reject_nan_constant)
        for line in text.splitlines()
        if line.strip()
    ]


def build_index(
    corpus_path: Path | None = None,
    db_path: Path | None = None,
    *,
    data_root: Path | None = None,
) -> int:
    """Build WAL-mode 0600 SQLite FTS5 index from corpus JSONL."""
    default_dir = resolve_data_dir() if (corpus_path is None or db_path is None) else None
    c_path = corpus_path if corpus_path is not None else (default_dir / "corpus.jsonl")
    d_path = db_path if db_path is not None else (default_dir / "search.db")
    c_path = _confine_if_needed(c_path, data_root)
    d_path = _confine_if_needed(d_path, data_root)
    docs = _read_corpus_docs(c_path)
    conn = _connect_rw(d_path)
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
        _ensure_0600_nosymlink(Path(f"{d_path}{suffix}"))
    return len(docs)


def _build_fts_query(tokens: list[str]) -> str:
    clauses: list[str] = []
    seen: set[tuple[str, str]] = set()
    for tok in tokens:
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


def _make_excerpt(title: str, text: str, query_norms: set[str], max_len: int = 4000) -> str:
    body = text or title or ""
    if len(body) <= max_len:
        return body
    for line in body.splitlines():
        if query_norms & {normalize_token(t) for t in tokenize(line)}:
            return line[:max_len]
    return body[:max_len]


def validate_scope(project_scope: Any, *, require_scope: bool) -> str | None:
    """Validate scope; reject None/''/'*' when ``require_scope=True`` (MCP)."""
    if require_scope:
        if not isinstance(project_scope, str) or not project_scope or project_scope == "*" or not SCOPE_RE.match(project_scope):
            raise AiForgeError(
                ErrorCode.POLICY_DENIED,
                "project_scope is required and must be a single valid scope identifier",
                reason="SCOPE_VIOLATION",
            )
        return project_scope
    if project_scope is None:
        return None
    if not isinstance(project_scope, str):
        raise AiForgeError(
            ErrorCode.INVALID_ARGUMENT,
            "project_scope must be a string or null",
            reason="BAD_TYPE",
        )
    return project_scope


def search(
    query: str,
    project_scope: str | None,
    db_path: Path | None = None,
    limit: int = 5,
    *,
    require_scope: bool = False,
    max_limit: int = MAX_LIMIT_MCP,
    data_root: Path | None = None,
    deadline_sec: float | None = 5.0,
) -> list[dict[str, Any]]:
    """Search FTS5 read-only with scope enforcement and hard query/token/limit caps.

    Orders ASC on SQLite FTS5 bm25() (more negative = better) and exposes
    positive ``score = -bm25_raw`` (no abs(), no temporal decay).
    """
    if not isinstance(query, str):
        raise AiForgeError(ErrorCode.INVALID_ARGUMENT, "query must be a string", reason="BAD_TYPE")
    if len(query) > MAX_QUERY_CHARS:
        raise AiForgeError(
            ErrorCode.RESOURCE_LIMIT,
            f"query exceeds {MAX_QUERY_CHARS} characters",
            reason="LIMIT_EXCEEDED",
        )
    if isinstance(limit, bool) or not isinstance(limit, int):
        raise AiForgeError(ErrorCode.INVALID_ARGUMENT, "limit must be an integer", reason="BAD_TYPE")
    if limit < 1 or limit > max_limit:
        raise AiForgeError(
            ErrorCode.RESOURCE_LIMIT,
            f"limit must be between 1 and {max_limit}",
            reason="LIMIT_EXCEEDED",
        )

    scope = validate_scope(project_scope, require_scope=require_scope)
    if scope == "":
        return []

    tokens = tokenize(query)
    if len(tokens) > MAX_QUERY_TOKENS:
        raise AiForgeError(
            ErrorCode.RESOURCE_LIMIT,
            f"query exceeds {MAX_QUERY_TOKENS} tokens",
            reason="LIMIT_EXCEEDED",
        )
    fts_query = _build_fts_query(tokens)
    if not fts_query:
        return []

    target_db = db_path if db_path is not None else (resolve_data_dir() / "search.db")
    sql = (
        "SELECT d.doc_id, d.project_scope, d.title, d.source_ref, d.date, d.has_tacit_signal, d.text, "
        "bm25(docs_fts, 0.0, 0.0, 4.0, 3.0, 0.15) AS bm25_raw "
        "FROM docs_fts JOIN docs d ON d.doc_id = docs_fts.doc_id WHERE docs_fts MATCH ?"
    )
    params: list[Any] = [fts_query]
    if scope is not None:
        sql += " AND docs_fts.project_scope = ?"
        params.append(scope)
    sql += " ORDER BY bm25_raw ASC, d.doc_id ASC LIMIT ?"
    params.append(limit)

    deadline = (time.monotonic() + deadline_sec) if deadline_sec is not None else None
    conn = _connect_ro(target_db, data_root=data_root, progress_deadline=deadline)
    try:
        rows = conn.execute(sql, params).fetchall()
    except sqlite3.OperationalError as exc:
        if "interrupted" in str(exc).lower():
            raise AiForgeError(
                ErrorCode.TEMPORARY_UNAVAILABLE,
                "Search query timed out",
                reason="TIMEOUT",
                retryable=True,
            ) from exc
        raise
    finally:
        conn.close()

    q_norms = {normalize_token(t) for t in tokens}
    results: list[dict[str, Any]] = []
    for i, r in enumerate(rows, start=1):
        excerpt = _make_excerpt(r["title"], r["text"], q_norms)
        locator = str(r["source_ref"] or r["doc_id"])
        results.append({
            "rank": i,
            "doc_id": r["doc_id"],
            "project_scope": r["project_scope"],
            "bm25": float(r["bm25_raw"]),
            "score": -float(r["bm25_raw"]),
            "title": r["title"],
            "source_ref": r["source_ref"],
            "date": r["date"],
            "has_tacit_signal": bool(r["has_tacit_signal"]),
            "snippet": _make_snippet(r["title"], r["text"], q_norms),
            "fenced_snippet": wrap_untrusted_excerpt(locator, excerpt, source_id=str(r["doc_id"])),
        })
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Offline read-only SQLite FTS5 search for AiForge.")
    parser.add_argument("query", nargs="?", default="")
    scope_grp = parser.add_mutually_exclusive_group()
    scope_grp.add_argument("--scope", default=None)
    scope_grp.add_argument("--all-scopes", action="store_true")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--db", type=Path, default=None)
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--corpus", type=Path, default=None)
    args = parser.parse_args(argv)
    if args.build:
        data_dir = resolve_data_dir() if (args.corpus is None or args.db is None) else None
        corpus = args.corpus if args.corpus is not None else (data_dir / "corpus.jsonl")
        db = args.db if args.db is not None else (data_dir / "search.db")
        print(f"indexed docs={build_index(corpus, db)} db={db}")
        if not args.query:
            return 0
    if not args.query.strip():
        parser.error("query is required unless --build is passed")
    if not args.all_scopes and args.scope is None:
        parser.error("pass --scope <scope> or explicit --all-scopes")
    project_scope = None if args.all_scopes else args.scope
    clamped = max(1, min(args.limit, MAX_LIMIT_CLI))
    results = search(
        args.query,
        project_scope=project_scope,
        db_path=args.db,
        limit=clamped,
        require_scope=not args.all_scopes,
        max_limit=MAX_LIMIT_CLI,
    )
    scope_label = project_scope if project_scope is not None else "ALL"
    print(f"rank | doc_id | scope | score | snippet (scope={scope_label}, hits={len(results)})")
    for r in results[:MAX_LIMIT_CLI]:
        print(f"{r['rank']} | {r['doc_id']} | {r['project_scope']} | {r['score']:.3f} | {r['snippet']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
