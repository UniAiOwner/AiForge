# AiForge Data Architecture and Persistence Strategy

- **Document ID:** AIF-DOC-006
- **Status:** Proposed architecture baseline
- **Version:** 0.1.0
- **Scope:** Alpha data ownership, persistence, transactions, migrations, durability, backup and recovery
- **Depends on:** Product Vision, Development Plan, Product Constitution, System Architecture, Domain Model and Core Contracts

> Antigravity Executes. AiForge Engineers. Human Decides.

## 1. Purpose and status

This document defines how AiForge data is classified, owned, stored, validated, revised, backed up and recovered. It establishes the Alpha persistence baseline and the controls required to protect canonical engineering records.

This is a proposed design. It does not assert that a database, schema, migration system, backup process or recovery workflow has already been implemented.

## 2. Data architecture principles

1. **Explicit ownership:** every persisted record has one owning domain.
2. **Singular canonical truth:** each important record has one authoritative persisted representation.
3. **Immutable history:** published revisions and historical decisions are append-only.
4. **Atomic state transitions:** integrity-critical changes commit in one transaction.
5. **Rebuildable projections:** indexes and projections are never the only copy of important information.
6. **Provenance:** data origin, capture context and transformations remain traceable.
7. **Local-first Alpha:** operational state resides in the plugin's writable data area.
8. **No assumed cross-store transactions:** database and filesystem operations are not atomically coordinated by assumption.
9. **Tested recovery:** backup creation alone is not proof of recoverability.
10. **Data minimization:** collect and retain only what the product needs.
11. **Versioned evolution:** schemas, migrations and canonical formats have explicit versions.
12. **Failure transparency:** failed writes, migrations, backups and restores are never reported as success.

## 3. Data classes and lifecycle

| Data class | Examples | Mutability | Primary handling |
|---|---|---|---|
| Identity and project metadata | Projects, actor references, project settings | Mutable under explicit rules | Transactional database records |
| Canonical engineering data | AF-IR revisions, published architecture documents | Immutable after publication | Canonical JSON and hash in SQLite |
| Working data | Draft plans, temporary workflow state | Mutable | Database or bounded transient state |
| Evidence and provenance | Sources, evidence items, claim evaluations | Append-oriented | Database references and captured artifacts |
| Governance records | Policy decisions, approval requests, decisions | Append-only history with explicit transitions | Database |
| Assurance records | Verification plans/runs, evaluation outcomes | Append-oriented | Database and linked evidence |
| Artifact bytes | Reports, logs, test outputs, imported files | Immutable after capture where practical | Controlled artifact store |
| Derived data | Search indexes, graph projections, summaries | Rebuildable | Database projections/cache |
| Operational data | Logs, diagnostics, temporary files | Retention-bounded | Dedicated log/temp areas |
| Secrets | Credentials, tokens, private keys | Rotatable, short-lived where possible | Host credential facilities or dedicated secret store |

Data classification and retention must be refined before storing sensitive content. AiForge must not claim encryption at rest unless storage and key management are implemented and verified.

## 4. Storage topology

### 4.1 Alpha baseline

```text
Antigravity Plugin
       |
       v
Local AiForge Service
       |
       +---------------------------+
       |                           |
       v                           v
+----------------------+   +----------------------+
| SQLite database     |   | Controlled artifact  |
|                      |   | directory            |
| Projects             |   | Captured reports     |
| Evidence / claims    |   | Test outputs         |
| AF-IR / revisions    |   | Research snapshots   |
| Plans / tasks        |   | Other bounded files  |
| Governance           |   |                      |
| Assurance            |   | Metadata in SQLite   |
| Migrations / outbox  |   |                      |
+----------------------+   +----------------------+
       |
       v
+----------------------+
| Derived projections  |
| Search / graph /      |
| summaries             |
+----------------------+

All mutable runtime state resides beneath the plugin data directory.
The installed plugin root is treated as read-only.
```

### 4.2 Proposed data directory layout

```text
PLUGIN_DATA/
├── db/
│   ├── aiforge.sqlite
│   └── migrations/
├── artifacts/
│   └── <project-id>/<artifact-id>
├── backups/
│   ├── manifests/
│   └── snapshots/
├── logs/
├── temp/
└── runtime/
    └── service-state/
```

