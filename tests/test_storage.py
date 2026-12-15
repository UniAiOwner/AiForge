"""Tests for SQLite WAL persistence, migrations, CAS immutability, idempotency, and concurrency."""

from __future__ import annotations

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from aiforge.afir_schema import AFIRDocument
from aiforge.contracts import AiForgeError, ErrorCode
from aiforge.storage import AiForgeStore


def _doc(title: str = "Reasoner v1") -> AFIRDocument:
    return AFIRDocument(
        afir_id="afir-store-01",
        title=title,
        objective="Test persistence.",
        paradigms=["symbolic"],
        components=[
            {
                "id": "comp-1",
                "name": "Core",
                "responsibility": "Main logic",
                "paradigm": "symbolic",
            }
        ],
    )


def test_wal_mode_migrations_and_restart_persistence(tmp_path: Path) -> None:
    db_path = tmp_path / "aiforge.db"
    store1 = AiForgeStore(db_path)
    assert store1.applied_migrations() == [1, 2]

    with sqlite3.connect(db_path) as conn:
        mode = conn.execute("PRAGMA journal_mode;").fetchone()[0]
        assert str(mode).lower() == "wal"

    proj, replayed = store1.create_project(
        slug="hybrid-reasoner",
        name="Hybrid Reasoner",
        purpose="Test project",
        tags=["ai"],
        constraints=["offline"],
        idempotency_key="idem-proj-1",
    )
    assert replayed is False
    rev1, _ = store1.publish_afir_revision(
        project_id=proj.project_id,
        document=_doc("Rev 1"),
        expected_parent_revision=0,
        idempotency_key="idem-rev-1",
        actor_kind="antigravity",
        actor_id="test",
    )
    assert rev1.revision_number == 1

    # Simulated restart: new store instance on same DB
    store2 = AiForgeStore(db_path)
    assert store2.applied_migrations() == [1, 2]
    loaded_proj = store2.get_project(proj.project_id)
    assert loaded_proj.current_revision == 1
    loaded_rev = store2.get_afir_revision(project_id=proj.project_id, revision_number=1)
    assert loaded_rev.content_hash == rev1.content_hash
    assert loaded_rev.hash_verified is True


def test_immutable_revisions_and_stale_cas_rejected(tmp_path: Path) -> None:
    store = AiForgeStore(tmp_path / "aiforge.db")
    proj, _ = store.create_project(
        slug="immut-proj",
        name="Immutable",
        purpose="Test CAS",
        tags=[],
        constraints=[],
        idempotency_key="idem-p",
    )
    rev1, _ = store.publish_afir_revision(
        project_id=proj.project_id,
        document=_doc("Rev 1"),
        expected_parent_revision=0,
        idempotency_key="idem-r1",
        actor_kind="antigravity",
        actor_id="test",
    )
    rev2, _ = store.publish_afir_revision(
        project_id=proj.project_id,
        document=_doc("Rev 2"),
        expected_parent_revision=1,
        idempotency_key="idem-r2",
        actor_kind="antigravity",
        actor_id="test",
    )
    assert rev2.revision_number == 2
    assert rev2.parent_revision == 1
    assert store.get_afir_revision(project_id=proj.project_id, revision_number=1).document.title == "Rev 1"

    with pytest.raises(AiForgeError) as exc:
        store.publish_afir_revision(
            project_id=proj.project_id,
            document=_doc("Stale"),
            expected_parent_revision=0,
            idempotency_key="idem-stale",
            actor_kind="antigravity",
            actor_id="test",
        )
    assert exc.value.code == ErrorCode.CONFLICT_STALE_REVISION


def test_idempotency_replay_and_mismatch_rejection(tmp_path: Path) -> None:
    store = AiForgeStore(tmp_path / "aiforge.db")
    p1, r1 = store.create_project(
        slug="idem-proj",
        name="Idem",
        purpose="Test",
        tags=[],
        constraints=[],
        idempotency_key="same-key",
    )
    p2, r2 = store.create_project(
        slug="idem-proj",
        name="Idem",
        purpose="Test",
        tags=[],
        constraints=[],
        idempotency_key="same-key",
    )
    assert r1 is False and r2 is True
    assert p1.project_id == p2.project_id

    with pytest.raises(AiForgeError) as exc:
        store.create_project(
            slug="idem-proj-2",
            name="Different",
            purpose="Test",
            tags=[],
            constraints=[],
            idempotency_key="same-key",
        )
    assert exc.value.code == ErrorCode.DUPLICATE_REQUEST_MISMATCH


def test_corrupt_revision_detected_on_retrieval(tmp_path: Path) -> None:
    db_path = tmp_path / "aiforge.db"
    store = AiForgeStore(db_path)
    proj, _ = store.create_project(
        slug="corrupt-proj",
        name="Corrupt",
        purpose="Test",
        tags=[],
        constraints=[],
        idempotency_key="k1",
    )
    store.publish_afir_revision(
        project_id=proj.project_id,
        document=_doc("Original"),
        expected_parent_revision=0,
        idempotency_key="k2",
        actor_kind="antigravity",
        actor_id="test",
    )
    # Tamper canonical_json directly in SQLite
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "UPDATE afir_revisions SET canonical_json = REPLACE(canonical_json, 'Original', 'Tampered')"
        )
        conn.commit()

    with pytest.raises(AiForgeError) as exc:
        store.get_afir_revision(project_id=proj.project_id, revision_number=1)
    assert exc.value.code == ErrorCode.INVARIANT_VIOLATION


def test_concurrent_revision_creation_allows_only_one_winner(tmp_path: Path) -> None:
    store = AiForgeStore(tmp_path / "aiforge.db")
    proj, _ = store.create_project(
        slug="conc-proj",
        name="Concurrent",
        purpose="Test",
        tags=[],
        constraints=[],
        idempotency_key="kc",
    )

    def attempt(idx: int) -> str:
        try:
            rev, _ = store.publish_afir_revision(
                project_id=proj.project_id,
                document=_doc(f"Worker {idx}"),
                expected_parent_revision=0,
                idempotency_key=f"idem-w-{idx}",
                actor_kind="antigravity",
                actor_id=f"worker-{idx}",
            )
            return f"ok:{rev.revision_number}"
        except AiForgeError as err:
            return f"err:{err.code.value}"

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(attempt, [1, 2]))

    assert sorted(results) == ["err:CONFLICT_STALE_REVISION", "ok:1"]
