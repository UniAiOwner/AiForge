"""Phase 3 tests: End-to-End Offline Hybrid Reasoning Engine invention proof."""

from __future__ import annotations

from pathlib import Path

from aiforge.invention_proof import run_invention_proof
from aiforge.service import AiForgeCoreService
from aiforge.storage import AiForgeStore


def test_phase3_end_to_end_invention_proof(tmp_path: Path) -> None:
    db_path = tmp_path / "phase3_proof.db"
    store = AiForgeStore(db_path)
    svc = AiForgeCoreService(store)

    report = run_invention_proof(svc, tmp_path)

    assert report["claim"]["conclusion"] == "mixed"
    assert report["hash_verified"] is True
    assert len(report["afir_revision_hash"]) == 64
    assert report["assurance_exec"]["trust_level"] == "test_evidence"
    assert report["assurance_z3"]["trust_level"] == "formal_proof_scoped"
    assert report["engineering_plan"]["human_approval_status"] == "pending_human_review"
    assert len(report["engineering_plan"]["tasks"]) == 3

    # Verify persistence across store restart
    store2 = AiForgeStore(db_path)
    loaded = store2.get_afir_revision(project_id=report["project_id"], revision_number=1)
    assert loaded.content_hash == report["afir_revision_hash"]
    assert loaded.hash_verified is True
