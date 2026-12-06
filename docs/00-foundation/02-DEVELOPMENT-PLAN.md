# AiForge — Development Plan & Delivery Roadmap

> **Delivery principle:** prove the host integration first, then build the smallest complete evidence-to-engineering vertical slice.
>
> **Governing model:** Antigravity Executes. AiForge Engineers. Human Decides.

- **Document ID:** AIF-DOC-002
- **Status:** Proposed baseline plan
- **Version:** 0.1.0
- **Last updated:** 2026-12-06
- **Companion:** [Product Vision](./01-PRODUCT-VISION.md)
- **Implementation status:** Planning baseline only. Milestones are not complete until their exit evidence is recorded.

---

## 1. Purpose

This document defines the order in which AiForge should be validated and built. It is designed to prevent premature complexity, unsupported architecture assumptions, and a gap between product ambition and working software.

The first objective is not to implement all eight long-term capability pillars. It is to prove that AiForge can operate as a reliable Antigravity plugin, exchange structured information through a real MCP connection, preserve trustworthy project/evidence/architecture records, and produce a useful engineering plan that Antigravity can execute.

## 2. Planning rules

1. **Evidence gates progression.** A milestone is not complete because code exists or an agent reports success.
2. **Host integration before domain expansion.** Prove installation, process startup, MCP discovery, tool invocation, and restart behavior before building a large runtime.
3. **One complete vertical slice.** Prefer an end-to-end workflow over many empty modules.
4. **No speculative dependencies.** Freeze runtime, database, and framework choices only after a representative test.
5. **Antigravity remains the executor.** AiForge plans, structures, evaluates, and records; Antigravity uses its authorized native tools for workspace execution.
6. **Human approval must be authentic.** An agent-provided flag is not a human approval event.
7. **Security is an acceptance criterion.** Do not defer trust boundaries, input validation, or authorization until after feature completion.
8. **Keep evidence levels distinct.** Agent assertion, host-reported result, captured test output, and independent verification are not interchangeable.
9. **No false completion claims.** Record partial, failed, blocked, and unverified work honestly.
10. **Change the plan through evidence.** Material changes to scope, authority, architecture, or runtime require a recorded decision.

## 3. Delivery strategy

### 3.1 Architecture strategy

Start with:
- Native Antigravity plugin package.
- One local MCP service process.
- Modular monolith for domain and application services.
- Explicit typed contracts at module boundaries.
- Local persistent storage under `${PLUGIN_DATA}`.
- Small, versioned artifact contracts.
- Structured logs and a minimal audit trail.

Do not start with:
- A fleet of microservices.
- A generic distributed workflow engine.
- A general-purpose code execution runtime.
- Broad workspace filesystem access.
- Direct model-provider integrations without a proven requirement.
- Empty packages for every future capability pillar.

### 3.2 Runtime feasibility decision

The MCP runtime is not frozen yet.

M0 must compare at least:
- **Node.js/TypeScript MCP prototype**
- **Python MCP prototype**

The comparison must take place in the actual target Antigravity environment, not only in an isolated local script. The preferred candidate is the simplest option that can be installed, started, discovered, invoked, restarted, and maintained reliably across the intended development environment.

Evaluation dimensions:
- Official host compatibility and documented integration path.
- Runtime availability and installation friction.
- Cross-platform behavior.
- Startup and shutdown reliability.
- MCP initialize/handshake and tool discovery.
- Tool invocation and structured input/output.
- Environment variable and plugin path handling.
- Persistent data access through `${PLUGIN_DATA}`.
- Error propagation and diagnostics.
- Dependency pinning and update strategy.
- Packaging size and operational complexity.
- Testability and maintainability.

A lockfile makes dependency resolution more reproducible; it does not install the runtime or package manager. The selected approach must document runtime prerequisites and failure behavior.

## 4. Milestones

## M0 — Host and runtime feasibility

**Objective:** Prove that the plugin and a minimal MCP service work inside the real Antigravity host.

