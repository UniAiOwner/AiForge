# Observability, Diagnostics and Operations

**Status:** Proposed operational architecture  
**Scope:** Local plugin service, durable state, workflows, host integration, and support diagnostics.

## 1. Purpose

Observability enables users and maintainers to understand what AiForge did, what it did not do, where a workflow is blocked, and what evidence supports its status. Diagnostics must improve transparency without leaking secrets or sensitive project content.

## 2. Operational principles

- Make important state transitions inspectable.
- Correlate logs, events, workflows, transactions, and host handoffs.
- Distinguish facts, host reports, derived assessments, and assumptions.
- Prefer structured logs over prose-only debugging.
- Redact secrets and minimize personal data.
- Provide actionable errors without exposing internals.
- Treat telemetry as optional and privacy-sensitive.
- Design local-first operation without mandatory external observability services.

## 3. Telemetry model

Three complementary signals:
- **Logs:** discrete events and diagnostic context.
- **Metrics:** aggregate counts, durations, queue depths, and resource use.
- **Traces:** causal path across a workflow, tool call, persistence operation, and host handoff.

Alpha may implement structured logs and basic metrics first. Distributed tracing is deferred until multiple processes or remote services make it valuable.

## 4. Correlation and identifiers

Every MCP request receives a service-generated receipt ID and correlation ID. Workflow runs, stage attempts, transactions, outbox events, artifacts, and host handoffs carry related identifiers. Causation IDs link an event to the command or event that caused it.

Never rely solely on user-supplied IDs for trust. Validate format and scope, and generate identifiers for missing values. Use UUIDv4 initially unless a justified implementation dependency supports another strategy.

## 5. Structured event schema

Candidate fields:
- timestamp and severity
- event name and schema version
- service/module
- correlation, request, workflow, stage, and transaction IDs
- project/resource IDs where safe
- actor/source classification
- outcome and error code
- duration and retry attempt
- host version/integration state when available
- evidence level
- redaction metadata

Do not include secrets, access tokens, full environment dumps, raw sensitive documents, or unnecessary customer data.

## 6. Metrics catalogue

Initial local metrics:
- MCP requests by tool and outcome.
- Tool latency and validation failures.
- Database transaction latency, busy errors, and rollback count.
- Outbox pending count, oldest age, retry count.
- Workflow counts by state and duration.
- Host handoff count and unknown-outcome count.
- AF-IR validation findings by severity.
- Artifact storage bytes, orphan count, integrity failures.
- Backup age and last restore-test status.
- Startup, migration, and recovery duration.

Metrics should use bounded labels. Never label by raw user input, arbitrary path, document text, or secret.

## 7. Health and readiness

Distinguish:
- **Process liveness:** service process responds.
- **Startup readiness:** configuration, migrations, and essential dependencies initialized.
- **Operational readiness:** core persistence and required services available.
- **Degraded:** optional features unavailable but safe core functions continue.
- **Unavailable:** core invariants cannot be upheld.

A successful process start is not proof that the database is healthy or all tools are safe to use. Health output should state the scope checked and timestamp.

## 8. Diagnostics and support bundle

A support bundle may include:
- AiForge/plugin version and host compatibility metadata.
- Runtime and OS versions.
- Schema/migration version.
- Redacted configuration diagnostics.
- Recent structured error summaries.
- Workflow state summaries.
- Database integrity-check result.
- Pending outbox counts.
- Artifact integrity summary.
- Relevant correlation IDs.

The bundle must exclude credentials, tokens, raw private source documents, and unnecessary personal information. User review is required before sharing/exporting. A diagnostic bundle should be size-bounded and reproducible.

## 9. Error reporting

Errors should tell the user:
- What operation failed.
- Whether state may have changed.
- Whether retry is safe.
- What evidence is available.
- What action is needed next.

For an external host timeout, explicitly say outcome unknown and recommend reconciliation. Do not say "failed" if the host may have completed the action. Do not say "success" based on a request being sent.

## 10. Audit trail versus operational logs

Audit records are durable domain records for consequential state changes and decisions. Operational logs are diagnostic and may be rotated. Do not treat ordinary logs as an immutable audit ledger. Audit entries should record actor/source, action, target, before/after revision references, policy result, evidence, and timestamp.

No claim of tamper-proof audit storage is made for a local database controlled by the same user/process. Stronger integrity or remote append-only storage is a future option.

## 11. Privacy and data minimization

Default to local-only diagnostics. Any future telemetry export must be opt-in, documented, purpose-limited, and minimize data. Redaction must occur before logs leave the process. Provide retention controls for operational logs and a separate policy for canonical project records and audit evidence.

## 12. Operational procedures

Document runbooks for:
- Plugin startup failure.
- Database unavailable or busy.
- Migration failure.
- Database integrity failure.
- Outbox backlog/poison event.
- Artifact orphan/missing file.
- Host disconnect or unknown action outcome.
- Backup and restore.
- Disk exhaustion.
- Plugin upgrade/downgrade compatibility.
- Security incident and credential exposure.

Each runbook identifies symptoms, safe diagnostic steps, prohibited actions, recovery procedure, and evidence to preserve.

## 13. Resource limits and graceful degradation

Set measured limits for request size, context composition, artifact size, concurrent workflows, queue depth, and operation duration. Numeric limits are chosen during implementation profiling. When optional research or model access is unavailable, preserve local records and allow safe read-only or offline work. Do not degrade by bypassing authorization, skipping validation, or inventing evidence.

## 14. Startup and shutdown

Startup validates configuration, data paths, schema, and required dependencies before registering tools. Shutdown stops accepting new work, closes active database transactions, persists safe checkpoints, and closes resources. Interrupted external actions remain subject to reconciliation. Avoid logging sensitive command-line arguments or environment values.

## 15. Acceptance criteria

- Requests and workflows are traceable by correlation ID.
- Logs and support bundles redact secrets.
- Health states distinguish liveness from readiness.
- Host unknown outcomes are visible.
- Audit records are separate from ephemeral logs.
- Backup, recovery, and incident runbooks exist.
- Telemetry is local-first and privacy-preserving.
- Degraded modes preserve safety invariants.

## 16. Current status

This document defines intended operations and diagnostics. It does not assert that metrics, support-bundle export, runbooks, or health endpoints are implemented.