Rules:
- Resolve the host-provided writable data root once during startup and validate it.
- Do not silently fall back to the plugin installation directory.
- Do not store secrets here unless a separately reviewed secret-storage design requires it.
- Apply restrictive filesystem permissions where supported.
- Clean temporary files without deleting active artifacts or backups.
- Do not place the live database on a network filesystem or cloud-synced folder unless locking and durability are explicitly validated.

## 5. Database technology and operating mode

SQLite is the proposed Alpha relational store. It supports local transactional persistence without requiring a separate database server. The choice remains subject to M0/M1 validation on supported Antigravity environments.

Domain contracts must not depend directly on SQLite-specific behavior. Persistence adapters isolate database access.

### 5.1 Connection discipline

- Manage connection lifecycle explicitly.
- Enable and verify foreign-key enforcement on every connection.
- Use parameterized SQL.
- Keep write transactions short.
- Never hold a transaction open while waiting for a model, network, filesystem, host action or human decision.
- Serialize writes through a clear single-writer discipline initially.
- Use a bounded busy timeout and explicit lock-contention handling.
- Use optimistic concurrency for mutable aggregates and revision pointers.
- Never retry a non-idempotent write blindly.

### 5.2 Initial SQLite settings to validate

| Setting | Initial posture | Reason / qualification |
|---|---|---|
| Journal mode | WAL | Local concurrent readers and a writer; validate deployment behavior |
| Synchronous | FULL | Conservative durability baseline; benchmark before relaxing |
| Foreign keys | ON per connection | Enforce relational integrity |
| Busy timeout | Bounded/configurable | Handle transient contention without indefinite waits |
| Cache/temp settings | Defaults initially | Tune only with measured workload |
| Checkpoint policy | Explicitly monitored | Prevent unbounded WAL growth |

These settings must be applied and verified by runtime tests. WAL is a same-host concurrency mechanism, not distributed coordination. Do not assume it is safe on network filesystems.

## 6. Logical schema and ownership

The initial schema follows the ownership boundaries in Document 05. It is a candidate mapping, not a requirement to create every table immediately.

| Table family | Owner | Key integrity requirement |
|---|---|---|
| projects | Projects | Stable identity and lifecycle |
| sources | Evidence | Provenance and source identity |
| evidence_items | Evidence | Trust level backed by provenance |
| claims | Evidence | Evaluation traceability |
| claim_evidence_links | Evidence | Supporting/contradicting relationships |
| afir_documents | Architecture | Stable logical document identity |
| afir_revisions | Architecture | Immutable canonical revision and hash |
| afir_validation_reports | Architecture | Bound to exact revision/hash |
| plans | Planning | Project scope and plan lifecycle |
| plan_tasks | Planning | Task ownership and lifecycle |
| task_dependencies | Planning | Valid acyclic dependency graph |
| policy_decisions | Governance | Policy version, actor, scope and outcome |
| approval_requests | Governance | Exact subject and pending/confirmed distinction |
| decision_records | Governance | Trusted decision provenance |
| verification_plans | Assurance | Exact target and acceptance method |
| verification_runs | Assurance | Captured result and environment |
| assurance_evaluations | Assurance | Bound to target and evidence |
| artifact_metadata | Artifact adapter | Hash, size, storage identity and provenance |
| schema_migrations | Persistence adapter | Ordered migration history |
| outbox_events | Application boundary | Durable event publication where required |

### 6.1 Relational integrity

- Use primary keys for stable identity.
- Use foreign keys for same-database relationships.
- Use unique constraints for scoped natural keys where justified.
- Add indexes for demonstrated query patterns and foreign-key lookup paths.
- Use CHECK constraints for stable invariants where appropriate.
- Validate complex domain invariants in domain/application services and tests.
- Avoid duplicated canonical fields without a consistency rule.
- Avoid a universal key-value/entity table that erases domain ownership.

### 6.2 JSON columns

JSON is appropriate for versioned documents such as canonical AF-IR content and bounded extension payloads. It is not a substitute for relational columns where fields require joins, uniqueness, filtering, authorization checks or referential integrity.

Every persisted JSON document must have:
- A schema version.
- Validation before persistence.
- A declared canonicalization algorithm if hashed.
- Size and nesting limits.
- Safe handling for unsupported versions.
- Explicit columns or rebuildable projections for query-critical fields.

## 7. Transaction architecture

A transaction represents one domain-level state transition, not an entire user workflow.