**Scope:**
- Inspect and validate the native plugin manifest and directory layout.
- Build the smallest possible MCP server prototype in Node/TypeScript.
- Build the equivalent minimal Python prototype.
- Configure each prototype through the plugin's MCP configuration.
- Test host installation, service startup, handshake, tool discovery, invocation, and restart.
- Test read/write behavior only within the intended plugin data directory.
- Record exact host version, operating system, runtime versions, commands, and outputs.

**Acceptance tests:**
- [ ] Strict plugin validation passes using the supported Antigravity CLI.
- [ ] Plugin installs in the target Antigravity environment.
- [ ] MCP service starts without manual source edits after installation.
- [ ] Host completes MCP initialization and discovers the test tool.
- [ ] Host invokes the test tool and receives the expected structured response.
- [ ] Invalid input produces a bounded, understandable error.
- [ ] Service restart does not corrupt plugin state.
- [ ] Persistent test data survives service restart.
- [ ] Read-only plugin root is not used for mutable runtime data.
- [ ] Node and Python results are compared using the same test matrix.
- [ ] Runtime decision and known limitations are recorded.

**Exit gate:** A real Antigravity session has successfully installed the plugin, connected to the selected MCP server, invoked a tool, and repeated the operation after restart. The runtime decision is evidence-backed.

**Out of scope:** Domain database, AF-IR, research workflows, broad tool catalogue.

## M1 — Core contracts and project context

**Objective:** Establish stable domain contracts and minimal persistent project identity.

**Scope:**
- Define identifiers, timestamps, errors, validation conventions, and schema-version rules.
- Define project create/get/update lifecycle.
- Introduce persistence adapter and explicit migrations.
- Define ownership and dependency rules between domain, application, and adapter layers.
- Add structured diagnostics without logging secrets.

**Initial project fields (proposed):**
- Project identifier.
- Display name and concise objective.
- Lifecycle status.
- Created/updated timestamps.
- Schema version where required.
- Optional metadata with bounded size and validation.

**Acceptance tests:**
- [ ] Project creation and retrieval work through MCP.
- [ ] Invalid and duplicate identifiers are handled deterministically.
- [ ] Persistence survives process restart.
- [ ] Migrations work from an empty database and a prior supported version.
- [ ] Transaction rollback leaves no partial project state.
- [ ] Domain modules do not import the MCP SDK or access the database directly.
- [ ] Input sizes and metadata shapes are bounded.

**Exit gate:** Project context is persistent, validated, and accessible through the host.

## M2 — Evidence and claims

**Objective:** Make research inputs and engineering claims traceable.

**Scope:**
- Record evidence sources and source metadata.
- Record claims separately from evidence.
- Model support, contradiction, qualification, and unresolved relationships.
- Preserve provenance, capture time, source type, and content integrity metadata.
- Treat retrieved documents, web pages, repository text, and model outputs as untrusted data.

**Evidence trust levels:**
1. **Unverified assertion:** a human or agent states that something happened or is true, but no supporting artifact is captured.
2. **Host-reported:** Antigravity reports a tool result or action; the underlying result has not been independently inspected.
3. **Captured test evidence:** test output, logs, or artifacts are stored and linked to the claim.
4. **Independently verified:** a separate inspection or rerun confirms the relevant result.

These levels describe evidence provenance, not universal truth. A test can be invalid or incomplete; the verification method and scope must also be recorded.

**Acceptance tests:**
- [ ] Evidence source can be recorded and retrieved.
- [ ] Claims can reference one or more evidence records.
- [ ] Contradictory evidence is preserved rather than overwritten.
- [ ] Missing provenance is explicit.
- [ ] Content integrity hashes are reproducible.
- [ ] Untrusted source content cannot change policy or authority.
- [ ] Evidence level cannot be elevated without the required artifact and verification event.

**Exit gate:** A reviewer can trace a material claim to its source and determine what has and has not been verified.

## M3 — AF-IR and architecture model

**Objective:** Create a versioned intermediate representation connecting problem understanding to system design.

**Scope:**
- Define AF-IR schema and canonical serialization.
- Define immutable published revisions and parent-revision relationships.
- Define requirements, constraints, evidence references, claims, components, interfaces, dependencies, security constraints, plans, and verification plans.
- Validate references, required fields, dependency consistency, and applicable cycle rules.
- Produce human-readable validation reports.

