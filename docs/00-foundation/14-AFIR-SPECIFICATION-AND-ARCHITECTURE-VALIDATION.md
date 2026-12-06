# AF-IR Specification and Architecture Validation

**Status:** Proposed canonical engineering contract  
**Purpose:** Connect intent, evidence, architecture, implementation, and assurance without losing provenance.

## 1. Definition

AF-IR (AiForge Intermediate Representation) is a typed, versioned, machine-readable representation of an intelligent system or engineering project. It is the bridge between human intent, research evidence, architecture decisions, Antigravity execution plans, produced artifacts, and verification results.

AF-IR is not merely a diagram, prompt, backlog, or generated design document. It is a canonical structured record with explicit identity, revision, schema, provenance, and validation state.

## 2. Design goals

- Preserve traceability from objective to evidence and implementation.
- Make constraints, assumptions, and unresolved decisions explicit.
- Support multiple intelligence paradigms without privileging LLMs.
- Enable deterministic structural and consistency validation.
- Support immutable revisions and reproducible comparisons.
- Allow derived views and exports without fragmenting source of truth.
- Keep human approval separate from technical validation.

## 3. Top-level document model

A canonical AF-IR document contains:

1. **Identity:** AF-IR ID, project ID, title, schema version, document revision.
2. **Vision and objectives:** mission, users, intended outcomes, measurable success criteria.
3. **Requirements:** functional and non-functional requirements, priorities, sources, acceptance criteria.
4. **Constraints:** technical, operational, legal, budget, platform, time, and security constraints.
5. **Assumptions and open questions:** owner, impact, validation plan, expiry/review trigger.
6. **Research and evidence:** evidence references, claims, source provenance, confidence and limitations.
7. **Architecture graph:** components, responsibilities, boundaries, connectors, deployment nodes.
8. **Interfaces and dependencies:** contracts, schemas, protocols, compatibility, ownership.
9. **Algorithms and data models:** behavior, invariants, data lifecycle, complexity and trade-offs.
10. **Security and governance:** trust boundaries, threat references, capabilities, risk classes, decision gates.
11. **Implementation plan:** milestones, tasks, dependencies, deliverables, acceptance criteria.
12. **Experiments and verification:** hypotheses, methods, benchmarks, test plans, results, limitations.
13. **Artifacts:** code, documents, models, datasets, diagrams, hashes and provenance.
14. **Decision history:** architecture decisions, rejected alternatives, rationale, decision authority.
15. **Evolution history:** superseding revisions, migrations, compatibility notes, regression status.

The schema may evolve, but fields must have defined semantics and validation rules. Unknown extensions are namespaced and cannot override core invariants.

## 4. Identity and revision semantics

Each AF-IR has stable identity and immutable revisions. A revision records:
- Revision ID and monotonically increasing project-local revision number.
- Schema version.
- Canonical content hash.
- Parent revision reference.
- Creation time and author/source identity.
- Validation report reference.
- Publication state.
- Change summary.

The current pointer references a published revision. Revisions are not edited in place. A change creates a new candidate revision and a new validation result.

## 5. Canonical serialization and integrity

Define a canonical serialization profile before implementing hashing. It must specify key ordering, Unicode normalization policy, numeric representation, null/omitted semantics, array ordering rules, and encoding. Hash the canonical UTF-8 bytes with a documented cryptographic hash algorithm.

The server recomputes the hash. A caller-provided hash is never authoritative. Canonical document, hash, revision metadata, and current pointer are committed atomically in SQLite. Export files and search indexes are derived copies, not competing canonical stores.

## 6. Architecture graph

The graph models:
- Components and their responsibilities.
- Ports/interfaces and contract versions.
- Dependencies and direction.
- Data stores and data ownership.
- Trust boundaries and execution zones.
- Runtime/deployment nodes.
- Events and state transitions.
- External systems and adapters.

Each node and edge has a stable identity, type, description, owner, lifecycle state, and provenance. Dependencies should be typed (synchronous call, event, data read/write, control, deployment, trust relationship) rather than generic unlabeled arrows.

Graph rules include:
- No undeclared dependency across a forbidden boundary.
- No ambiguous ownership of canonical data.
- Required interfaces exist and have compatible versions.
- Cycles are flagged according to dependency type; not all cycles are automatically invalid.
- Security boundaries and data flows are represented.
- Every critical component maps to requirements and tests.

## 7. Requirement traceability