Examples:
- Create a project and its initial metadata.
- Record an evidence item and source link.
- Publish an AF-IR revision and update its current pointer.
- Change a task state after validating dependencies.
- Record a policy decision.
- Store an outbox event with a domain change when durable downstream delivery is required.

Never hold a database transaction open while Antigravity runs a terminal/browser action, a model/provider call is pending, human approval is awaited, an artifact transfer is in progress, or a long-running experiment executes.

### 7.1 AF-IR publication transaction

Canonical AF-IR JSON, content hash, revision identity, parent reference, validation reference and current-revision pointer must remain consistent.

1. Validate the incoming document outside the write transaction where possible.
2. Canonicalize using the declared algorithm.
3. Compute the content hash.
4. Begin a write transaction.
5. Check project/document ownership and expected current revision.
6. Revalidate transaction-sensitive references and concurrency conditions.
7. Insert the immutable revision and validation linkage.
8. Update the current pointer using compare-and-swap semantics.
9. Commit.
10. Return success only after commit confirmation.

If any integrity check fails, roll back. Never report publication if revision and pointer state are inconsistent.

### 7.2 Database and filesystem boundary

SQLite transactions do not include arbitrary filesystem operations. Do not design as if a database transaction and artifact write are one atomic operation.

For artifact capture:
1. Write to a uniquely named temporary file under the controlled artifact root.
2. Enforce path and size constraints.
3. Flush and close the file; use durable flush semantics where required by the platform.
4. Compute and verify the content hash.
5. Rename/move into its final immutable location where atomic rename is supported.
6. Commit artifact metadata in SQLite.
7. If metadata commit fails, retain enough information for safe orphan reconciliation.
8. If file finalization fails, do not create metadata claiming the artifact exists.

Reconciliation must detect orphan files and metadata pointing to missing files. Ambiguous data must not be deleted automatically.

## 8. Concurrency and consistency

### 8.1 Alpha model

Start with one local service instance as the normal writer, multiple short-lived/read connections as appropriate, serialized writes, explicit busy handling, optimistic concurrency, and immutable published revisions.

Multiple service instances sharing one local database are not an Alpha requirement. If later supported, test process locking, WAL behavior, migrations and recovery under that exact deployment.

### 8.2 Optimistic concurrency

Mutable records carry a version or revision counter. Updates specify the expected current version.

On mismatch:
- Reject with an explicit conflict result.
- Return the current version/reference where safe.
- Require reload, reconciliation and resubmission.
- Never silently overwrite newer state.

### 8.3 Idempotency

For retryable create or transition operations:
- Accept a scoped idempotency key where duplicate effects are possible.
- Persist the key and resulting record identity in the same transaction.
- Define key scope, expiry and collision behavior.
- Return the original result for a valid duplicate.
- Reject reuse with materially different arguments.

Idempotency does not replace authorization or validation.

## 9. Schema migration strategy

### 9.1 Rules

- Every schema change is a numbered, ordered migration.
- Applied migrations are immutable.
- Each migration has a stable identifier and checksum.
- Migrations execute transactionally where supported.
- The service checks schema compatibility at startup.
- Unknown future versions cause safe startup failure or an explicitly designed read-only mode; never attempt an improvised downgrade.
- Destructive changes require a backup, documented migration logic and restore validation.
- Migration code is tested against a fresh database and representative prior-version databases.

### 9.2 Startup flow

```text
Service startup
     |
     v
Resolve and validate writable data root
     |
     v
Open database safely
     |
     v
Check runtime / SQLite compatibility
     |
     v
Read schema_migrations
     |
     v
Compare expected and applied versions
     |
     +---- incompatible / unknown ----> Stop safely with diagnostics
     |
     v
Create pre-migration backup when required
     |
     v
Apply pending migrations in order
     |
     v
Run integrity and schema checks
     |
     v
Start application services
```

Do not perform undocumented network calls or dependency downloads as side effects of database migration.

### 9.3 Migration failure

Prefer a forward-fix migration over automatic rollback of a migration that may have transformed user data. A failed migration must leave the database in a known state, with diagnostics and a tested recovery path.

## 10. Backup architecture

### 10.1 Backup objectives

A backup policy must define:
- Included database and artifact data.
- Consistency guarantees.
- Trigger/cadence.
- Retention.
- Storage location and separation from the live database.
- Integrity verification.
- Restore procedure and expected recovery time.
- Recovery-point objective and acceptable data loss.

Cadence and retention remain open product decisions; do not invent guarantees before requirements are agreed.

