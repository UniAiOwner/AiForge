# Transaction Integrity and Reliability Architecture

**Status:** Proposed foundation architecture  
**Scope:** AiForge local application state, durable records, artifact metadata, workflows, and host-reported execution evidence  
**Normative language:** MUST, MUST NOT, SHOULD, MAY express requirement strength.

## 1. Purpose

This document defines how AiForge preserves correctness when operations fail, overlap, are retried, or cross storage and execution boundaries. Reliability is not equivalent to uptime: AiForge must avoid silently corrupting project state, publishing partial architecture revisions, fabricating execution outcomes, or losing the provenance of evidence.

The architecture applies to AiForge-owned state. Antigravity's native terminal, browser, editor, model, and other host actions execute outside AiForge's database transaction boundary. AiForge records plans before execution where appropriate and records host-reported outcomes afterward; it cannot make an external host action atomic with a SQLite transaction.

## 2. Reliability principles

1. Preserve invariants before maximizing availability.
2. Make state transitions explicit and validated.
3. Keep database transactions short and local.
4. Never hold a write transaction open while waiting for Antigravity, a model, a human, or a network service.
5. Use idempotency where retries are possible.
6. Treat delivery as at-least-once unless a stronger guarantee is demonstrated.
7. Make uncertain outcomes visible; never convert uncertainty into success.
8. Keep canonical state authoritative and projections rebuildable.
9. Prefer recoverable partial progress over opaque all-or-nothing long-running workflows.
10. Record enough provenance to reconstruct what happened.

## 3. Transactional boundaries and aggregates

The initial persistence model uses SQLite as the transactional authority for AiForge-owned metadata and canonical documents. Aggregate boundaries are chosen around invariants, not UI screens.

| Aggregate | Transactional responsibility |
|---|---|
| Project | Stable identity, lifecycle, settings, current context revision |
| Evidence record | Immutable source, capture metadata, trust level, content hash |
| Claim | Claim state, supporting/refuting evidence links, evaluation status |
| AF-IR revision | Immutable canonical document, schema version, hash, parent revision |
| Architecture model | Validated graph revision and references to AF-IR |
| Plan | Versioned objectives, tasks, dependencies, acceptance criteria |
| Governance record | Policy decision, approval request, external confirmation reference |
| Workflow run | State, checkpoint, correlation identifiers, outcome classification |
| Outbox event | Durable event intent committed with the state change |
| Artifact metadata | Content hash, size, media type, logical path, lifecycle |

A single operation may update multiple rows when those rows jointly enforce one invariant. Cross-aggregate orchestration should use explicit workflow transitions rather than broad transactions.

## 4. Core invariants

- A published AF-IR revision is immutable.
- The AF-IR document, its hash, revision metadata, and publication pointer update atomically.
- A current-revision pointer MUST reference an existing published revision.
- Evidence identity and provenance cannot be silently overwritten.
- A claim cannot be marked supported solely because an agent asserted it; its evaluation must reference evidence and method.
- An approval state cannot become human-approved based only on an agent-supplied boolean.
- An outbox event describing a committed state change is inserted in the same database transaction as that change.
- A workflow transition must be legal from its current state.
- A stale writer must not silently overwrite a newer revision.
- A host action with unknown outcome remains unknown until reconciled.

## 5. SQLite transaction policy

The first implementation is a local SQLite database stored under `${PLUGIN_DATA}`. The database must not be placed in a network filesystem or the read-only plugin installation directory.

Baseline configuration to validate in the runtime prototype:
- WAL journal mode for local concurrent readers and serialized writers.
- `synchronous=FULL` where durability is more important than write throughput.
- A bounded busy timeout.
- Foreign-key enforcement enabled on every connection.
- Short transactions and bounded batch sizes.
- Explicit schema migrations with version tracking.
- Parameterized SQL only.

A single-writer discipline is preferred. SQLite serializes writes; application-level queues or a narrow write service should prevent uncontrolled contention. Reads should not hold snapshots open unnecessarily. WAL files and checkpoint behavior must be included in backup and recovery tests.

The exact connection pool, timeout, and checkpoint settings remain implementation decisions to be validated under realistic load. No performance target is claimed yet.

