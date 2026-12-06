---
name: aiforge-foundation
description: >-
  Apply AiForge's foundational principles when planning, reviewing, or evolving
  AiForge itself. Use for product-boundary decisions, architecture discussions,
  research integrity, governance, or Antigravity integration design.
---

# AiForge Foundation

Use this skill when working on the AiForge project or making decisions about its architecture.

## Operating model

- Antigravity is the primary agent and execution environment.
- AiForge is an Antigravity plugin and specialist local service, not a standalone autonomous coding agent.
- Antigravity executes. AiForge engineers. The human decides.

## Required reasoning discipline

1. Restate the problem and distinguish user intent from assumptions.
2. Identify relevant evidence and preserve source provenance.
3. Separate facts, hypotheses, design proposals, and unknowns.
4. Prefer the smallest architecture that satisfies the current requirement.
5. Identify trust boundaries, permissions, failure modes, and verification needs.
6. Separate generation from independent evaluation.
7. Seek human approval before consequential or irreversible decisions.
8. Do not claim implementation or verification without direct evidence.

## Architecture constraints

- Keep the core modular and local-first where practical.
- Use typed, versioned contracts between domain modules.
- Keep Antigravity's native execution capabilities as the execution authority.
- Do not introduce microservices, autonomous agents, or complex infrastructure without demonstrated need.
- Keep FORGE separate and connect it through an explicit adapter.
- Treat AF-IR as a proposed central engineering representation until its schema and semantics are validated.

## Output expectations

For architecture work, identify:
- purpose and ownership;
- inputs and outputs;
- dependencies and contracts;
- trust and permission boundaries;
- failure modes;
- verification criteria;
- unresolved decisions.

Never present an aspirational capability as an implemented feature.
