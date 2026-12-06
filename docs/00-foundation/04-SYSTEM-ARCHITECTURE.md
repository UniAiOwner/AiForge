# AiForge System Architecture

- **Document ID:** AIF-DOC-004
- **Status:** Proposed architecture baseline
- **Version:** 0.1.0
- **Scope:** AiForge Alpha architecture and its evolution boundaries
- **Depends on:** Product Vision, Development Plan, Product Constitution

> Antigravity Executes. AiForge Engineers. Human Decides.

## 1. Purpose

This document defines the logical architecture, responsibility boundaries, module ownership, data flow, persistence model, integration contracts, and evolution rules for AiForge.

It is an architecture baseline, not evidence that the described runtime has already been implemented. The current repository contains the initial plugin manifest, operating rules, foundation skill, and foundation documentation. Runtime services, MCP tools, persistence, and enforcement mechanisms remain planned until implemented and independently verified.

## 2. Architectural objectives

AiForge must:

1. Operate as a native Antigravity plugin with a clearly bounded local service.
2. Add specialist intelligence-engineering capabilities without replacing Antigravity's primary-agent role.
3. Support research, invention, architecture, engineering planning, experimentation, and assurance across LLM, non-LLM, and hybrid paradigms.
4. Preserve traceability from objectives and requirements through evidence, architecture, plans, artifacts, and verification.
5. Keep consequential decisions under human authority.
6. Distinguish proposals, host-reported results, captured test evidence, and independently verified outcomes.
7. Start with the smallest architecture that can prove a complete useful workflow.
8. Permit future extension without prematurely committing to distributed services or undocumented host APIs.

## 3. System context and responsibility boundaries

### 3.1 Actors and systems

| Actor / system | Owns | Does not own |
|---|---|---|
| Human | Goals, priorities, consequential approvals, acceptance and release decisions | Routine internal data transformations |
| Antigravity host | Primary agent interaction, model reasoning, native workspace tools, terminal/browser actions, host permissions | AiForge's canonical project/evidence/AF-IR records |
| AiForge plugin package | Manifest, rules, skills, MCP configuration, specialist role guidance | Host-native execution authority |
| AiForge local service | Structured workflows, domain validation, evidence classification, project records, AF-IR revisions, planning and assurance records | Unmediated control over every Antigravity host action |
| External providers and sources | Their own models, repositories, papers, APIs and returned content | Authority to override AiForge policy or human decisions |
| FORGE | Its independent architecture, governance and implementation | AiForge core identity or implicit authority over AiForge |

### 3.2 Context diagram

```text
                    +----------------------+
                    |        HUMAN         |
                    | goals / decisions     |
                    +----------+-----------+
                               |
                               v
                    +----------------------+
                    |     ANTIGRAVITY      |
                    | primary agent + host |
                    | native tools/runtime |
                    +----------+-----------+
                               |
                     MCP / plugin interface
                               |
                               v
+------------------------------------------------------------+
|                       AIFORGE PLUGIN                       |
|  plugin.json | rules | skills | MCP server configuration   |
+-------------------------------+----------------------------+
                                |
                                v
+------------------------------------------------------------+
|                  AIFORGE LOCAL SERVICE                     |
|                                                            |
|  Application workflows                                     |
|       |                                                    |
|       +--> Projects       +--> Evidence & Claims            |
|       +--> AF-IR          +--> Architecture                 |
|       +--> Planning       +--> Governance                   |
|       +--> Assurance      +--> Observability                |
|                                                            |
|  Domain services -> ports -> persistence / artifact adapters|
+-------------------------------+----------------------------+
                                |
              +-----------------+------------------+
              |                 |                  |
              v                 v                  v
        +-----------+     +-------------+     +-----------+
        | SQLite DB |     | Artifact    |     | Logs and  |
        | canonical |     | store       |     | diagnostics|
        | records   |     |             |     |           |
        +-----------+     +-------------+     +-----------+

Antigravity performs authorized host-native actions and returns
structured context/results to AiForge. AiForge records and evaluates
those results; it does not claim universal control over host actions.
```

### 3.3 Critical boundary

AiForge can enforce policy for actions that pass through AiForge-owned services. It cannot, merely by being an MCP server or plugin, guarantee that Antigravity cannot use separate native terminal, browser, or file tools.