## 6. Atomic AF-IR publication

AF-IR is the canonical, versioned system specification. Publication MUST occur as one database transaction:

1. Validate the submitted document against the declared schema version.
2. Validate project identity, parent revision, required sections, references, and invariants.
3. Canonicalize the representation using a documented deterministic serialization profile.
4. Calculate the content hash over the canonical bytes.
5. Insert a new immutable revision row and canonical document.
6. Insert associated validation metadata and provenance references.
7. Compare-and-swap the project's current revision from the expected parent to the new revision.
8. Insert an outbox event.
9. Commit.

If any step fails, none of the publication state changes become visible. The current revision pointer is not updated separately. A stale parent revision produces a conflict requiring rebase/review, not last-write-wins behavior.

The canonical JSON document and its hash are stored together in SQLite. Filesystem exports, graph indexes, and search indexes are derived artifacts and can be rebuilt. Cross-storage atomicity is not assumed.

## 7. Idempotency and duplicate handling

Every retryable application command SHOULD carry an idempotency key scoped to actor, operation, and project. The database stores the key, request fingerprint, resulting resource, and terminal outcome.

- Same key and same request fingerprint: return the original outcome.
- Same key and different fingerprint: reject as an idempotency conflict.
- New key: process normally.
- Expired idempotency records: retention policy must be explicit and must not undermine the maximum retry window.

Do not use a key as proof of authorization. Idempotency prevents duplicate effects; authorization is evaluated independently.

For host actions, AiForge may record an intended operation identifier, but it cannot guarantee that Antigravity or an external system honors it. Never blindly retry a non-idempotent host action after a timeout.

## 8. Transactional outbox and event delivery

When a state transition must notify another AiForge component, insert an outbox record in the same transaction. A dispatcher later claims pending records, delivers them, and marks delivery attempts.

Delivery semantics are **at-least-once**. Consumers MUST be idempotent and deduplicate by stable event ID. The design does not claim exactly-once delivery. Events include schema version, aggregate identity/revision, correlation ID, causation ID, creation time, and payload hash. Large sensitive content should not be copied into event payloads; events carry references.

A crash after delivery but before marking an event delivered can cause redelivery. This is expected and must be tested. Poison events move to a visible dead-letter state with diagnostic context; they are not silently discarded.

## 9. Filesystem artifacts and dual-write safety

Database rows and filesystem writes cannot be committed in one ordinary SQLite transaction. Artifact storage therefore uses a staged protocol:

1. Validate logical path and size limits.
2. Write to a unique staging file beneath the controlled artifact root.
3. Flush and close the file; compute and verify its content hash.
4. Move it to a content-addressed final location using an atomic rename on the same filesystem.
5. Commit metadata referencing the final hash and path.
6. Reconcile orphaned staged/final files after crashes.

If metadata commit fails after the rename, the file is an orphan and can be garbage-collected after a safety interval. If a crash occurs before rename, the staging file can be removed or resumed according to its manifest. Symlinks, path traversal, and paths escaping the artifact root must be rejected. The original source artifact is never overwritten in place.

## 10. Long-running workflows and external actions

Research, design, build, test, and host execution may take seconds or hours. They are not database transactions. A workflow run is a durable state machine with explicit checkpoints.

Workflow-run lifecycle is defined canonically in Document 13, section 5. This document does not define a second run-state vocabulary. Host-operation outcomes (including `outcome_unknown` and `reconciliation_required`) are tracked as child handoff/operation records and mapped to workflow-run transitions by that contract.

Before asking Antigravity to perform a consequential operation, persist the exact plan revision, applicable policy evaluation, constraints, and any verified external decision reference. A plan or policy pass is not human approval or host permission. If trusted confirmation is unavailable, retain `approval_required` or `pending_external_confirmation`. After the host returns, record the host-reported result as such. A timeout or lost response does not prove the action failed; the workflow becomes `outcome_unknown`. Reconciliation requires fresh inspection or an explicit host result. Do not automatically repeat the action.

Compensation is appropriate only when a safe, defined inverse exists. It is not a universal rollback mechanism. Use saga-style compensation only for workflows with documented compensating actions and human approval where risk requires it.