### 10.2 SQLite snapshot

Use SQLite's Online Backup API or another documented consistent snapshot mechanism. Do not assume copying only the main database file while WAL is active produces a complete backup.

A backup set should include:
- Database snapshot.
- Manifest with schema version, timestamp and snapshot identity.
- Hashes for backup files.
- Artifact manifest and required artifact bytes or explicit external references.
- Application/plugin compatibility metadata.
- Backup result and verification status.

### 10.3 Verification

1. Confirm snapshot completion.
2. Verify expected files and sizes.
3. Verify recorded hashes.
4. Open the backup in an isolated validation context.
5. Run SQLite integrity checks on the backup.
6. Confirm schema version and critical record references.
7. Periodically restore into an isolated test location.
8. Record restore outcome as evidence.

A successful backup command is not proof that a full application restore works.

## 11. Recovery and corruption handling

| Failure | Required response |
|---|---|
| Process crash during transaction | Use SQLite transaction recovery and validate on restart |
| Disk full during write | Fail visibly; do not report success |
| Database busy/locked | Bounded retry only for safe operations; surface persistent contention |
| Migration failure | Stop safely and preserve recoverable state |
| Missing artifact | Mark unavailable; do not fabricate bytes |
| Orphan artifact | Reconcile/quarantine under explicit policy |
| Hash mismatch | Treat as integrity failure and preserve evidence |
| Database corruption | Stop writes, preserve original files, diagnose and restore from verified backup |
| Backup corruption | Reject and use another verified recovery point |
| Unsupported schema | Refuse unsafe writes and require compatible version/migration |

If corruption is suspected:
- Stop normal writes.
- Preserve the original database and relevant WAL/SHM files where safe.
- Capture safe diagnostics.
- Run integrity checks against a copy where possible.
- Do not repeatedly run destructive repair attempts on the only copy.
- Identify the latest verified backup.
- Restore to a separate location first.
- Validate schema, hashes, references and artifact availability.
- Switch to restored data only after explicit validation.
- Record recovery actions and data-loss limitations.

Recovery tooling must be selected and tested before operational use. Never promise zero data loss without a proven recovery-point objective.

## 12. Retention, deletion and archival

Retention policies must distinguish mutable operational state, immutable published revisions, evidence/provenance, governance history, assurance records, artifacts, logs and temporary files.

Rules:
1. Do not cascade-delete immutable evidence or decision history merely because a project is archived.
2. Prefer explicit archival/tombstone states over silent destructive deletion.
3. Define legal, privacy and user deletion requirements before finalizing retention.
4. Minimize sensitive information at capture time.
5. Redact secrets from logs and evidence payloads.
6. Give temporary files bounded cleanup rules.
7. Consider references, retention class and backup policy before artifact deletion.
8. Make destructive purge authorized, auditable and tested.

No final retention duration is defined here; it requires product, privacy and operational decisions.

## 13. Data integrity controls

The implementation must provide:
- Foreign-key enforcement.
- Unique and CHECK constraints where appropriate.
- Hash verification for immutable content.
- Schema validation for canonical JSON.
- Referential integrity checks across domain contexts.
- Revision compare-and-swap.
- Migration checksums.
- Artifact path confinement.
- Backup manifest and hash validation.
- Startup and periodic health diagnostics.
- Tests for crash, disk-full, concurrency and corruption scenarios proportionate to release risk.

Database integrity checks complement, but do not replace, application-level domain invariants.

## 14. Performance and growth

Alpha optimizes for correctness and operational simplicity before throughput.

Measure database and artifact growth, read/write latency, lock contention, WAL size/checkpoint duration, migration duration, backup/restore duration and index rebuild time.

Potential later changes include measured indexes, rebuildable FTS/search projections, isolated compute workers, remote persistence for multi-device/team use and object storage for large artifacts. Split services only when scaling or isolation evidence justifies it.

Do not add a distributed database, broker or cache tier solely for hypothetical future scale.

## 15. Security and privacy

- Keep database and artifact paths beneath the configured data root.
- Use restrictive OS permissions where supported.
- Do not assume plugin data is encrypted.
- Do not store credentials or access tokens in ordinary tables.
- Do not log secrets or unnecessary personal content.
- Validate imported database and artifact content before use.
- Treat external documents and metadata as untrusted input.
- Use parameterized SQL.
- Do not expose arbitrary SQL tools to model-driven workflows.
- Protect backup files comparably to live data.
- Document what data is sent to external model/research providers; do not imply local-only processing if external services are used.

