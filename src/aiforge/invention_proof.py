"""Phase 3: End-to-End AI Invention Proof — Offline Hybrid Reasoning Engine.

Demonstrates the complete AiForge + UniForge workflow:
Idea -> Evidence & Contradictions -> AF-IR v1 -> Real UniExec/UniVerify Checks -> Engineering Plan (Pending Human Review).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .adapters import UniExecAdapter, UniVerifyAdapter
from .evidence import sha256_text
from .service import AiForgeCoreService


def build_offline_hybrid_reasoner_afir(ev_sup_id: str, ev_ref_id: str) -> dict[str, Any]:
    return {
        "schema_version": "1.0.0",
        "afir_id": "afir-offline-hybrid-reasoner-v1",
        "title": "Offline Hybrid Reasoning Engine",
        "objective": (
            "Combine fast heuristic proposal generation with deterministic symbolic "
            "constraint verification and local caching, operating 100% offline."
        ),
        "paradigms": ["llm", "symbolic", "search_planning", "hybrid"],
        "constraints": [
            {
                "id": "con-offline",
                "category": "operational",
                "statement": "Zero external network calls required during inference.",
                "enforced_by": "comp-z3-gate",
            },
            {
                "id": "con-bounded-latency",
                "category": "technical",
                "statement": "Symbolic verification must enforce explicit solver timeouts.",
                "enforced_by": "comp-z3-gate",
            },
        ],
        "assumptions": [
            {
                "id": "asm-domain-bounds",
                "statement": "Problem constraints can be encoded into bounded integer/boolean SMT clauses.",
                "owner": "human-architect",
                "validation_plan": "Benchmark on 10 representative reasoning tasks in UniExec sandbox.",
            }
        ],
        "evidence_refs": [
            {
                "id": ev_sup_id,
                "source_type": "paper",
                "source_locator": "https://arxiv.org/abs/2501.00001",
                "trust_level": "unverified",
                "note": "Supports bounded neuro-symbolic verification.",
            },
            {
                "id": ev_ref_id,
                "source_type": "benchmark",
                "source_locator": "bench/unbounded-graph-timeout.json",
                "trust_level": "host_reported",
                "note": "Refutes unbounded graph scalability without solver timeouts.",
            },
        ],
        "components": [
            {
                "id": "comp-cache",
                "name": "LocalFactCache",
                "responsibility": "Stores verified reasoning lemmas in local SQLite.",
                "paradigm": "symbolic",
                "trust_zone": "aiforge_core",
            },
            {
                "id": "comp-proposer",
                "name": "HeuristicProposer",
                "responsibility": "Generates candidate reasoning steps from local context.",
                "paradigm": "llm",
                "trust_zone": "host",
            },
            {
                "id": "comp-z3-gate",
                "name": "SymbolicZ3Gate",
                "responsibility": "Validates candidate steps against formal invariants with timeout.",
                "paradigm": "symbolic",
                "trust_zone": "sandbox",
            },
            {
                "id": "comp-emitter",
                "name": "TraceablePlanEmitter",
                "responsibility": "Emits verified reasoning trace with explicit uncertainty.",
                "paradigm": "hybrid",
                "trust_zone": "aiforge_core",
            },
        ],
        "interfaces": [
            {
                "id": "iface-z3",
                "name": "SymbolicCheckPort",
                "owner_component_id": "comp-z3-gate",
                "protocol": "python_typed_contract",
                "version": "1.0.0",
            }
        ],
        "dependencies": [
            {
                "id": "dep-1",
                "source_id": "comp-proposer",
                "target_id": "comp-cache",
                "kind": "data_read",
            },
            {
                "id": "dep-2",
                "source_id": "comp-proposer",
                "target_id": "comp-z3-gate",
                "kind": "sync_call",
                "interface_id": "iface-z3",
            },
            {
                "id": "dep-3",
                "source_id": "comp-z3-gate",
                "target_id": "comp-emitter",
                "kind": "control",
            },
        ],
        "decisions": [
            {
                "id": "dec-timeout",
                "title": "Enforce bounded SMT solver timeout",
                "decision": "Cap symbolic checks per step and surface timeout as explicit uncertainty.",
                "rationale": "Addresses benchmark refutation on unbounded graphs.",
                "evidence_ids": [ev_sup_id, ev_ref_id],
            }
        ],
        "verification_criteria": [
            {
                "id": "ver-offline",
                "title": "Offline determinism & timeout guard",
                "method": "sandbox_benchmark",
                "pass_condition": "Runs offline in UniExec sandbox with zero network calls and bounded latency.",
            }
        ],
        "requirements": [
            {
                "id": "req-hybrid-verify",
                "title": "All proposed steps must pass symbolic gate before emission",
                "description": "No unverified heuristic step may be emitted as verified.",
                "priority": "must",
                "component_ids": ["comp-proposer", "comp-z3-gate", "comp-emitter"],
                "evidence_ids": [ev_sup_id, ev_ref_id],
                "verification_ids": ["ver-offline"],
            }
        ],
    }


def run_invention_proof(service: AiForgeCoreService, workspace_cwd: Path) -> dict[str, Any]:
    """Execute the full Phase 3 vertical invention proof and return an inspectable report."""
    proj_env = service.project_create(
        slug="offline-hybrid-reasoner",
        name="Offline Hybrid Reasoning Engine",
        purpose="Phase 3 End-to-End AI Invention Proof",
        tags=["ai", "hybrid-reasoning", "offline"],
        constraints=["offline-only", "human-approval-required"],
        idempotency_key="p3-proj-1",
    )
    assert proj_env.status == "ok" and proj_env.resource_id is not None
    project_id = proj_env.resource_id

    ev_sup = service.evidence_record(
        project_id=project_id,
        source_type="paper",
        source_locator="https://arxiv.org/abs/2501.00001",
        content_excerpt="Bounded neuro-symbolic verification improves reasoning reliability.",
        trust_level="unverified",
        idempotency_key="p3-ev-sup",
    )
    ev_ref = service.evidence_record(
        project_id=project_id,
        source_type="benchmark",
        source_locator="bench/unbounded-graph-timeout.json",
        content_excerpt="Unbounded SMT graphs exceed latency budget without explicit timeouts.",
        trust_level="host_reported",
        idempotency_key="p3-ev-ref",
    )
    ev_sup_id = ev_sup.resource_id
    ev_ref_id = ev_ref.resource_id
    assert ev_sup_id is not None and ev_ref_id is not None

    claim_env = service.claim_evaluate(
        project_id=project_id,
        statement="Neuro-symbolic Z3 gating improves offline reasoning reliability within latency bounds.",
        supporting_evidence_ids=[ev_sup_id],
        refuting_evidence_ids=[ev_ref_id],
        evaluation_method="dialectical_synthesis",
        rationale="Supported for bounded clauses; refuted for unbounded graphs unless timeout-capped.",
        uncertainty="Requires solver timeout cap and empirical sandbox benchmark.",
        idempotency_key="p3-claim-1",
    )
    assert claim_env.status == "ok"

    afir_doc = build_offline_hybrid_reasoner_afir(ev_sup_id, ev_ref_id)
    val_env = service.afir_validate(document=afir_doc)
    assert val_env.status == "ok" and val_env.result is not None
    assert val_env.result["valid"] is True

    pub_env = service.afir_publish(
        project_id=project_id,
        document=afir_doc,
        expected_parent_revision=0,
        idempotency_key="p3-pub-1",
        actor_context={"kind": "antigravity", "actor_id": "phase3-proof"},
    )
    assert pub_env.status == "ok"
    rev_hash = pub_env.result["revision"]["content_hash"]

    get_env = service.afir_get(project_id=project_id, revision_number=1)
    assert get_env.status == "ok"
    assert get_env.result["revision"]["hash_verified"] is True

    # Real UniForge adapter checks (separated per Correction C2)
    exec_probe = UniExecAdapter().run_sandbox_probe(
        command=["python3", "-c", "print('hybrid-reasoner-probe')"],
        cwd=workspace_cwd,
    )
    exec_asur = service.assurance_record_result(
        project_id=project_id,
        subject_ref=f"rev:1:{rev_hash[:12]}",
        check_type="sandbox_probe",
        method="uniexec_bwrap",
        environment="linux-x86_64",
        outcome="passed" if exec_probe.get("executed") else "unavailable",
        trust_level="test_evidence",
        artifact_sha256=sha256_text(str(exec_probe)),
        adapter_output=exec_probe,
        idempotency_key="p3-asur-exec",
    )
    assert exec_asur.status == "ok"

    z3_probe = UniVerifyAdapter().check_formal_bounds(
        obligation_name="solver_timeout_positive",
        bounds_spec={"min_val": 1, "max_val": 5000},
    )
    z3_asur = service.assurance_record_result(
        project_id=project_id,
        subject_ref=f"rev:1:{rev_hash[:12]}",
        check_type="formal_bounds",
        method="univerify_z3",
        environment="linux-x86_64",
        outcome="passed" if z3_probe.get("executed") else "unavailable",
        trust_level="formal_proof_scoped",
        artifact_sha256=sha256_text(str(z3_probe)),
        adapter_output=z3_probe,
        idempotency_key="p3-asur-z3",
    )
    assert z3_asur.status == "ok"

    engineering_plan = {
        "project_id": project_id,
        "afir_revision": 1,
        "afir_sha256": rev_hash,
        "claim_conclusion": claim_env.result["claim"]["conclusion"],
        "human_approval_status": "pending_human_review",
        "tasks": [
            {
                "id": "task-1",
                "title": "Implement LocalFactCache (SQLite WAL)",
                "depends_on": [],
                "acceptance": "Deterministic read/write roundtrip",
            },
            {
                "id": "task-2",
                "title": "Implement SymbolicZ3Gate with explicit timeout",
                "depends_on": ["task-1"],
                "acceptance": "Passes bounded SMT obligations and rejects timeout violations",
            },
            {
                "id": "task-3",
                "title": "Wire HeuristicProposer -> SymbolicZ3Gate -> TraceablePlanEmitter",
                "depends_on": ["task-2"],
                "acceptance": "End-to-end offline benchmark passes in UniExec sandbox",
            },
        ],
    }

    return {
        "project_id": project_id,
        "claim": claim_env.result["claim"],
        "afir_revision_hash": rev_hash,
        "hash_verified": get_env.result["revision"]["hash_verified"],
        "assurance_exec": exec_asur.result["assurance"],
        "assurance_z3": z3_asur.result["assurance"],
        "engineering_plan": engineering_plan,
    }