**Canonical storage rule:**
- Store the canonical AF-IR document, revision metadata, and its content hash in the same database transaction.
- Treat graph projections, search indexes, and exported files as derived/rebuildable views.
- Keep validation reports separate from the canonical document.
- Do not split canonical truth between a database row and an independently updated file.

**Acceptance tests:**
- [ ] AF-IR documents validate against a versioned schema.
- [ ] Published revisions are immutable.
- [ ] A new revision references its parent.
- [ ] Revision conflicts are detected.
- [ ] Canonical hashes are stable for the defined canonical serialization.
- [ ] Broken evidence and component references are reported.
- [ ] Invalid dependency relationships are rejected or explicitly classified.
- [ ] Validation reports do not mutate historical AF-IR documents.
- [ ] Exported representations can be regenerated from canonical storage.

**Exit gate:** A complete AF-IR revision can be created, validated, retrieved, compared, and exported reproducibly.

## M4 — Governance and implementation planning

**Objective:** Produce bounded, reviewable plans without claiming authority over Antigravity's host tools.

**Scope:**
- Define AiForge-owned capability and risk policy.
- Classify actions by impact and reversibility.
- Define pending approval states and approval provenance contracts.
- Generate implementation plans linked to AF-IR requirements and architecture components.
- Include dependencies, acceptance criteria, risks, and verification tasks.

**Important authority rule:**
AiForge can enforce its own state transitions and tools. It cannot claim to universally prevent Antigravity from using separate native tools. Host permissions remain the execution boundary. Until a trusted human-approval mechanism is demonstrated, approval-required actions remain pending external confirmation.

**Acceptance tests:**
- [ ] Every plan task has a clear objective and acceptance criteria.
- [ ] Tasks trace to requirements or explicitly identify discovery work.
- [ ] Dependencies are valid and cycles are handled.
- [ ] Risk classification is deterministic for defined policy inputs.
- [ ] Protected AiForge transitions are denied when policy requirements are unmet.
- [ ] Agent-supplied approval flags cannot create trusted approval records.
- [ ] Plan revisions preserve history and rationale.
- [ ] The plan can be consumed by Antigravity without granting AiForge host execution authority.

**Exit gate:** AiForge produces a coherent, traceable implementation plan and accurately represents approval and host-execution boundaries.

## M5 — End-to-end Antigravity workflow

**Objective:** Demonstrate the first complete idea-to-plan workflow through the real host.

**Workflow:**
1. Human provides an engineering idea and goals.
2. Antigravity performs research using its available, authorized capabilities.
3. Antigravity supplies relevant source information to AiForge.
4. AiForge records evidence and provenance.
5. Claims, assumptions, contradictions, and open questions are structured.
6. Requirements and constraints are defined.
7. AF-IR is created and validated.
8. Architecture and risk assessments are produced.
9. Implementation and verification plans are generated.
10. Human reviews the plan.
11. Antigravity performs any approved implementation work through host tools.
12. Host-reported and captured test evidence is returned to AiForge.
13. AiForge assesses evidence without conflating assertion and verification.

**Acceptance tests:**
- [ ] Workflow completes in a real Antigravity session.
- [ ] Every state transition is traceable.
- [ ] Failure at any step produces a recoverable, understandable state.
- [ ] Repeated requests do not create uncontrolled duplicate records.
- [ ] The workflow can resume after service restart.
- [ ] The final report distinguishes verified, host-reported, unverified, failed, and unresolved items.

**Exit gate:** The first proof-of-value workflow completes end-to-end with inspectable artifacts and no authority-boundary violations.

## M6 — Assurance, recovery, and release readiness

**Objective:** Demonstrate that the first vertical slice is safe enough and reliable enough for a controlled release.

**Scope:**
- Security and adversarial testing.
- Persistence fault and recovery testing.
- Backup and restore.
- Audit and provenance review.
- Dependency and packaging review.
- Documentation and operational runbook.
- Independent architecture and implementation review.

