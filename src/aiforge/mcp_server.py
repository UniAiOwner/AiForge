"""Official MCP SDK (v2) stdio server for AiForge Phase 1 (AF-IR v1 Core)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from mcp.server import MCPServer

from .contracts import ResponseEnvelope
from .service import AiForgeCoreService
from .storage import AiForgeStore


def resolve_db_path() -> Path:
    explicit = os.environ.get("AIFORGE_DB_PATH", "").strip()
    if explicit:
        return Path(explicit)
    plugin_data = os.environ.get("PLUGIN_DATA", "").strip()
    if not plugin_data:
        raise RuntimeError("PLUGIN_DATA or AIFORGE_DB_PATH must be set.")
    return Path(plugin_data) / "aiforge" / "aiforge.db"


_SERVICE: AiForgeCoreService | None = None


def get_service() -> AiForgeCoreService:
    global _SERVICE
    if _SERVICE is None:
        _SERVICE = AiForgeCoreService(AiForgeStore(resolve_db_path()))
    return _SERVICE


def _unwrap(env: ResponseEnvelope) -> dict[str, Any]:
    payload = env.model_dump(mode="json")
    if env.status == "error":
        raise ValueError(json.dumps(payload))
    return payload


server = MCPServer("aiforge-core")


@server.tool()
def aiforge_project_create(
    slug: str,
    name: str,
    purpose: str,
    idempotency_key: str,
    tags: list[str] | None = None,
    constraints: list[str] | None = None,
    request_id: str | None = None,
    correlation_id: str | None = None,
) -> dict[str, Any]:
    """Create an AiForge project with idempotency key and validated metadata."""
    return _unwrap(
        get_service().project_create(
            slug=slug,
            name=name,
            purpose=purpose,
            idempotency_key=idempotency_key,
            tags=tags,
            constraints=constraints,
            request_id=request_id,
            correlation_id=correlation_id,
        )
    )


@server.tool()
def aiforge_project_get_context(
    project_id: str,
    request_id: str | None = None,
    correlation_id: str | None = None,
) -> dict[str, Any]:
    """Retrieve canonical project metadata and current AF-IR revision summary."""
    return _unwrap(
        get_service().project_get_context(
            project_id=project_id,
            request_id=request_id,
            correlation_id=correlation_id,
        )
    )


@server.tool()
def aiforge_afir_validate(
    document: dict[str, Any],
    request_id: str | None = None,
    correlation_id: str | None = None,
) -> dict[str, Any]:
    """Run structural, semantic, referential, and cycle validation on a proposed AF-IR v1 document without publishing."""
    return _unwrap(
        get_service().afir_validate(
            document=document,
            request_id=request_id,
            correlation_id=correlation_id,
        )
    )


@server.tool()
def aiforge_afir_publish(
    project_id: str,
    document: dict[str, Any],
    expected_parent_revision: int,
    idempotency_key: str,
    actor_context: dict[str, Any] | None = None,
    request_id: str | None = None,
    correlation_id: str | None = None,
) -> dict[str, Any]:
    """Validate and atomically publish an immutable AF-IR v1 revision using compare-and-swap and idempotency_key."""
    return _unwrap(
        get_service().afir_publish(
            project_id=project_id,
            document=document,
            expected_parent_revision=expected_parent_revision,
            idempotency_key=idempotency_key,
            actor_context=actor_context,
            request_id=request_id,
            correlation_id=correlation_id,
        )
    )


@server.tool()
def aiforge_afir_get(
    project_id: str,
    revision_number: int | None = None,
    request_id: str | None = None,
    correlation_id: str | None = None,
) -> dict[str, Any]:
    """Retrieve a published AF-IR v1 revision (or current revision) and verify its canonical SHA-256 hash."""
    return _unwrap(
        get_service().afir_get(
            project_id=project_id,
            revision_number=revision_number,
            request_id=request_id,
            correlation_id=correlation_id,
        )
    )


@server.tool()
def aiforge_evidence_record(
    project_id: str,
    source_type: str,
    source_locator: str,
    content_excerpt: str,
    idempotency_key: str,
    trust_level: str = "unverified",
    request_id: str | None = None,
    correlation_id: str | None = None,
) -> dict[str, Any]:
    """Record source-backed evidence fenced as untrusted data with SHA-256 provenance."""
    return _unwrap(
        get_service().evidence_record(
            project_id=project_id,
            source_type=source_type,
            source_locator=source_locator,
            content_excerpt=content_excerpt,
            trust_level=trust_level,
            idempotency_key=idempotency_key,
            request_id=request_id,
            correlation_id=correlation_id,
        )
    )


@server.tool()
def aiforge_claim_evaluate(
    project_id: str,
    statement: str,
    supporting_evidence_ids: list[str],
    refuting_evidence_ids: list[str],
    evaluation_method: str,
    rationale: str,
    uncertainty: str,
    idempotency_key: str,
    claim_id: str | None = None,
    request_id: str | None = None,
    correlation_id: str | None = None,
) -> dict[str, Any]:
    """Evaluate a claim against supporting and refuting evidence, preserving contradictions."""
    return _unwrap(
        get_service().claim_evaluate(
            project_id=project_id,
            claim_id=claim_id,
            statement=statement,
            supporting_evidence_ids=supporting_evidence_ids,
            refuting_evidence_ids=refuting_evidence_ids,
            evaluation_method=evaluation_method,
            rationale=rationale,
            uncertainty=uncertainty,
            idempotency_key=idempotency_key,
            request_id=request_id,
            correlation_id=correlation_id,
        )
    )


@server.tool()
def aiforge_assurance_record_result(
    project_id: str,
    subject_ref: str,
    check_type: str,
    method: str,
    environment: str,
    outcome: str,
    trust_level: str,
    artifact_sha256: str,
    idempotency_key: str,
    adapter_output: dict[str, Any] | None = None,
    request_id: str | None = None,
    correlation_id: str | None = None,
) -> dict[str, Any]:
    """Record test, formal_proof_scoped, host_reported, or independently_verified assurance evidence."""
    return _unwrap(
        get_service().assurance_record_result(
            project_id=project_id,
            subject_ref=subject_ref,
            check_type=check_type,
            method=method,
            environment=environment,
            outcome=outcome,
            trust_level=trust_level,
            artifact_sha256=artifact_sha256,
            adapter_output=adapter_output,
            idempotency_key=idempotency_key,
            request_id=request_id,
            correlation_id=correlation_id,
        )
    )


def main() -> None:
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