## 11. Failure taxonomy and retry policy

| Failure class | Default handling |
|---|---|
| Validation / schema | Permanent until input changes; no retry |
| Authorization / policy denial | Stop; require changed authority or request |
| Revision conflict | Reload, reconcile, and re-plan |
| Transient local contention | Bounded retry with backoff |
| Temporary external service failure | Retry only if operation is known idempotent |
| Permanent external failure | Record and stop |
| Database corruption | Stop writes, preserve files, enter recovery procedure |
| Host timeout / lost response | Mark outcome unknown; inspect before any retry |
| Unknown exception | Fail visibly, preserve diagnostics, avoid unsafe retry |

Retries must be bounded, jittered where appropriate, and observable. Never retry arbitrary shell commands, purchases, deployments, destructive file operations, or other non-idempotent host actions merely because a response was not received.

## 12. Concurrency and revision control

Use optimistic concurrency for mutable aggregates: every update includes the expected revision/version. A zero-row compare-and-swap update is a conflict. Enforce uniqueness and referential integrity in the database, not only in application code.

Concurrent updates to one project should be serialized at the aggregate boundary. Independent projects may progress concurrently within SQLite's write constraints. Long-running model or host operations operate on a captured revision; before committing results, verify that their assumptions remain current.

## 13. Recovery and crash consistency

On startup:
- Validate schema version and database accessibility.
- Detect incomplete workflow states and mark them for resume or reconciliation.
- Inspect pending outbox events.
- Reconcile staging files, orphan artifacts, and missing metadata.
- Verify AF-IR hashes when loading or during scheduled integrity checks.
- Preserve corruption diagnostics and avoid destructive automatic repair.

Backups must use SQLite's Online Backup API or another consistent snapshot mechanism. A plain copy of an actively written database is not assumed safe. Backup integrity must be tested by restore into an isolated location. WAL, SHM, and artifact references must be handled consistently.

Recovery must never invent missing evidence or silently mark interrupted operations complete.

## 14. Observability and reliability measures

Every command/workflow carries a correlation ID. Database transactions, outbox events, artifact writes, and host execution reports should carry related identifiers. Logs must avoid secrets and unnecessary personal data.

Candidate measures:
- Transaction commit/rollback counts and duration.
- Busy/locked errors.
- Revision conflict rate.
- Outbox age, retries, and dead-letter count.
- Orphan/missing artifact count.
- Workflow recovery and unknown-outcome count.
- Backup age and restore-test result.
- Integrity-check failures.

Service-level objectives and numeric thresholds are deliberately deferred until the prototype is measured.

## 15. Verification strategy

Tests MUST include:
- Failure injection at every AF-IR publication step.
- Concurrent compare-and-swap updates.
- Duplicate command and idempotency-key replay.
- Outbox crash between delivery and acknowledgement.
- Artifact crash before and after rename and before metadata commit.
- Process termination during active workflows.
- SQLite busy/locked behavior.
- Backup and restore under representative write activity.
- Corrupt hash and missing artifact detection.
- Host timeout resulting in `outcome_unknown`.
- Proof that no database transaction remains open while waiting for host/user/model activity.

## 16. Acceptance criteria

This architecture is ready for implementation when:
1. Transaction boundaries and aggregate invariants are represented in tests.
2. AF-IR publication is atomic and immutable.
3. Stale writes fail safely.
4. Outbox delivery is at-least-once and consumers are idempotent.
5. Artifact dual-write recovery is tested.
6. Host timeouts cannot be misreported as success or safe-to-retry failure.
7. Backup restore is demonstrated.
8. Corruption and recovery behavior is documented and tested.

## 17. Open decisions

- Exact SQLite driver and connection-management strategy.
- Serialization and hash profile for canonical AF-IR.
- Idempotency retention period.
- Outbox polling/dispatch cadence.
- Artifact size and quota limits.
- Backup cadence and retention.
- Numeric reliability targets after baseline measurement.

## 18. Current implementation status

This document is an architectural specification. It does not assert that transaction handling, outbox dispatch, recovery, backup, or host reconciliation have been implemented. Each capability becomes implemented only after code, tests, and independent verification evidence exist.