Each requirement has stable ID, type, priority, source, rationale, status, owner, and acceptance criteria. Traceability links:
- Objective → requirement.
- Requirement → architecture component/interface.
- Component → implementation task/artifact.
- Requirement/component → test or experiment.
- Test → result evidence.
- Decision → evidence and affected revisions.

Missing links are validation findings. A link is not proof of satisfaction; it only establishes traceability.

## 8. Evidence and claims

Evidence records are external to the AF-IR document's large payload where practical; AF-IR references immutable evidence IDs and hashes. Claims reference supporting and refuting evidence, evaluation method, uncertainty, and status. Evidence source excerpts remain untrusted content. Summaries must not replace source provenance.

A claim may be `supported`, `refuted`, `mixed`, `insufficient`, or `unverified`. The status reflects the evidence and method, not author confidence alone.

## 9. Validation layers

### 9.1 Structural validation
Required fields, types, IDs, references, enumerations, schema version, size/depth limits.

### 9.2 Referential validation
All referenced requirements, components, interfaces, evidence, claims, decisions, and artifacts exist and belong to the correct project/revision scope.

### 9.3 Semantic validation
Requirement clarity, ownership, boundary consistency, dependency semantics, complete acceptance criteria, explicit assumptions, and non-contradictory constraints.

### 9.4 Architecture validation
Coupling/cohesion signals, dependency direction, single-source-of-truth rules, data ownership, failure boundaries, deployment constraints, scalability assumptions, and integration feasibility.

### 9.5 Security validation
Trust boundaries, threat coverage, least privilege, data classification, secret handling, external input treatment, approval boundaries, and recovery implications.

### 9.6 Operational validation
Observability, backup/recovery, migration, performance assumptions, graceful degradation, supportability, and lifecycle management.

### 9.7 Evidence validation
Source quality, freshness, reproducibility, contradictions, evidence level, and claim-to-evidence coverage.

### 9.8 Assurance validation
Acceptance criteria map to test/inspection methods and results; unresolved failures remain visible.

## 10. Validation finding model

Each finding contains:
- Stable finding ID.
- Rule ID and validator version.
- Severity: info, warning, error, critical.
- Affected entity IDs and JSON paths.
- Explanation and evidence.
- Suggested remediation.
- Whether the finding blocks publication.
- Status and resolution reference.

A validator reports findings; it does not silently mutate the canonical document. Suggested fixes require explicit edits and revalidation.

## 11. Architecture decision records

Important decisions are recorded with context, decision, status, alternatives, consequences, evidence, affected components, and review trigger. Proposed, accepted, superseded, and rejected are distinct states. A decision record does not imply human approval unless a verified decision source is recorded.

## 12. Change impact and compatibility

A revision comparison identifies changed requirements, components, interfaces, data schemas, threats, tasks, and tests. Breaking interface or data changes require migration plans and compatibility analysis. A new AF-IR revision does not automatically authorize implementation or release.

## 13. Validation pipeline

1. Parse and schema-check.
2. Canonicalize candidate.
3. Resolve references.
4. Run deterministic invariants.
5. Run semantic/architecture rules.
6. Run security and operational checks.
7. Evaluate evidence coverage.
8. Produce immutable validation report.
9. Present findings and unresolved decisions.
10. Publish only after all blocking conditions are resolved and policy requirements are met.

Human approval and technical validation are separate gates.

## 14. Schema evolution

Every schema version has a published definition and migration notes. Migrations must preserve meaning, identify lossy transformations, and be testable. Unknown extension fields are preserved only where safe and specified. Old revisions remain interpretable through versioned validators or documented migration tooling.

## 15. Acceptance criteria

- Schema is machine-readable and versioned.
- Canonical serialization/hash is deterministic.
- Immutable revisions and atomic publication work.
- Traceability links can be queried and validated.
- Architecture graph checks produce actionable findings.
- Security, operational, and evidence validation are represented.
- Validation cannot be mistaken for approval.
- Revision diffs and migration risks are inspectable.

## 16. Open decisions

- JSON Schema dialect and exact schema layout.
- Canonical JSON serialization profile.
- Graph storage: relational tables first versus derived graph index.
- Stable identifier strategy.
- Extension namespace governance.
- Rule engine implementation and plugin model.

## 17. Current status

AF-IR is a proposed specification and architectural contract. The schema, compiler, validators, graph projections, and publication pipeline are not yet claimed implemented.