**Acceptance tests:**
- [ ] Prompt-injection and untrusted-source tests pass.
- [ ] Fake-approval tests pass.
- [ ] Input validation and resource-bound tests pass.
- [ ] Artifact path traversal and symlink tests pass if artifact paths are implemented.
- [ ] Artifact tampering is detected where integrity hashes are used.
- [ ] Database migration, restart, and recovery tests pass.
- [ ] Backup can be restored and validated.
- [ ] Outbox duplicate delivery is safe if an outbox is implemented.
- [ ] No unresolved Critical or High severity defects remain.
- [ ] Independent reviewer confirms documented boundaries match implementation.
- [ ] Known limitations and unsupported environments are published.

**Exit gate:** Release criteria are met with recorded test evidence, recovery evidence, and independent review.

---

## 5. Initial MCP surface

Start with a deliberately small set of domain tools. Exact names and schemas are subject to M0/M1 contract validation.

| Candidate tool | Purpose | Initial boundary |
|---|---|---|
| `aiforge.project.create` | Create project context | Validated project metadata only |
| `aiforge.project.get_context` | Retrieve project context | Read project records |
| `aiforge.evidence.record` | Record supplied evidence | No autonomous web browsing implied |
| `aiforge.claim.evaluate` | Record a claim and evidence links | No automatic truth assertion |
| `aiforge.afir.publish` | Create an AF-IR revision | Schema-validated structured document |
| `aiforge.afir.validate` | Validate AF-IR | Read/validate; no hidden mutation |
| `aiforge.plan.create` | Create an implementation plan | Planning only; no execution |
| `aiforge.assurance.record_result` | Record verification evidence | Trust level requires supporting artifacts |

Do not add general-purpose `execute`, `run_command`, `workspace_write`, or `approve_action` tools to the initial surface.

## 6. Proposed initial module ownership

This is a logical ownership map, not a requirement to create all directories before they are needed.

| Module | Owns | Must not own |
|---|---|---|
| `projects` | Project identity and lifecycle | Arbitrary workspace file access |
| `evidence` | Sources, claims, provenance, relationships | Permission decisions |
| `architecture` | AF-IR, architecture contracts and validation | Code execution |
| `planning` | Implementation and verification plans | Repository mutation |
| `governance` | AiForge policy and protected state transitions | Antigravity host permissions |
| `assurance` | Verification assessment and reports | Rewriting historical evidence |
| `application` | Use-case orchestration and transaction boundaries | Domain ownership |
| `adapters/mcp` | Protocol transport and input/output mapping | Business rules |
| `adapters/persistence` | Database implementation and migrations | Domain policy |
| `observability` | Structured logs and diagnostics | Secret storage |

**Dependency direction:**

```text
MCP / Host Adapters
        |
        v
Application Services
        |
        +------> Governance policies
        |
        +------> Domain modules
        |          |
        |          v
        |      Domain contracts
        |
        v
Ports / Interfaces
        ^
        |
Persistence and infrastructure adapters
```

Domain modules must not import the MCP SDK or directly depend on database implementation details.

## 7. Persistence and reliability baseline

The first persistence candidate is local SQLite. Final library and runtime choices depend on M0.

If SQLite is selected:
- Keep the database under the host-provided local `${PLUGIN_DATA}` directory.
- Use WAL only where its same-host filesystem assumptions are satisfied; do not place the active database on a network filesystem.
- Use explicit transaction boundaries and short write transactions.
- Configure a bounded busy timeout and a deliberate durability policy.
- Use optimistic revision checks for concurrent updates.
- Prefer a single-writer discipline for the initial local service.
- Use migrations with tested upgrade paths.
- Use the SQLite Online Backup API or an equivalent consistent snapshot mechanism for live backups.
- If an outbox is introduced, design for at-least-once delivery and idempotent consumers; do not claim exactly-once delivery.
- Do not claim encryption at rest unless it is actually implemented and verified.

## 8. Security and trust requirements

Security is a cross-cutting acceptance condition, not a later feature.

