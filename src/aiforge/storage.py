"""SQLite WAL persistence, schema migrations, atomic CAS revisions, and idempotency."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from pydantic import ValidationError

from .afir_schema import AFIRDocument
from .canonical import canonicalize_afir, compute_afir_hash, verify_afir_hash
from .contracts import AiForgeError, ErrorCode, new_id, utc_now_iso
from .validator import VALIDATOR_VERSION


@dataclass(frozen=True)
class ProjectRecord:
    project_id: str
    slug: str
    name: str
    purpose: str
    tags: list[str]
    constraints: list[str]
    current_revision: int
    created_at: str
    updated_at: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "project_id": self.project_id,
            "slug": self.slug,
            "name": self.name,
            "purpose": self.purpose,
            "tags": self.tags,
            "constraints": self.constraints,
            "current_revision": self.current_revision,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


@dataclass(frozen=True)
class AFIRRevisionRecord:
    revision_id: str
    project_id: str
    revision_number: int
    schema_version: str
    afir_id: str
    parent_revision: int | None
    content_hash: str
    validator_version: str
    created_at: str
    actor_kind: str
    actor_id: str
    document: AFIRDocument
    hash_verified: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "revision_id": self.revision_id,
            "project_id": self.project_id,
            "revision_number": self.revision_number,
            "schema_version": self.schema_version,
            "afir_id": self.afir_id,
            "parent_revision": self.parent_revision,
            "content_hash": self.content_hash,
            "validator_version": self.validator_version,
            "created_at": self.created_at,
            "actor_kind": self.actor_kind,
            "actor_id": self.actor_id,
            "hash_verified": self.hash_verified,
            "document": self.document.model_dump(mode="json"),
        }


def _migration_001(conn: sqlite3.Connection) -> None:
    statements = [
        """
        CREATE TABLE IF NOT EXISTS projects (
            project_id TEXT PRIMARY KEY,
            slug TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            purpose TEXT NOT NULL,
            tags_json TEXT NOT NULL,
            constraints_json TEXT NOT NULL,
            current_revision INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS afir_revisions (
            revision_id TEXT PRIMARY KEY,
            project_id TEXT NOT NULL,
            revision_number INTEGER NOT NULL,
            schema_version TEXT NOT NULL,
            afir_id TEXT NOT NULL,
            parent_revision INTEGER,
            canonical_json TEXT NOT NULL,
            content_hash TEXT NOT NULL,
            validator_version TEXT NOT NULL,
            created_at TEXT NOT NULL,
            actor_kind TEXT NOT NULL,
            actor_id TEXT NOT NULL,
            FOREIGN KEY (project_id) REFERENCES projects(project_id) ON DELETE RESTRICT,
            UNIQUE (project_id, revision_number)
        )
        """,
        """
        CREATE INDEX IF NOT EXISTS idx_afir_revisions_project
            ON afir_revisions (project_id, revision_number)
        """,
        """
        CREATE TABLE IF NOT EXISTS idempotency_records (
            operation TEXT NOT NULL,
            idempotency_key TEXT NOT NULL,
            request_fingerprint TEXT NOT NULL,
            response_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            PRIMARY KEY (operation, idempotency_key)
        )
        """,
    ]
    for stmt in statements:
        conn.execute(stmt)


def _migration_002(conn: sqlite3.Connection) -> None:
    statements = [
        """
        CREATE TABLE IF NOT EXISTS evidence_records (
            evidence_id TEXT PRIMARY KEY,
            project_id TEXT NOT NULL,
            source_type TEXT NOT NULL,
            source_locator TEXT NOT NULL,
            content_excerpt TEXT NOT NULL,
            content_sha256 TEXT NOT NULL,
            trust_level TEXT NOT NULL,
            untrusted_data INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            FOREIGN KEY (project_id) REFERENCES projects(project_id) ON DELETE RESTRICT
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS claims (
            claim_id TEXT PRIMARY KEY,
            project_id TEXT NOT NULL,
            statement TEXT NOT NULL,
            conclusion TEXT NOT NULL,
            evaluation_method TEXT NOT NULL,
            rationale TEXT NOT NULL,
            uncertainty TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (project_id) REFERENCES projects(project_id) ON DELETE RESTRICT
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS claim_evidence_links (
            claim_id TEXT NOT NULL,
            evidence_id TEXT NOT NULL,
            stance TEXT NOT NULL,
            PRIMARY KEY (claim_id, evidence_id),
            FOREIGN KEY (claim_id) REFERENCES claims(claim_id) ON DELETE CASCADE,
            FOREIGN KEY (evidence_id) REFERENCES evidence_records(evidence_id) ON DELETE RESTRICT
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS assurance_records (
            assurance_id TEXT PRIMARY KEY,
            project_id TEXT NOT NULL,
            subject_ref TEXT NOT NULL,
            check_type TEXT NOT NULL,
            method TEXT NOT NULL,
            environment TEXT NOT NULL,
            outcome TEXT NOT NULL,
            trust_level TEXT NOT NULL,
            artifact_sha256 TEXT NOT NULL,
            adapter_output_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (project_id) REFERENCES projects(project_id) ON DELETE RESTRICT
        )
        """,
    ]
    for stmt in statements:
        conn.execute(stmt)


MIGRATIONS: list[tuple[int, str, Callable[[sqlite3.Connection], None]]] = [
    (1, "initial_phase1_afir_core", _migration_001),
    (2, "phase2_evidence_claims_assurance", _migration_002),
]


def _request_fingerprint(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class AiForgeStore:
    """SQLite WAL store for projects and immutable AF-IR revisions."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(
            self.db_path,
            timeout=5.0,
            isolation_level=None,
            check_same_thread=False,
        )
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        conn.execute("PRAGMA busy_timeout=5000;")
        return conn

    def _init_db(self) -> None:
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    applied_at TEXT NOT NULL
                );
                """
            )
            applied = {
                row["version"]
                for row in conn.execute("SELECT version FROM schema_migrations").fetchall()
            }
            for version, name, fn in MIGRATIONS:
                if version not in applied:
                    fn(conn)
                    conn.execute(
                        "INSERT INTO schema_migrations (version, name, applied_at) VALUES (?, ?, ?)",
                        (version, name, utc_now_iso()),
                    )
            conn.execute("COMMIT;")
        except Exception:
            conn.execute("ROLLBACK;")
            raise
        finally:
            conn.close()

    def applied_migrations(self) -> list[int]:
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT version FROM schema_migrations ORDER BY version ASC"
            ).fetchall()
            return [int(r["version"]) for r in rows]
        finally:
            conn.close()

    def create_project(
        self,
        *,
        slug: str,
        name: str,
        purpose: str,
        tags: list[str],
        constraints: list[str],
        idempotency_key: str,
    ) -> tuple[ProjectRecord, bool]:
        """Atomically create a project, respecting idempotency_key."""
        fp = _request_fingerprint(
            {
                "slug": slug,
                "name": name,
                "purpose": purpose,
                "tags": tags,
                "constraints": constraints,
            }
        )
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            existing_idem = conn.execute(
                "SELECT request_fingerprint, response_json FROM idempotency_records "
                "WHERE operation = ? AND idempotency_key = ?",
                ("project.create", idempotency_key),
            ).fetchone()
            if existing_idem is not None:
                if existing_idem["request_fingerprint"] != fp:
                    conn.execute("ROLLBACK;")
                    raise AiForgeError(
                        ErrorCode.DUPLICATE_REQUEST_MISMATCH,
                        "Idempotency key reused with different project parameters.",
                        details={"idempotency_key": idempotency_key},
                    )
                cached = json.loads(existing_idem["response_json"])
                conn.execute("COMMIT;")
                return ProjectRecord(**cached), True

            dup_slug = conn.execute(
                "SELECT project_id FROM projects WHERE slug = ?", (slug,)
            ).fetchone()
            if dup_slug is not None:
                conn.execute("ROLLBACK;")
                raise AiForgeError(
                    ErrorCode.CONFLICT_STALE_REVISION,
                    f"Project with slug '{slug}' already exists.",
                    details={"slug": slug},
                )

            now = utc_now_iso()
            project = ProjectRecord(
                project_id=new_id("proj"),
                slug=slug,
                name=name,
                purpose=purpose,
                tags=tags,
                constraints=constraints,
                current_revision=0,
                created_at=now,
                updated_at=now,
            )
            conn.execute(
                """
                INSERT INTO projects (
                    project_id, slug, name, purpose, tags_json, constraints_json,
                    current_revision, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    project.project_id,
                    project.slug,
                    project.name,
                    project.purpose,
                    json.dumps(project.tags),
                    json.dumps(project.constraints),
                    0,
                    project.created_at,
                    project.updated_at,
                ),
            )
            conn.execute(
                """
                INSERT INTO idempotency_records (
                    operation, idempotency_key, request_fingerprint, response_json, created_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                ("project.create", idempotency_key, fp, json.dumps(project.to_dict()), now),
            )
            conn.execute("COMMIT;")
            return project, False
        except AiForgeError:
            raise
        except Exception as exc:
            try:
                conn.execute("ROLLBACK;")
            except sqlite3.Error:
                pass
            raise AiForgeError(
                ErrorCode.INTERNAL_ERROR,
                "Failed to persist project.",
                details={"reason": type(exc).__name__},
            ) from exc
        finally:
            conn.close()

    def get_project(self, project_id: str) -> ProjectRecord:
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT * FROM projects WHERE project_id = ?", (project_id,)
            ).fetchone()
            if row is None:
                raise AiForgeError(
                    ErrorCode.NOT_FOUND,
                    f"Project '{project_id}' not found.",
                    details={"project_id": project_id},
                )
            try:
                tags = json.loads(row["tags_json"])
                constraints = json.loads(row["constraints_json"])
            except json.JSONDecodeError as exc:
                raise AiForgeError(
                    ErrorCode.INVARIANT_VIOLATION,
                    f"Corrupt metadata for project '{project_id}'.",
                    details={"project_id": project_id},
                ) from exc
            return ProjectRecord(
                project_id=row["project_id"],
                slug=row["slug"],
                name=row["name"],
                purpose=row["purpose"],
                tags=tags,
                constraints=constraints,
                current_revision=int(row["current_revision"]),
                created_at=row["created_at"],
                updated_at=row["updated_at"],
            )
        finally:
            conn.close()

    def publish_afir_revision(
        self,
        *,
        project_id: str,
        document: AFIRDocument,
        expected_parent_revision: int,
        idempotency_key: str,
        actor_kind: str,
        actor_id: str,
    ) -> tuple[AFIRRevisionRecord, bool]:
        """Atomically publish an immutable AF-IR revision with CAS and idempotency."""
        canonical_json = canonicalize_afir(document)
        content_hash = compute_afir_hash(document)
        fp = _request_fingerprint(
            {
                "project_id": project_id,
                "expected_parent_revision": expected_parent_revision,
                "content_hash": content_hash,
            }
        )
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            existing_idem = conn.execute(
                "SELECT request_fingerprint, response_json FROM idempotency_records "
                "WHERE operation = ? AND idempotency_key = ?",
                ("afir.publish", idempotency_key),
            ).fetchone()
            if existing_idem is not None:
                if existing_idem["request_fingerprint"] != fp:
                    conn.execute("ROLLBACK;")
                    raise AiForgeError(
                        ErrorCode.DUPLICATE_REQUEST_MISMATCH,
                        "Idempotency key reused with different AF-IR payload or parent revision.",
                        details={"idempotency_key": idempotency_key},
                    )
                cached = json.loads(existing_idem["response_json"])
                conn.execute("COMMIT;")
                doc_obj = AFIRDocument.model_validate(cached["document"])
                return (
                    AFIRRevisionRecord(
                        revision_id=cached["revision_id"],
                        project_id=cached["project_id"],
                        revision_number=cached["revision_number"],
                        schema_version=cached["schema_version"],
                        afir_id=cached["afir_id"],
                        parent_revision=cached["parent_revision"],
                        content_hash=cached["content_hash"],
                        validator_version=cached["validator_version"],
                        created_at=cached["created_at"],
                        actor_kind=cached["actor_kind"],
                        actor_id=cached["actor_id"],
                        document=doc_obj,
                        hash_verified=verify_afir_hash(doc_obj, cached["content_hash"]),
                    ),
                    True,
                )

            proj = conn.execute(
                "SELECT current_revision FROM projects WHERE project_id = ?",
                (project_id,),
            ).fetchone()
            if proj is None:
                conn.execute("ROLLBACK;")
                raise AiForgeError(
                    ErrorCode.NOT_FOUND,
                    f"Project '{project_id}' not found.",
                    details={"project_id": project_id},
                )

            current_rev = int(proj["current_revision"])
            if current_rev != expected_parent_revision:
                conn.execute("ROLLBACK;")
                raise AiForgeError(
                    ErrorCode.CONFLICT_STALE_REVISION,
                    f"Stale expected_parent_revision={expected_parent_revision}; current_revision={current_rev}.",
                    details={
                        "expected_parent_revision": expected_parent_revision,
                        "current_revision": current_rev,
                    },
                )

            next_rev = current_rev + 1
            now = utc_now_iso()
            record = AFIRRevisionRecord(
                revision_id=new_id("rev"),
                project_id=project_id,
                revision_number=next_rev,
                schema_version=document.schema_version,
                afir_id=document.afir_id,
                parent_revision=None if current_rev == 0 else current_rev,
                content_hash=content_hash,
                validator_version=VALIDATOR_VERSION,
                created_at=now,
                actor_kind=actor_kind,
                actor_id=actor_id,
                document=document,
                hash_verified=True,
            )
            conn.execute(
                """
                INSERT INTO afir_revisions (
                    revision_id, project_id, revision_number, schema_version, afir_id,
                    parent_revision, canonical_json, content_hash, validator_version,
                    created_at, actor_kind, actor_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.revision_id,
                    record.project_id,
                    record.revision_number,
                    record.schema_version,
                    record.afir_id,
                    record.parent_revision,
                    canonical_json,
                    record.content_hash,
                    record.validator_version,
                    record.created_at,
                    record.actor_kind,
                    record.actor_id,
                ),
            )
            conn.execute(
                "UPDATE projects SET current_revision = ?, updated_at = ? WHERE project_id = ?",
                (next_rev, now, project_id),
            )
            conn.execute(
                """
                INSERT INTO idempotency_records (
                    operation, idempotency_key, request_fingerprint, response_json, created_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                ("afir.publish", idempotency_key, fp, json.dumps(record.to_dict()), now),
            )
            conn.execute("COMMIT;")
            return record, False
        except AiForgeError:
            raise
        except sqlite3.IntegrityError as exc:
            try:
                conn.execute("ROLLBACK;")
            except sqlite3.Error:
                pass
            raise AiForgeError(
                ErrorCode.CONFLICT_STALE_REVISION,
                "Concurrent revision conflict.",
                details={"reason": str(exc)},
            ) from exc
        except Exception as exc:
            try:
                conn.execute("ROLLBACK;")
            except sqlite3.Error:
                pass
            raise AiForgeError(
                ErrorCode.INTERNAL_ERROR,
                "Failed to publish AF-IR revision.",
                details={"reason": type(exc).__name__},
            ) from exc
        finally:
            conn.close()

    def get_afir_revision(
        self,
        *,
        project_id: str,
        revision_number: int | None = None,
    ) -> AFIRRevisionRecord:
        """Retrieve an AF-IR revision and verify its canonical SHA-256 hash."""
        conn = self._connect()
        try:
            if revision_number is None:
                proj = conn.execute(
                    "SELECT current_revision FROM projects WHERE project_id = ?",
                    (project_id,),
                ).fetchone()
                if proj is None:
                    raise AiForgeError(
                        ErrorCode.NOT_FOUND,
                        f"Project '{project_id}' not found.",
                        details={"project_id": project_id},
                    )
                target_rev = int(proj["current_revision"])
                if target_rev == 0:
                    raise AiForgeError(
                        ErrorCode.NOT_FOUND,
                        f"Project '{project_id}' has no published AF-IR revisions yet.",
                        details={"project_id": project_id},
                    )
            else:
                target_rev = revision_number

            row = conn.execute(
                "SELECT * FROM afir_revisions WHERE project_id = ? AND revision_number = ?",
                (project_id, target_rev),
            ).fetchone()
            if row is None:
                raise AiForgeError(
                    ErrorCode.NOT_FOUND,
                    f"AF-IR revision {target_rev} not found for project '{project_id}'.",
                    details={"project_id": project_id, "revision_number": target_rev},
                )

            try:
                raw = json.loads(row["canonical_json"])
                doc = AFIRDocument.model_validate(raw)
            except (json.JSONDecodeError, ValidationError) as exc:
                raise AiForgeError(
                    ErrorCode.INVARIANT_VIOLATION,
                    f"Corrupt AF-IR revision {target_rev} in storage.",
                    details={"project_id": project_id, "revision_number": target_rev},
                ) from exc

            hash_ok = verify_afir_hash(doc, row["content_hash"])
            if not hash_ok:
                raise AiForgeError(
                    ErrorCode.INVARIANT_VIOLATION,
                    f"AF-IR revision {target_rev} failed SHA-256 integrity verification.",
                    details={"project_id": project_id, "revision_number": target_rev},
                )

            return AFIRRevisionRecord(
                revision_id=row["revision_id"],
                project_id=row["project_id"],
                revision_number=int(row["revision_number"]),
                schema_version=row["schema_version"],
                afir_id=row["afir_id"],
                parent_revision=row["parent_revision"],
                content_hash=row["content_hash"],
                validator_version=row["validator_version"],
                created_at=row["created_at"],
                actor_kind=row["actor_kind"],
                actor_id=row["actor_id"],
                document=doc,
                hash_verified=True,
            )
        finally:
            conn.close()

    def record_evidence(
        self,
        *,
        project_id: str,
        source_type: str,
        source_locator: str,
        content_excerpt: str,
        content_sha256: str,
        trust_level: str,
        idempotency_key: str,
    ) -> tuple[dict[str, Any], bool]:
        fp = _request_fingerprint(
            {
                "project_id": project_id,
                "source_type": source_type,
                "source_locator": source_locator,
                "content_sha256": content_sha256,
                "trust_level": trust_level,
            }
        )
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            existing = conn.execute(
                "SELECT request_fingerprint, response_json FROM idempotency_records "
                "WHERE operation = ? AND idempotency_key = ?",
                ("evidence.record", idempotency_key),
            ).fetchone()
            if existing is not None:
                if existing["request_fingerprint"] != fp:
                    conn.execute("ROLLBACK;")
                    raise AiForgeError(
                        ErrorCode.DUPLICATE_REQUEST_MISMATCH,
                        "Idempotency key reused with different evidence payload.",
                        details={"idempotency_key": idempotency_key},
                    )
                cached = json.loads(existing["response_json"])
                conn.execute("COMMIT;")
                return cached, True

            if not conn.execute("SELECT 1 FROM projects WHERE project_id = ?", (project_id,)).fetchone():
                conn.execute("ROLLBACK;")
                raise AiForgeError(ErrorCode.NOT_FOUND, f"Project '{project_id}' not found.")

            now = utc_now_iso()
            record = {
                "evidence_id": new_id("ev"),
                "project_id": project_id,
                "source_type": source_type,
                "source_locator": source_locator,
                "content_excerpt": content_excerpt,
                "content_sha256": content_sha256,
                "trust_level": trust_level,
                "untrusted_data": True,
                "created_at": now,
            }
            conn.execute(
                """
                INSERT INTO evidence_records (
                    evidence_id, project_id, source_type, source_locator,
                    content_excerpt, content_sha256, trust_level, untrusted_data, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (
                    record["evidence_id"],
                    project_id,
                    source_type,
                    source_locator,
                    content_excerpt,
                    content_sha256,
                    trust_level,
                    now,
                ),
            )
            conn.execute(
                """
                INSERT INTO idempotency_records (
                    operation, idempotency_key, request_fingerprint, response_json, created_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                ("evidence.record", idempotency_key, fp, json.dumps(record), now),
            )
            conn.execute("COMMIT;")
            return record, False
        except AiForgeError:
            raise
        except Exception as exc:
            try:
                conn.execute("ROLLBACK;")
            except sqlite3.Error:
                pass
            raise AiForgeError(ErrorCode.INTERNAL_ERROR, f"Failed to record evidence: {type(exc).__name__}") from exc
        finally:
            conn.close()

    def evaluate_claim(
        self,
        *,
        project_id: str,
        claim_id: str | None,
        statement: str,
        supporting_evidence_ids: list[str],
        refuting_evidence_ids: list[str],
        evaluation_method: str,
        rationale: str,
        uncertainty: str,
        idempotency_key: str,
    ) -> tuple[dict[str, Any], bool]:
        fp = _request_fingerprint(
            {
                "project_id": project_id,
                "claim_id": claim_id,
                "statement": statement,
                "supporting_evidence_ids": sorted(supporting_evidence_ids),
                "refuting_evidence_ids": sorted(refuting_evidence_ids),
                "evaluation_method": evaluation_method,
            }
        )
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            existing = conn.execute(
                "SELECT request_fingerprint, response_json FROM idempotency_records "
                "WHERE operation = ? AND idempotency_key = ?",
                ("claim.evaluate", idempotency_key),
            ).fetchone()
            if existing is not None:
                if existing["request_fingerprint"] != fp:
                    conn.execute("ROLLBACK;")
                    raise AiForgeError(
                        ErrorCode.DUPLICATE_REQUEST_MISMATCH,
                        "Idempotency key reused with different claim evaluation payload.",
                    )
                cached = json.loads(existing["response_json"])
                conn.execute("COMMIT;")
                return cached, True

            if not conn.execute("SELECT 1 FROM projects WHERE project_id = ?", (project_id,)).fetchone():
                conn.execute("ROLLBACK;")
                raise AiForgeError(ErrorCode.NOT_FOUND, f"Project '{project_id}' not found.")

            all_ev_ids = sorted(set(supporting_evidence_ids) | set(refuting_evidence_ids))
            for eid in all_ev_ids:
                row = conn.execute(
                    "SELECT project_id FROM evidence_records WHERE evidence_id = ?", (eid,)
                ).fetchone()
                if row is None or row["project_id"] != project_id:
                    conn.execute("ROLLBACK;")
                    raise AiForgeError(
                        ErrorCode.NOT_FOUND,
                        f"Evidence '{eid}' not found in project '{project_id}'.",
                        details={"evidence_id": eid},
                    )

            overlap = set(supporting_evidence_ids) & set(refuting_evidence_ids)
            if overlap:
                conn.execute("ROLLBACK;")
                raise AiForgeError(
                    ErrorCode.INVALID_ARGUMENT,
                    "Same evidence_id cannot both support and refute a claim.",
                    details={"overlap": sorted(overlap)},
                )

            if supporting_evidence_ids and refuting_evidence_ids:
                conclusion = "mixed"
            elif supporting_evidence_ids:
                conclusion = "supported"
            elif refuting_evidence_ids:
                conclusion = "refuted"
            else:
                conclusion = "insufficient"

            cid = claim_id or new_id("clm")
            now = utc_now_iso()
            existing_claim = conn.execute(
                "SELECT created_at FROM claims WHERE claim_id = ?", (cid,)
            ).fetchone()
            created_at = existing_claim["created_at"] if existing_claim else now
            if existing_claim:
                conn.execute(
                    """
                    UPDATE claims SET statement = ?, conclusion = ?, evaluation_method = ?,
                        rationale = ?, uncertainty = ?, updated_at = ?
                    WHERE claim_id = ?
                    """,
                    (statement, conclusion, evaluation_method, rationale, uncertainty, now, cid),
                )
                conn.execute("DELETE FROM claim_evidence_links WHERE claim_id = ?", (cid,))
            else:
                conn.execute(
                    """
                    INSERT INTO claims (
                        claim_id, project_id, statement, conclusion, evaluation_method,
                        rationale, uncertainty, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (cid, project_id, statement, conclusion, evaluation_method, rationale, uncertainty, now, now),
                )

            for eid in supporting_evidence_ids:
                conn.execute(
                    "INSERT INTO claim_evidence_links (claim_id, evidence_id, stance) VALUES (?, ?, 'supports')",
                    (cid, eid),
                )
            for eid in refuting_evidence_ids:
                conn.execute(
                    "INSERT INTO claim_evidence_links (claim_id, evidence_id, stance) VALUES (?, ?, 'refutes')",
                    (cid, eid),
                )

            record = {
                "claim_id": cid,
                "project_id": project_id,
                "statement": statement,
                "conclusion": conclusion,
                "supporting_evidence_ids": supporting_evidence_ids,
                "refuting_evidence_ids": refuting_evidence_ids,
                "evaluation_method": evaluation_method,
                "rationale": rationale,
                "uncertainty": uncertainty,
                "created_at": created_at,
                "updated_at": now,
            }
            conn.execute(
                """
                INSERT INTO idempotency_records (
                    operation, idempotency_key, request_fingerprint, response_json, created_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                ("claim.evaluate", idempotency_key, fp, json.dumps(record), now),
            )
            conn.execute("COMMIT;")
            return record, False
        except AiForgeError:
            raise
        except Exception as exc:
            try:
                conn.execute("ROLLBACK;")
            except sqlite3.Error:
                pass
            raise AiForgeError(ErrorCode.INTERNAL_ERROR, f"Failed to evaluate claim: {type(exc).__name__}") from exc
        finally:
            conn.close()

    def record_assurance_result(
        self,
        *,
        project_id: str,
        subject_ref: str,
        check_type: str,
        method: str,
        environment: str,
        outcome: str,
        trust_level: str,
        artifact_sha256: str,
        adapter_output: dict[str, Any],
        idempotency_key: str,
    ) -> tuple[dict[str, Any], bool]:
        fp = _request_fingerprint(
            {
                "project_id": project_id,
                "subject_ref": subject_ref,
                "check_type": check_type,
                "method": method,
                "outcome": outcome,
                "trust_level": trust_level,
                "artifact_sha256": artifact_sha256,
            }
        )
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            existing = conn.execute(
                "SELECT request_fingerprint, response_json FROM idempotency_records "
                "WHERE operation = ? AND idempotency_key = ?",
                ("assurance.record_result", idempotency_key),
            ).fetchone()
            if existing is not None:
                if existing["request_fingerprint"] != fp:
                    conn.execute("ROLLBACK;")
                    raise AiForgeError(
                        ErrorCode.DUPLICATE_REQUEST_MISMATCH,
                        "Idempotency key reused with different assurance payload.",
                    )
                cached = json.loads(existing["response_json"])
                conn.execute("COMMIT;")
                return cached, True

            if not conn.execute("SELECT 1 FROM projects WHERE project_id = ?", (project_id,)).fetchone():
                conn.execute("ROLLBACK;")
                raise AiForgeError(ErrorCode.NOT_FOUND, f"Project '{project_id}' not found.")

            now = utc_now_iso()
            record = {
                "assurance_id": new_id("asur"),
                "project_id": project_id,
                "subject_ref": subject_ref,
                "check_type": check_type,
                "method": method,
                "environment": environment,
                "outcome": outcome,
                "trust_level": trust_level,
                "artifact_sha256": artifact_sha256,
                "adapter_output": adapter_output,
                "created_at": now,
            }
            conn.execute(
                """
                INSERT INTO assurance_records (
                    assurance_id, project_id, subject_ref, check_type, method,
                    environment, outcome, trust_level, artifact_sha256,
                    adapter_output_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record["assurance_id"],
                    project_id,
                    subject_ref,
                    check_type,
                    method,
                    environment,
                    outcome,
                    trust_level,
                    artifact_sha256,
                    json.dumps(adapter_output),
                    now,
                ),
            )
            conn.execute(
                """
                INSERT INTO idempotency_records (
                    operation, idempotency_key, request_fingerprint, response_json, created_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                ("assurance.record_result", idempotency_key, fp, json.dumps(record), now),
            )
            conn.execute("COMMIT;")
            return record, False
        except AiForgeError:
            raise
        except Exception as exc:
            try:
                conn.execute("ROLLBACK;")
            except sqlite3.Error:
                pass
            raise AiForgeError(ErrorCode.INTERNAL_ERROR, f"Failed to record assurance: {type(exc).__name__}") from exc
        finally:
            conn.close()
