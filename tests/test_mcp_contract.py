"""MCP stdio contract & vertical slice tests for aiforge-core."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path


def _sample_afir() -> dict:
    return {
        "schema_version": "1.0.0",
        "afir_id": "afir-e2e-01",
        "title": "Offline Hybrid Reasoning Engine",
        "objective": "Combine LLM synthesis with Z3 invariant verification.",
        "paradigms": ["llm", "symbolic"],
        "components": [
            {
                "id": "comp-llm",
                "name": "Planner",
                "responsibility": "Generates candidate plans.",
                "paradigm": "llm",
            },
            {
                "id": "comp-z3",
                "name": "Verifier",
                "responsibility": "Checks formal constraints.",
                "paradigm": "symbolic",
            },
        ],
        "dependencies": [
            {
                "id": "dep-1",
                "source_id": "comp-llm",
                "target_id": "comp-z3",
                "kind": "sync_call",
            }
        ],
    }


def test_mcp_stdio_vertical_slice_and_error_contracts(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parent.parent
    db_path = tmp_path / "aiforge_mcp.db"
    env = os.environ.copy()
    env["AIFORGE_DB_PATH"] = str(db_path)

    def run_rpc(requests: list[dict]) -> list[dict]:
        proc = subprocess.Popen(
            ["uv", "run", "--project", str(repo_root), "python", "-m", "aiforge.mcp_server"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
        )
        assert proc.stdin is not None and proc.stdout is not None
        responses: list[dict] = []
        for req in requests:
            proc.stdin.write(json.dumps(req) + "\n")
            proc.stdin.flush()
            if "id" in req:
                line = proc.stdout.readline()
                assert line, f"EOF waiting for response to id={req['id']}: {proc.stderr.read()}"
                responses.append(json.loads(line))
        proc.stdin.close()
        proc.wait(timeout=15)
        assert proc.returncode == 0, proc.stderr.read()
        return responses

    init_msgs = [
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "pytest", "version": "0.1"},
            },
        },
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "aiforge_project_create",
                "arguments": {
                    "slug": "e2e-hybrid-engine",
                    "name": "Offline Hybrid Engine",
                    "purpose": "Phase 1 vertical slice",
                    "idempotency_key": "e2e-proj-1",
                },
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {
                "name": "aiforge_afir_validate",
                "arguments": {"document": _sample_afir()},
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {
                "name": "aiforge_project_create",
                "arguments": {
                    "slug": "BAD SLUG!",
                    "name": "Bad",
                    "purpose": "Invalid input test",
                    "idempotency_key": "bad-1",
                },
            },
        },
    ]

    res1 = run_rpc(init_msgs)
    by_id = {r["id"]: r for r in res1 if "id" in r}

    tools = {t["name"] for t in by_id[2]["result"]["tools"]}
    assert tools == {
        "aiforge_project_create",
        "aiforge_project_get_context",
        "aiforge_afir_validate",
        "aiforge_afir_publish",
        "aiforge_afir_get",
        "aiforge_evidence_record",
        "aiforge_claim_evaluate",
        "aiforge_assurance_record_result",
    }

    create_env = json.loads(by_id[3]["result"]["content"][0]["text"])
    assert create_env["status"] == "ok"
    project_id = create_env["resource_id"]

    val_env = json.loads(by_id[4]["result"]["content"][0]["text"])
    assert val_env["result"]["valid"] is True
    expected_hash = val_env["result"]["canonical_hash_preview"]

    # Invalid input returns structured error with isError=True
    assert by_id[5]["result"]["isError"] is True
    assert "INVALID_ARGUMENT" in by_id[5]["result"]["content"][0]["text"]

    # Second session: publish -> project_get_context -> afir_get -> verify hash
    slice_msgs = [
        init_msgs[0],
        init_msgs[1],
        {
            "jsonrpc": "2.0",
            "id": 10,
            "method": "tools/call",
            "params": {
                "name": "aiforge_afir_publish",
                "arguments": {
                    "project_id": project_id,
                    "document": _sample_afir(),
                    "expected_parent_revision": 0,
                    "idempotency_key": "e2e-pub-1",
                },
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 11,
            "method": "tools/call",
            "params": {
                "name": "aiforge_project_get_context",
                "arguments": {"project_id": project_id},
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 12,
            "method": "tools/call",
            "params": {
                "name": "aiforge_afir_get",
                "arguments": {"project_id": project_id, "revision_number": 1},
            },
        },
    ]

    res2 = run_rpc(slice_msgs)
    by_id2 = {r["id"]: r for r in res2 if "id" in r}

    pub_env = json.loads(by_id2[10]["result"]["content"][0]["text"])
    assert pub_env["status"] == "ok"
    assert pub_env["revision"] == 1
    assert pub_env["result"]["revision"]["content_hash"] == expected_hash

    ctx_env = json.loads(by_id2[11]["result"]["content"][0]["text"])
    assert ctx_env["result"]["project"]["current_revision"] == 1
    assert ctx_env["result"]["current_afir"]["hash_verified"] is True

    get_env = json.loads(by_id2[12]["result"]["content"][0]["text"])
    assert get_env["result"]["revision"]["content_hash"] == expected_hash
    assert get_env["result"]["revision"]["hash_verified"] is True

    # Phase 2 MCP stdio tools/call checks (evidence, claim, assurance)
    p2_msgs = [
        init_msgs[0],
        init_msgs[1],
        {
            "jsonrpc": "2.0",
            "id": 20,
            "method": "tools/call",
            "params": {
                "name": "aiforge_evidence_record",
                "arguments": {
                    "project_id": project_id,
                    "source_type": "doc",
                    "source_locator": "docs/spec.md",
                    "content_excerpt": "Symbolic gate enforces invariants.",
                    "idempotency_key": "mcp-ev-1",
                },
            },
        },
    ]
    res3 = run_rpc(p2_msgs)
    ev_env = json.loads(res3[1]["result"]["content"][0]["text"])
    assert ev_env["status"] == "ok"
    ev_id = ev_env["resource_id"]

    p2_msgs2 = [
        init_msgs[0],
        init_msgs[1],
        {
            "jsonrpc": "2.0",
            "id": 21,
            "method": "tools/call",
            "params": {
                "name": "aiforge_claim_evaluate",
                "arguments": {
                    "project_id": project_id,
                    "statement": "Symbolic gate enforces invariants.",
                    "supporting_evidence_ids": [ev_id],
                    "refuting_evidence_ids": [],
                    "evaluation_method": "unit_check",
                    "rationale": "Doc evidence links to gate.",
                    "uncertainty": "Low",
                    "idempotency_key": "mcp-clm-1",
                },
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 22,
            "method": "tools/call",
            "params": {
                "name": "aiforge_assurance_record_result",
                "arguments": {
                    "project_id": project_id,
                    "subject_ref": "rev:1",
                    "check_type": "unit_test",
                    "method": "pytest",
                    "environment": "linux",
                    "outcome": "passed",
                    "trust_level": "test_evidence",
                    "artifact_sha256": "a" * 64,
                    "idempotency_key": "mcp-asur-1",
                },
            },
        },
    ]
    res4 = run_rpc(p2_msgs2)
    by_id4 = {r["id"]: r for r in res4 if "id" in r}
    clm_env = json.loads(by_id4[21]["result"]["content"][0]["text"])
    assert clm_env["result"]["claim"]["conclusion"] == "supported"
    asur_env = json.loads(by_id4[22]["result"]["content"][0]["text"])
    assert asur_env["result"]["assurance"]["trust_level"] == "test_evidence"