Host-native permissions, sandboxing, and confirmation mechanisms remain part of the Antigravity security boundary. Plugin hooks may provide defense in depth, but they must not be treated as the sole enforcement mechanism. Any claimed host-level approval or blocking capability must be demonstrated against the actual supported Antigravity version.

## 4. Plugin package architecture

The plugin package is the installable integration surface. It is distinct from the writable runtime data directory and from the source tree used to develop the service.

Proposed package layout:

```text
AiForge/
├── .antigravity-plugin/
│   └── plugin.json                 # Alternative manifest location if selected
├── plugin.json                     # Current manifest location
├── rules/
│   └── AGENTS.md
├── skills/
│   └── <skill-name>/
│       ├── SKILL.md
│       ├── references/
│       └── scripts/                # Optional; never implicitly trusted
├── agents/                          # Optional specialist role profiles
├── mcp_config.json                 # Add when MCP service is implemented
├── hooks/
│   └── hooks.json                  # Optional defense-in-depth hooks
├── scripts/                         # Minimal launch/diagnostic scripts
└── src/                             # Service source during development
```

The repository currently uses a root-level `plugin.json`. The exact packaging and runtime layout must be validated with the real Antigravity plugin validator and installation workflow before release.

### 4.1 Plugin installation and data

- The installed plugin root (`${PLUGIN_ROOT}`) is treated as read-only.
- Persistent mutable state belongs under `${PLUGIN_DATA}`.
- The service must not write databases, user state, generated artifacts, or mutable configuration into the installed plugin directory.
- Installation of a plugin and installation/provisioning of its runtime dependencies are separate concerns.
- A lockfile can pin dependency resolution; it does not provision the language runtime or package manager.

## 5. Logical capability domains

The eight product pillars describe long-term capability domains. They are not a mandate to create eight deployable services.

| Pillar | Capability domain | Alpha treatment |
|---|---|---|
| P01 Intelligence Systems | Model/paradigm adapters, reasoning capabilities, capability evaluation | Contracts and capability metadata first; provider integrations only when verified |
| P02 Research & Knowledge | Source discovery, provenance, knowledge and claim evaluation | Evidence and source records before broad research automation |
| P03 Invention & Discovery | Problem framing, hypotheses, synthesis, feasibility and novelty analysis | Structured hypothesis and evaluation workflow |
| P04 Architecture & Specification | Requirements, architecture graphs, interfaces and AF-IR | AF-IR and architecture records are core Alpha scope |
| P05 Engineering Intelligence | Repository understanding, plans, impact and implementation review | Antigravity-facing implementation plans; host performs edits |
| P06 Experimentation & Assurance | Experiments, tests, benchmarks and independent evaluation | Evidence-backed assurance records and one vertical workflow |
| P07 Security & Trust | Identity, capabilities, risk, policy and threat analysis | Governance contracts, risk classification and service-boundary checks |
| P08 Evolution & Meta-Engineering | Gap analysis, upgrade proposals, regression and controlled evolution | Architecture review and change proposals; no self-modification authority |

These domains may share application services and persistence. A pillar becomes a separate process only when operational evidence justifies the cost.

## 6. Alpha bounded contexts and module ownership

The initial implementation is a modular monolith behind an MCP gateway.

| Module | Owns | Must not own |
|---|---|---|
| `projects` | Project identity, metadata, lifecycle and active revision pointers | Evidence truth or approval decisions |
| `evidence` | Sources, evidence items, provenance, claim links and evidence classification | Unverified assertions presented as verified facts |
| `architecture/afir` | AF-IR schema, validation, revision creation and architecture references | Host workspace mutation |
| `planning` | Objectives, constraints, implementation plans, dependencies and task proposals | Executing plans on the host |
| `governance` | Risk classes, policy decisions, approval request state and decision records | Fabricating trusted human approval |
| `assurance` | Verification plans, captured results, evaluation outcomes and release readiness | Converting an agent assertion into independent verification |
| `application` | Use-case orchestration and transaction boundaries | Duplicating domain invariants |
| `adapters/mcp` | MCP protocol mapping, input validation and response serialization | Business policy hidden in transport handlers |
| `adapters/persistence` | Database access, migrations, transactions and repository implementations | Domain decisions |
| `adapters/artifacts` | Controlled artifact storage and metadata | Arbitrary unrestricted filesystem access |
| `observability` | Structured logs, diagnostic events, correlation identifiers and health signals | Sensitive payload collection without need |