Minimum requirements:
- Validate all tool inputs and bound sizes, nesting, and execution time.
- Treat external research content and model output as untrusted data.
- Keep policy and authority decisions out of prompt text.
- Apply least privilege to every AiForge-owned capability.
- Keep secrets out of logs, errors, artifacts, and ordinary project records.
- Avoid arbitrary filesystem access in the initial workflow.
- Use canonical storage paths and defend against traversal and symlink escapes wherever file storage is introduced.
- Record provenance for material actions and state changes.
- Fail closed for AiForge-owned protected state transitions when required policy checks cannot be completed.
- Do not imply that an AiForge policy check controls Antigravity's separate host tools.

## 9. Verification model

Each milestone should produce evidence in a standard format.

For every acceptance test, record:
- Test identifier and requirement covered.
- Environment and version information.
- Exact command or host interaction.
- Expected result.
- Actual result.
- Captured output or artifact reference.
- Pass, fail, blocked, or not-run status.
- Reviewer and verification level.
- Known limitations.

### Evidence levels

| Level | Meaning | Example |
|---|---|---|
| E0 — Assertion | Textual claim without captured supporting artifact | "The plugin works" |
| E1 — Host-reported | Host or agent reports an action/result | Tool call reports success |
| E2 — Captured evidence | Output, log, artifact, or test result is retained | Test output attached to run |
| E3 — Independently verified | A separate inspection or rerun confirms the scoped result | Independent clean-environment rerun |

An E3 result applies only to the tested scope and environment. It is not a universal guarantee.

## 10. Architecture readiness and confidence

The project may use a weighted readiness index to track evidence maturity across:
- Product boundaries.
- Host integration.
- Module ownership and contracts.
- AF-IR and data integrity.
- Security and governance.
- Persistence and recovery.
- Verification and operations.

A score is a management indicator, not a statistical probability that the architecture is correct. It must be supported by a visible rubric, evidence links, unresolved risks, and independent review.

Do not report "99% confidence" as a probability or as a substitute for acceptance tests. The target is a high-assurance readiness state with:
- All critical acceptance tests passing.
- No unresolved Critical or High severity defects.
- No undocumented host API dependency.
- Demonstrated Antigravity installation and MCP communication.
- Tested persistence, migration, backup, and restore.
- Tested governance and security boundaries.
- AF-IR lifecycle and integrity tests passing.
- Independent review completed.
- Remaining limitations explicitly documented.

## 11. Decision gates and change control

A milestone can be:
- **Not started**
- **In progress**
- **Blocked**
- **Passed**
- **Failed**
- **Deferred**

Only mark **Passed** when the exit gate has supporting evidence.

Record material decisions with:
- Decision ID.
- Date.
- Context and problem.
- Options considered.
- Decision and rationale.
- Consequences and risks.
- Evidence references.
- Revisit trigger, if any.

Reopen a decision when new evidence invalidates its assumptions, not merely because a different technology is fashionable.

## 12. Current baseline and immediate next actions

### Repository baseline

At the time this plan was written, the repository has:
- `plugin.json`
- `rules/AGENTS.md`
- `skills/aiforge-foundation/SKILL.md`
- `.gitignore`

The following are not yet implemented or verified:
- MCP server and host connection.
- Runtime selection.
- Project/evidence/claim persistence.
- AF-IR schema and lifecycle.
- Planning and assurance services.
- End-to-end workflow.
- Backup/restore and security acceptance suite.

### Immediate sequence

1. Run strict plugin validation in the target Antigravity environment.
2. Capture Antigravity version, OS, runtime versions, and plugin installation behavior.
3. Build minimal Node and Python MCP feasibility prototypes.
4. Run the same host integration matrix against both.
5. Select and document the runtime based on results.
6. Only then begin M1 contracts and persistent project context.

### Definition of the next completed increment

The next increment is complete only when the selected runtime is connected to a real Antigravity session and a test tool can be invoked successfully, with captured evidence and a documented restart test.

---

## 13. Change history

| Version | Date | Change |
|---|---|---|
| 0.1.0 | 2026-12-06 | Initial milestone-based delivery plan and acceptance gates |
