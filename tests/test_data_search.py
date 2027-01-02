"""Unit tests for pure-stdlib AiForge ingestor and SQLite FTS5 search."""

from __future__ import annotations

import ast
import io
import json
import os
import sqlite3
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from aiforge import ingestor, search

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data"
CORPUS_PATH = DATA_DIR / "corpus.jsonl"
QUARANTINE_PATH = DATA_DIR / "quarantine.jsonl"
DB_PATH = DATA_DIR / "search.db"


def _read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


class TestDataAndSearch(unittest.TestCase):
    def test_zero_forbidden_imports(self) -> None:
        forbidden = {"sqlite_vec", "model2vec", "torch", "uniforge", "unimemory", "unigov", "univerify", "uniskill"}
        for name in ("ingestor.py", "search.py"):
            tree = ast.parse((REPO_ROOT / "src" / "aiforge" / name).read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotIn(alias.name.split(".")[0], forbidden)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    self.assertNotIn(node.module.split(".")[0], forbidden)

    @unittest.skipUnless(
        CORPUS_PATH.is_file() and QUARANTINE_PATH.is_file() and (DATA_DIR / "raw" / "issue_48_sample.json").is_file(),
        "local gitignored data/ fixture not present",
    )
    def test_ingestion_counts_and_zero_data_loss(self) -> None:
        corpus = _read_jsonl(CORPUS_PATH)
        quarantine = _read_jsonl(QUARANTINE_PATH)
        raw_comments = json.loads((DATA_DIR / "raw" / "issue_48_sample.json").read_text(encoding="utf-8"))
        self.assertEqual(len(raw_comments), 40)
        self.assertEqual(len(corpus) + len(quarantine), 16 + 40)
        self.assertEqual(sum(1 for r in corpus if r["project_scope"] == "papers_csv"), 16)
        issue_all = [r for r in corpus + quarantine if r["project_scope"] == "uniai_issue48"]
        self.assertEqual(len(issue_all), 40)
        self.assertTrue(all(r["classification"] == "IDEA_EVIDENCE" for r in corpus))
        self.assertTrue(all(r["classification"] == "QUARANTINED_STATUS_NOISE" for r in quarantine))
        self.assertTrue(all(not r["has_tacit_signal"] for r in quarantine))
        self.assertGreaterEqual(len(quarantine), 1)

    def test_tacit_failure_preservation(self) -> None:
        keywords = [
            "DRIFT", "INACCESSIBLE", "FAIL", "bug", "OOM", "error", "retract",
            "mismatch", "confound", "bypass", "crash", "block", "NOT_VERIFIED",
            "INSUFFICIENT_EVIDENCE",
        ]
        for kw in keywords:
            rec = ingestor.classify_record({
                "doc_id": f"t:{kw}",
                "project_scope": "sample_notes",
                "source_type": "github_issue_comment",
                "title": "A4/A6 scheduled assurance recheck",
                "text": f"A4/A6 scheduled assurance recheck — observed {kw} on tip.",
            })
            self.assertEqual(rec["classification"], "IDEA_EVIDENCE", msg=kw)
            self.assertTrue(rec["has_tacit_signal"], msg=kw)
            self.assertTrue(rec["rescued_from_status_noise"], msg=kw)

        clean_noise = ingestor.classify_record({
            "doc_id": "t:noise",
            "project_scope": "sample_notes",
            "source_type": "github_issue_comment",
            "title": "A4/A6 correction",
            "text": "A4/A6 correction — counts and verdicts unchanged.",
        })
        self.assertEqual(clean_noise["classification"], "QUARANTINED_STATUS_NOISE")
        self.assertFalse(clean_noise["has_tacit_signal"])

        if CORPUS_PATH.is_file():
            corpus = _read_jsonl(CORPUS_PATH)
            self.assertGreater(sum(1 for r in corpus if r.get("rescued_from_status_noise")), 0)

    def test_hinglish_variants_and_devanagari(self) -> None:
        groups = [
            ("samjh", "samajh", "smjh"),
            ("kya", "kyaa", "kyaaaa"),
            ("nhi", "nahi", "nahin"),
            ("btao", "batao"),
            ("kre", "kare", "karo"),
            ("hai", "h", "hain"),
            ("kyu", "kyun"),
            ("mein", "me"),
            ("chahiye", "chahie"),
            ("kaise", "kese"),
            ("galti", "galati"),
            ("yaad", "yad"),
            ("pata", "pta"),
            ("rha", "raha"),
            ("hoga", "hga"),
            ("aya", "aaya"),
        ]
        for grp in groups:
            norms = {search.normalize_token(tok) for tok in grp}
            self.assertEqual(len(norms), 1, msg=f"mismatch for {grp}: {norms}")

        self.assertEqual(search.tokenize("समझ नहीं आया 2608.05179"), ["समझ", "नहीं", "आया", "2608.05179"])
        self.assertEqual(search.normalize_token("नहीं"), "नहीं")

        with tempfile.TemporaryDirectory() as td:
            corpus = Path(td) / "corpus.jsonl"
            db = Path(td) / "search.db"
            docs = [
                {"doc_id": "h1", "project_scope": "notes", "title": "Note 1", "text": "samajh nahi kyaa galti hui समझ नहीं आया"},
                {"doc_id": "h2", "project_scope": "notes", "title": "Note 2", "text": "unrelated quantum lattice geometry"},
            ]
            corpus.write_text("\n".join(json.dumps(d, ensure_ascii=False) for d in docs) + "\n", encoding="utf-8")
            search.build_index(corpus, db)
            for q in ("smjh", "samjh", "nhi", "kya", "समझ", "नहीं"):
                hits = search.search(q, project_scope="notes", db_path=db, limit=3)
                self.assertEqual(hits[0]["doc_id"], "h1", msg=q)
            self.assertEqual(os.stat(db).st_mode & 0o777, 0o600)

    def test_synthetic_doi_scope_isolation_and_cli(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            corpus = Path(td) / "corpus.jsonl"
            db = Path(td) / "search.db"
            docs = [
                {"doc_id": "paper:2608.05179", "project_scope": "papers_csv", "title": "Survey", "text": "claim drift 10.48550/arxiv.2608.05179"},
                {"doc_id": "note:1", "project_scope": "lab_notes", "title": "Note", "text": "samjh nahi aya claim drift OOM crash"},
            ]
            corpus.write_text("\n".join(json.dumps(d) for d in docs) + "\n", encoding="utf-8")
            search.build_index(corpus, db)

            hits = search.search("2608.05179", project_scope=None, db_path=db, limit=5)
            self.assertEqual(hits[0]["doc_id"], "paper:2608.05179")
            self.assertLess(hits[0]["bm25"], 0.0)
            self.assertAlmostEqual(hits[0]["score"], -hits[0]["bm25"])

            scoped = search.search("claim drift", project_scope="papers_csv", db_path=db, limit=5)
            self.assertTrue(scoped and all(h["project_scope"] == "papers_csv" for h in scoped))
            self.assertEqual(search.search("claim drift", project_scope="", db_path=db, limit=5), [])
            search.search('OOM: crash/bug "quoted" - * AND OR', project_scope=None, db_path=db, limit=3)

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = search.main(["samjh nahi aya claim drift", "--limit", "5", "--db", str(db)])
            self.assertEqual(rc, 0)
            lines = [ln for ln in buf.getvalue().splitlines() if ln.strip()]
            self.assertLessEqual(len(lines), 10)
            self.assertGreaterEqual(len(lines), 2)

            self.assertEqual(os.stat(db).st_mode & 0o777, 0o600)
            conn = sqlite3.connect(str(db))
            try:
                self.assertEqual(conn.execute("PRAGMA journal_mode").fetchone()[0].lower(), "wal")
            finally:
                conn.close()

    @unittest.skipUnless(DB_PATH.is_file(), "local gitignored data/search.db not present")
    def test_exact_doi_lookup(self) -> None:
        for q in ("2608.05179", "10.48550/arxiv.2608.05179"):
            hits = search.search(q, project_scope=None, db_path=DB_PATH, limit=5)
            self.assertGreaterEqual(len(hits), 1, msg=q)
            self.assertEqual(hits[0]["doc_id"], "paper:2608.05179", msg=q)
            self.assertEqual(hits[0]["project_scope"], "papers_csv")
            self.assertLess(hits[0]["bm25"], 0.0)
            self.assertAlmostEqual(hits[0]["score"], -hits[0]["bm25"])

    def test_bm25_sign_ordering_and_no_temporal_decay(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            corpus = Path(td) / "corpus.jsonl"
            db = Path(td) / "search.db"
            filler = " ".join(["background"] * 120)
            docs = [
                {"doc_id": "old_strong", "project_scope": "s", "title": "Verification gap", "date": "2018-01-01",
                 "text": "verification verification verification gap audit claim"},
                {"doc_id": "new_weak", "project_scope": "s", "title": "Daily log", "date": "2027-01-01",
                 "text": f"{filler} verification"},
                {"doc_id": "decoy_1", "project_scope": "s", "title": "Other A", "date": "2025-01-01", "text": "alpha beta gamma"},
                {"doc_id": "decoy_2", "project_scope": "s", "title": "Other B", "date": "2025-01-02", "text": "delta epsilon zeta"},
                {"doc_id": "decoy_3", "project_scope": "s", "title": "Other C", "date": "2025-01-03", "text": "eta theta iota"},
            ]
            corpus.write_text("\n".join(json.dumps(d) for d in docs) + "\n", encoding="utf-8")
            search.build_index(corpus, db)
            hits = search.search("verification", project_scope="s", db_path=db, limit=5)
            self.assertEqual([h["doc_id"] for h in hits[:2]], ["old_strong", "new_weak"])
            self.assertLess(hits[0]["bm25"], hits[1]["bm25"])
            self.assertLess(hits[1]["bm25"], 0.0)
            self.assertGreater(hits[0]["score"], hits[1]["score"])
            self.assertAlmostEqual(hits[0]["score"], -hits[0]["bm25"])

    @unittest.skipUnless(DB_PATH.is_file(), "local gitignored data/search.db not present")
    def test_project_scope_isolation_and_cli(self) -> None:
        papers_only = search.search("samjh nahi aya claim drift", project_scope="papers_csv", db_path=DB_PATH, limit=20)
        self.assertGreater(len(papers_only), 0)
        self.assertTrue(all(h["project_scope"] == "papers_csv" for h in papers_only))

        issue_only = search.search("samjh nahi aya claim drift", project_scope="uniai_issue48", db_path=DB_PATH, limit=20)
        self.assertGreater(len(issue_only), 0)
        self.assertTrue(all(h["project_scope"] == "uniai_issue48" for h in issue_only))

        self.assertEqual(search.search("claim drift", project_scope="", db_path=DB_PATH, limit=5), [])
        all_scopes = search.search("samjh nahi aya claim drift", project_scope=None, db_path=DB_PATH, limit=10)
        self.assertEqual({h["project_scope"] for h in all_scopes}, {"papers_csv", "uniai_issue48"})

        # Punctuation / FTS5 operator characters must not throw syntax errors.
        search.search('OOM: crash/bug "quoted" - * AND OR', project_scope=None, db_path=DB_PATH, limit=3)

        # CLI <= 10 lines for phone readability.
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = search.main(["samjh nahi aya claim drift", "--limit", "5", "--db", str(DB_PATH)])
        self.assertEqual(rc, 0)
        lines = [ln for ln in buf.getvalue().splitlines() if ln.strip()]
        self.assertLessEqual(len(lines), 10)
        self.assertGreaterEqual(len(lines), 2)

        # DB is WAL mode and 0600.
        self.assertEqual(os.stat(DB_PATH).st_mode & 0o777, 0o600)
        conn = sqlite3.connect(str(DB_PATH))
        try:
            self.assertEqual(conn.execute("PRAGMA journal_mode").fetchone()[0].lower(), "wal")
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