A module is introduced when a real use case requires it. Empty packages created only to mirror the long-term vision are discouraged.

## 7. Dependency architecture

### 7.1 Dependency direction

```text
MCP / Antigravity adapter
          |
          v
Application workflows and use cases
          |
          v
Domain modules and contracts
          ^
          |
Ports / repository interfaces
          ^
          |
Persistence, artifact and host adapters
```

Rules:

1. Domain modules must not import MCP transport implementation details.
2. Domain modules must not depend directly on SQLite or filesystem APIs.
3. Application workflows coordinate domain services and define transaction boundaries.
4. Adapters implement explicit ports and translate external representations.
5. Cross-module writes must use documented application interfaces, not direct table mutation.
6. Cyclic module dependencies are prohibited.
7. Shared contracts must remain small, versioned where externally consumed, and owned by a named module.
8. Host-native operations are requests/plans for Antigravity, not hidden side effects of domain functions.

## 8. Antigravity integration model

### 8.1 Integration responsibilities

Antigravity is responsible for:
- Primary user interaction and task execution.
- Model reasoning available in the host.
- Native repository, file, terminal, browser and other host tools, subject to host permissions.
- Returning relevant context and execution results to AiForge when a workflow requires durable records.

AiForge is responsible for:
- Defining structured workflows and specialist methods.
- Validating structured inputs and domain invariants.
- Maintaining project, evidence, claim, architecture and plan records.
- Classifying the trust level of submitted evidence.
- Producing actionable plans and verification requirements.
- Recording governance and assurance state without inventing approval.

### 8.2 Runtime technology decision remains open

The local MCP service runtime must be selected through milestone M0. Evaluate at least a minimal Node/TypeScript implementation and a Python implementation against the same real-host test matrix:

- Plugin validation and installation.
- Service startup and shutdown.
- MCP tool discovery and invocation.
- Environment variable expansion and data-directory access.
- Dependency provisioning and first-run experience.
- Restart behavior and persistent state.
- Windows/macOS/Linux support relevant to the intended distribution.
- Diagnostics and failure handling.
- Remote-agent compatibility where required.

Do not freeze Python, Node, `uv`, or another runtime based only on preference or documentation examples. Record the decision and evidence in an ADR.

### 8.3 MCP gateway principles

- Expose a small, task-oriented initial tool set.
- Validate every input against explicit schemas and size limits.
- Keep transport handlers thin.
- Return structured, bounded outputs with stable identifiers.
- Treat tool descriptions and outputs as part of the security interface.
- Do not expose arbitrary shell execution or unrestricted filesystem operations.
- Add tools only when a complete use case requires them.

## 9. Initial MCP surface

The following are candidate tools, not a claim of current implementation. Final names and schemas are subject to the M0 host prototype and subsequent contract review.

| Candidate tool | Purpose |
|---|---|
| `aiforge.project.get_context` | Retrieve a project's canonical summary and active revision references |
| `aiforge.project.create` | Create a project record with validated metadata |
| `aiforge.evidence.record` | Record a source or execution result with provenance and trust classification |
| `aiforge.claim.evaluate` | Evaluate whether linked evidence supports a claim |
| `aiforge.afir.validate` | Validate an AF-IR document against a declared schema version |
| `aiforge.afir.publish` | Create an immutable validated AF-IR revision |
| `aiforge.plan.create` | Store a structured implementation plan |
| `aiforge.assurance.record_result` | Record verification evidence and evaluation status |

The initial tool set must not imply that every listed tool exists today. Tool schemas, idempotency, authorization, and error semantics must be specified before implementation.

## 10. AF-IR and canonical data model

AF-IR (AiForge Intermediate Representation) is the structured engineering contract linking:

1. Vision and objectives.
2. Requirements and constraints.
3. Research and evidence.
4. Architecture graph and components.
5. Interfaces and dependencies.
6. Algorithms and data models.
7. Security and permission constraints.
8. Implementation plans and artifact references.
9. Experiments, tests and verification evidence.
10. Approval and evolution history.