## 16. Observability

Record safe structured events for database lifecycle and compatibility, migration start/completion/failure, transaction conflict/failure categories, AF-IR publication outcome, artifact capture/hash verification, backup/restore lifecycle, integrity-check results and recovery-mode transitions.

Include correlation IDs and relevant record IDs where useful. Avoid logging full canonical documents, secrets or raw user content by default.

## 17. Testing strategy

### Unit tests
- Domain invariants.
- Canonical serialization and hash test vectors.
- Schema validation.
- Migration ordering/checksum logic.
- Idempotency and optimistic concurrency.

### Integration tests
- Foreign-key enforcement.
- Transaction rollback.
- AF-IR publication atomicity.
- Artifact metadata/file reconciliation.
- Migration from every supported prior schema.
- Consistent backup and integrity validation.
- Restore into an isolated data directory.

### Failure-injection tests
- Process termination around transaction boundaries.
- Disk-full/write-failure simulation.
- Database lock contention.
- Interrupted migration.
- Missing or altered artifact.
- Backup interruption.
- Corrupt backup rejection.
- Concurrent AF-IR publication attempts.

For each test, retain test identity/version, code commit, runtime/platform, schema version, command or run reference, captured result, limitations and independence level.

## 18. Open decisions

| ID | Decision | Current position | Closure evidence |
|---|---|---|---|
| DATA-001 | SQLite runtime/library selection | Open pending M0 runtime decision | Host compatibility and durability tests |
| DATA-002 | Exact data-root sublayout | Writable plugin data root required; sublayout proposed | Host integration test |
| DATA-003 | Canonical JSON algorithm | Open | Standard selection and test vectors |
| DATA-004 | Artifact write/rename strategy | Temp-write then finalize proposed | Cross-platform failure tests |
| DATA-005 | Backup cadence and retention | Open | User requirements and storage constraints |
| DATA-006 | Encryption at rest | Not claimed; open | Threat model, key management and implementation evidence |
| DATA-007 | Multi-process writers | Not an Alpha requirement | Product need and concurrency tests |
| DATA-008 | Remote/team persistence | Deferred | Multi-device collaboration requirements |
| DATA-009 | Sensitive-data retention/deletion | Open | Privacy and product policy |
| DATA-010 | Transactional outbox | Deferred until durable event delivery is required | End-to-end event use case |

Material decisions must be captured in ADRs and reflected in implementation tests.

## 19. Alpha implementation sequence

1. Validate the plugin's writable data directory on the real host.
2. Complete M0 runtime comparison and select the service runtime.
3. Create database connection lifecycle and startup compatibility checks.
4. Add migration infrastructure and a minimal schema.
5. Implement Project create/get as the first persisted vertical slice.
6. Add Evidence and Source persistence with provenance.
7. Define AF-IR schema version 1 and canonicalization test vectors.
8. Implement immutable AF-IR publication with atomic revision/hash/pointer transaction.
9. Add artifact capture only with path confinement and hash verification.
10. Implement consistent backup and isolated restore tests.
11. Add recovery diagnostics and failure-injection tests.
12. Expand schema only as required by subsequent workflows.

Do not build every candidate table before the first end-to-end workflow demonstrates the need.

## 20. Acceptance criteria

The data architecture is ready to guide Alpha implementation when:
- Canonical and derived data are clearly distinguished.
- Every persisted record has a domain owner.
- The writable data root is validated and never falls back to the read-only plugin root.
- SQLite settings are applied and verified on supported platforms.
- Transactions protect integrity-critical state transitions.
- AF-IR canonical content and hash are committed atomically.
- Concurrent revision updates cannot silently overwrite one another.
- Migrations are versioned, checksummed and tested.
- Backup snapshots are consistent and independently validated.
- A full restore has been demonstrated in an isolated environment.
- Artifact/database consistency failures are detectable and recoverable.
- Retention and sensitive-data assumptions are explicit.
- Failure modes are tested and success is never reported before durable commit.

## 21. Current implementation status

This document specifies a proposed data and persistence strategy. It does not mean SQLite, migrations, backup, restore, artifact storage, corruption recovery or the listed tests currently exist in the repository.

Update implementation status only when code, test outputs and relevant verification evidence are available.

---

**End of document.**