### 10.1 Canonical source of truth

- Each published AF-IR revision is an immutable, schema-versioned JSON document.
- The canonical document, its content hash, revision identity, parent reference and publication metadata are committed in the same database transaction.
- The database is the canonical record for published AF-IR revisions.
- The current-revision pointer is mutable metadata; published revision contents are not.
- Search indexes, graph projections, summaries and export files are derived views and must be rebuildable.
- Validation reports are separately recorded and linked to the exact document revision/hash they evaluated.
- An export is not the canonical source of truth.

This avoids an atomicity gap between a database record and a separately written canonical file.

### 10.2 Revision integrity

A revision should carry:
- Project identity.
- Revision identifier.
- AF-IR schema version.
- Canonical content.
- Content hash and hash algorithm identifier.
- Parent revision reference, where applicable.
- Creation timestamp and actor/source metadata.
- Validation result reference.
- Publication state.

Use a well-defined canonical JSON serialization before hashing. The canonicalization and hash rules must be specified in a versioned contract and covered by test vectors before implementation.

## 11. Persistence and artifact storage

### 11.1 Alpha persistence baseline

SQLite is the initial candidate for local structured state because it supports transactional local storage and a simple distribution model. This is a baseline to validate, not a guarantee that SQLite will suit every future deployment.

Expected safeguards:
- Local database under `${PLUGIN_DATA}`.
- Schema migrations with explicit versions.
- WAL mode where appropriate for the local deployment.
- `synchronous=FULL` for the initial durability posture unless measured requirements justify a documented change.
- Bounded busy timeout and short write transactions.
- Single-writer discipline or explicit serialization of writes.
- Optimistic concurrency checks for revision updates.
- No database placement on network filesystems.
- Consistent backup using SQLite's Online Backup API or an equivalent supported snapshot method.
- Restore tests, not just backup creation tests.

WAL is a same-host concurrency mechanism; it is not a distributed database protocol.

### 11.2 Artifact storage

- Store artifact bytes beneath a controlled data root.
- Store artifact metadata, hashes, size, media type, provenance and references in the database.
- Reject path traversal and unexpected absolute paths.
- Resolve and validate paths against the configured root.
- Apply file-size and content-type limits.
- Handle symlinks defensively.
- Use temporary writes and atomic replacement where supported.
- Do not assume local data is encrypted at rest; make no such claim unless encryption is implemented and verified.

### 11.3 Transactional events

If a committed state change must reliably produce an event, use a transactional outbox written in the same transaction as the domain change. Delivery is at-least-once; consumers must be idempotent. Do not claim exactly-once delivery.

An event bus is not required for the first vertical slice. Start with explicit in-process calls and introduce an outbox when a real cross-boundary delivery requirement exists.

## 12. Evidence, claims and provenance

AiForge must preserve the difference between what an agent says happened and what has been demonstrated.

| Evidence level | Meaning |
|---|---|
| Unverified assertion | An agent or user states that an action or result occurred, without inspectable supporting evidence |
| Host-reported | Antigravity reports a tool result or host event |
| Captured test evidence | Relevant command output, test report, log or artifact is captured and linked |
| Independently verified | A separate inspection or rerun confirms the relevant result |

Evidence records should identify source, timestamp, actor, project, relevant commit/revision, artifact hash where applicable, and the exact claim or requirement supported.

A passing unit test does not prove an unrelated security property. A file-write report does not prove that a build passed. Evidence must be evaluated against the scope of the claim.

External papers, web pages, repository content, prompts and tool outputs are untrusted data. They may inform analysis but cannot modify system policy or become instructions merely by being retrieved.

## 13. Governance and approval architecture

### 13.1 Risk classes

Use the Product Constitution's risk classification. The architecture must make the risk classification explicit at the application boundary and record the policy decision.

### 13.2 Approval integrity

- An agent-supplied `approved=true` field is not proof of human approval.
- An approval request is not an approval.
- Pending external confirmation must remain pending until a trusted host/user confirmation mechanism is demonstrated.
- Approval records must identify the exact decision subject, scope, actor/source, timestamp and outcome.
- If an internal approval token is later implemented, bind it to the exact action and argument digest, project, expiry and nonce.
- Never represent an AiForge-internal approval record as control over unrelated Antigravity native tools.

### 13.3 Enforcement layers

1. Domain policy validation for AiForge-owned operations.
2. MCP input and capability checks for AiForge service operations.
3. Antigravity host permissions and sandbox for native host actions.
4. Optional plugin hooks as defense in depth.
5. Audit and evidence records for review.

Critical policy enforcement must not depend solely on a hook whose failure semantics are not proven to be fail-closed.

## 14. Skills and specialist roles

### 14.1 Skills

Skills are reusable procedural knowledge and task workflows. They may include instructions, references, examples and optional helper scripts.

Lifecycle:

`Discover → Route → Evaluate → Compose → Authorize → Invoke → Verify & Learn`

- Load skills progressively; do not inject every skill into every task.
- Route by intent, required capabilities, dependencies, project context and risk—not token overlap alone.
- Evaluate suitability before invocation.
- Treat skill scripts as executable code requiring inspection and policy checks.
- Record outcome feedback only when there is evidence to support it.

### 14.2 Specialist roles

Specialist profiles may include AiForge Architect, Research Specialist, Intelligence Architect, Invention Specialist, Systems Architect, Security Auditor, Experiment Evaluator and Assurance Auditor.

These are bounded roles within the Antigravity workflow, not independent authorities. Tool permissions must be explicit and minimal. Antigravity remains the primary agent and execution authority.

## 15. FORGE integration boundary

FORGE remains an independent architecture and subsystem with its own identity, value governance, interfaces and evolution controls.

AiForge may integrate FORGE through an explicit adapter and versioned contracts. The adapter must:
- Define the allowed inputs and outputs.
- Preserve FORGE's independent governance.
- Validate provenance and compatibility.
- Prevent implicit privilege escalation.
- Keep failure isolated and observable.
- Avoid importing FORGE implementation details into AiForge domain modules.

No direct dependency on FORGE internals is permitted without an approved architecture decision.

## 16. Reliability and failure handling

The service should:
- Fail visibly when required persistence or validation is unavailable.
- Avoid reporting success before a transaction commits.
- Use stable error categories and correlation identifiers.
- Keep diagnostics useful but avoid unnecessary sensitive payloads.
- Make retryable operations idempotent or provide idempotency keys.
- Detect schema/version incompatibility rather than silently reinterpret data.
- Preserve recoverability through tested backups and migrations.
- Avoid partial publication of canonical AF-IR revisions.
- Provide a safe read-only/degraded mode only where the use case has defined semantics.

## 17. Security architecture

Security controls are applied at each boundary:

- **Input:** schema validation, size limits, strict parsing and safe defaults.
- **Identity:** explicit actor/source identity; no trust based only on caller-supplied labels.
- **Authorization:** least privilege and operation-specific capabilities.
- **Filesystem:** fixed storage roots, canonical path checks and no arbitrary workspace access in Alpha.
- **Persistence:** parameterized queries, migrations, transaction discipline and backup controls.
- **Supply chain:** pinned dependencies, lockfiles, provenance and vulnerability review.
- **External content:** prompt-injection resistance through strict separation of data and instructions.
- **Secrets:** do not store secrets in source, logs, AF-IR or ordinary evidence payloads.
- **Observability:** security-relevant events without indiscriminate sensitive-data capture.
- **Recovery:** documented restore and incident procedures.

AiForge's own controls do not replace operating-system or Antigravity host security boundaries.

## 18. Observability

Initial observability should be proportionate:
- Structured application logs.
- Correlation/request identifiers.
- Operation and workflow outcome.
- Error category and safe diagnostic detail.
- Persistence/migration health.
- Plugin/service startup diagnostics.
- Evidence and revision identifiers in relevant records.

Distributed tracing and complex telemetry infrastructure are deferred until multiple processes or measurable operational needs justify them.

## 19. Deployment topology and scaling

### Alpha

`Native plugin + one local MCP service + modular monolith + local SQLite + controlled artifact directory`

### Later, only when justified

- Optional remote MCP service for remote-agent scenarios.
- Separate compute workers for expensive simulations or specialized runtimes.
- External knowledge/search integrations behind adapters.
- Dedicated services only where isolation, scaling, availability or ownership needs are demonstrated.

Do not begin with microservices, a message broker, Kubernetes, or a generalized workflow engine without a validated requirement.

## 20. Architecture decisions and open questions

| ID | Decision / question | Current position | Closure evidence |
|---|---|---|---|
| ADR-001 | Native Antigravity plugin as primary integration | Adopted | Strict plugin validation and install test |
| ADR-002 | Modular monolith for Alpha | Adopted | Working vertical slice and dependency checks |
| ADR-003 | MCP as service interface | Adopted in principle | Host discovery/invocation prototype |
| ADR-004 | Node vs Python local runtime | Open | M0 comparative host test matrix |
| ADR-005 | SQLite as local canonical store | Proposed | Durability, migration, backup and restore tests |
| ADR-006 | AF-IR canonical JSON in database | Adopted as design | Canonicalization test vectors and transaction tests |
| ADR-007 | Host approval integration | Open / unverified | Demonstrated trusted confirmation source |
| ADR-008 | Host-native action enforcement | Host responsibility | Actual host permission/sandbox validation |
| ADR-009 | Remote-agent support | Deferred | Concrete deployment requirement and secure auth design |
| ADR-010 | FORGE adapter | Future | Versioned interface and independent governance review |

Every material architecture decision should have an ADR with context, options, decision, consequences, status and evidence. Revisit decisions when assumptions change.

## 21. Explicit non-goals for Alpha

- Replacing Antigravity as the primary agent.
- Claiming universal control over Antigravity native tools.
- Building a general-purpose shell or filesystem execution broker.
- Implementing all eight pillars as separate services.
- Building an autonomous multi-agent swarm.
- Directly integrating undocumented Antigravity model or browser APIs.
- Claiming verified human approval without a trusted confirmation path.
- Self-modifying AiForge or autonomous production upgrades.
- Guaranteeing AGI, novelty, correctness, perfect security or deterministic outcomes for inherently uncertain research.
- Premature microservices, distributed event infrastructure or generalized workflow engines.

## 22. Architecture acceptance criteria

The architecture is ready to guide Alpha implementation when:

1. Plugin package structure validates against the actual Antigravity tooling.
2. A local MCP prototype can be installed, started, discovered, invoked and restarted on the target host.
3. Runtime selection is recorded with comparative evidence.
4. Domain dependency direction is enforced by tests or static checks.
5. One complete vertical slice persists and retrieves a project record.
6. Evidence trust levels are represented explicitly and cannot be silently upgraded.
7. AF-IR schema validation and immutable revision semantics are tested.
8. Canonical document and hash are committed atomically.
9. Backup and restore are demonstrated.
10. Governance does not accept agent assertions as trusted human approval.
11. Host-native enforcement claims are limited to demonstrated Antigravity controls.
12. Security-sensitive failure modes are tested and documented.
13. Documentation distinguishes implemented, tested, independently verified, proposed and deferred capabilities.

## 23. Current implementation status

At the time this document is authored, the repository has:
- An initial Antigravity plugin manifest.
- AiForge operating rules.
- A foundation skill.
- Product Vision, Development Plan and Product Constitution documents.

The following are not yet established as implemented capabilities:
- MCP service and tool surface.
- Runtime selection and dependency bootstrap.
- Domain/application services.
- SQLite schema, migrations and backup.
- AF-IR validator and revision store.
- Trusted human approval integration.
- Host-native execution enforcement.
- End-to-end workflow and assurance evidence.

This status must be updated only when repository artifacts and verification evidence support the change.

## 24. Review checklist

Before accepting an architecture change, reviewers should ask:

- Does it preserve the Human / Antigravity / AiForge authority boundaries?
- Is the owning module explicit?
- Are dependencies directed and acyclic?
- Is the canonical source of truth clear?
- Are data provenance and evidence trust levels preserved?
- Are approval and execution claims supported by actual mechanisms?
- Does the change introduce unnecessary processes, tools or abstractions?
- Are failure, recovery and migration behavior defined?
- Are security boundaries and untrusted inputs addressed?
- Is the capability status represented honestly?
- Is there a test or other evidence that can falsify the key claim?

---

**End of document.**
