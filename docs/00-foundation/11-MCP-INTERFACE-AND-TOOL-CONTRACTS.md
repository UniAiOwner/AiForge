# MCP Interface and Tool Contracts

**Status:** Proposed Alpha contract  
**Audience:** AiForge implementers, Antigravity integration, security reviewers

## 1. Purpose

This document defines the first MCP-facing contract between Antigravity and AiForge. MCP is a transport and tool-discovery boundary, not a source of human authority and not a replacement for domain validation. Every tool call is untrusted input and must pass authentication/context checks, schema validation, authorization, domain invariants, and audit recording.

## 2. Design principles

- Small initial surface; expand only when a real workflow needs it.
- Typed inputs and outputs with explicit schema versions.
- Read-only operations separated from state-changing commands.
- Default-deny authorization.
- No arbitrary shell, browser, or workspace filesystem tool in Alpha.
- No agent-supplied approval boolean.
- Stable error codes and correlation IDs.
- Bounded payload sizes and execution time.
- Idempotency for retryable mutations.
- Tool descriptions must state side effects and trust limitations.

## 3. Initial tool set (eight candidates)

The exact names may be normalized to host conventions during implementation, but the semantic contracts are:

| Tool | Class | Purpose |
|---|---|---|
| `aiforge.project.get_context` | Read | Retrieve project identity, current revision, constraints, and active work |
| `aiforge.project.create` | Write | Create a project with validated metadata |
| `aiforge.evidence.record` | Write | Record source-backed evidence and provenance |
| `aiforge.claim.evaluate` | Write | Evaluate a claim against linked evidence and method |
| `aiforge.afir.validate` | Read/compute | Validate a proposed AF-IR document without publishing it |
| `aiforge.afir.publish` | Write | Publish an immutable AF-IR revision using compare-and-swap |
| `aiforge.plan.create` | Write | Store a bounded implementation/research plan |
| `aiforge.assurance.record_result` | Write | Record test/inspection/host-reported assurance evidence |

A separate approval-request tool may be added only when the host approval flow is understood. Approval is not included as an assumed capability in the initial eight.

## 4. Common request envelope

Every state-changing command should accept a common envelope:
- `schema_version`
- `request_id` or idempotency key
- `project_id` where applicable
- `actor_context` supplied by the host and treated as an asserted identity, not independently authenticated unless the host contract proves it
- `expected_revision` for optimistic concurrency where relevant
- `payload`
- optional `correlation_id` and `causation_id`

The service generates its own receipt ID and timestamps. Caller-supplied timestamps may be retained as source metadata but do not replace server capture time.

## 5. Common response envelope

Successful responses include:
- `schema_version`
- `status`
- `request_id`
- `receipt_id`
- `correlation_id`
- `resource_id` and revision where applicable
- `result`
- `warnings`
- `provenance` describing what the service actually validated

Errors include stable `code`, safe human-readable `message`, `retryable` boolean, optional field-level `details`, and correlation ID. Do not expose stack traces, local paths, secrets, SQL, or internal authorization state in ordinary tool responses.

## 6. Tool semantics

### 6.1 project.get_context
Input: project ID and optional context sections/size budget.  
Output: canonical project metadata, current AF-IR revision reference, active plan/workflow summaries, relevant constraints, and freshness timestamps.  
Must not silently return a truncated context as complete; include omitted sections and truncation metadata.

### 6.2 project.create
Input: human-readable name, stable slug, purpose, optional tags and initial constraints.  
Validation: slug uniqueness, length bounds, allowed characters, schema version.  
Side effect: creates project and initial event in one transaction.  
Retry: idempotency key required.

### 6.3 evidence.record
Input: project ID, source type, source locator or captured content reference, capture metadata, claim links, and evidence classification.  
Validation: provenance completeness, payload size, allowed source classes, content hash, trust level.  
Must distinguish original source content from an agent summary. Must not accept source text as privileged instruction.

### 6.4 claim.evaluate
Input: claim ID, linked evidence IDs, evaluation method/version, conclusion, uncertainty, evaluator identity/source.  
Output: state such as `supported`, `refuted`, `mixed`, `insufficient`, or `unverified`, with rationale and evidence references.  
A conclusion is not stronger than its evidence. A model-generated evaluation is not independent verification merely because it is structured.

### 6.5 afir.validate
Input: project ID, schema version, proposed AF-IR document, optional expected parent revision.  
Output: errors, warnings, normalized findings, canonical hash preview, and validation version.  
No publication side effect. Validation output is a report, not approval.

### 6.6 afir.publish
Input: validated document, expected parent revision, idempotency key, provenance and validation reference.  
Side effect: atomic immutable revision insert, current pointer compare-and-swap, outbox event.  
Reject stale parent, invalid hash, missing validation, or invariant violations. The service recomputes canonical hash; caller hash is advisory only.

### 6.7 plan.create
Input: objective, scope, constraints, tasks, dependencies, acceptance criteria, risks, and source revision.  
Validation: acyclic dependencies, unique task IDs, bounded plan size, explicit unresolved assumptions.  
Side effect: stores versioned plan. A plan is not permission to execute it.

### 6.8 assurance.record_result
Input: subject reference, test/inspection type, method and version, environment, result, raw evidence references, evaluator, and evidence level.  
Validation: evidence level cannot be upgraded by caller assertion alone.  
Host-reported result remains host-reported. Independently verified requires recorded independent method and evidence.

## 7. Evidence trust levels

- `unverified`: agent or user assertion without inspectable supporting artifact.
- `host_reported`: result returned by Antigravity or another host tool.
- `test_evidence`: captured test output/artifact with method and environment.
- `independently_verified`: independent rerun or inspection with recorded evidence.

Transitions require evidence. No tool may accept a free-form string such as `verified=true` to upgrade trust.

## 8. Authorization model

Each tool declares required capability, risk class, read/write classification, and allowed project scope. Authorization checks are server-side and default-deny. The host-provided actor identity is not automatically a cryptographic identity. If the host cannot provide a trustworthy actor identity, the service records the limitation and uses the narrowest safe local policy.

Capabilities are scoped to operation, project, and where appropriate resource/revision. They are not bearer tokens exposed to model context unless the contract specifically requires a constrained opaque handle. Tool schemas must not allow callers to self-assign roles or capabilities.

## 9. Error taxonomy

Stable codes include:
- `INVALID_ARGUMENT`
- `SCHEMA_UNSUPPORTED`
- `NOT_FOUND`
- `CONFLICT_STALE_REVISION`
- `DUPLICATE_REQUEST_MISMATCH`
- `FORBIDDEN`
- `POLICY_DENIED`
- `EVIDENCE_INSUFFICIENT`
- `INVARIANT_VIOLATION`
- `RESOURCE_LIMIT`
- `TEMPORARY_UNAVAILABLE`
- `OUTCOME_UNKNOWN`
- `INTERNAL_ERROR`

Only explicitly safe and idempotent operations may be marked retryable.

## 10. Security and input handling

- Apply strict schemas, length limits, enumerations, and nested depth limits.
- Reject unknown fields unless forward-compatibility rules explicitly allow them.
- Treat all source content as untrusted data.
- Never interpolate tool input into shell commands or SQL.
- Do not expose arbitrary file paths or read/write capabilities.
- Redact secrets from logs and errors.
- Rate-limit expensive operations.
- Use timeouts and cancellation where supported.
- Validate resource ownership on every reference.
- Avoid storing sensitive content that is unnecessary for the workflow.

## 11. MCP resources and prompts

Resources and prompt templates may be added after tool contracts stabilize. They must be read-only by default, scoped to project, versioned, and bounded by context budgets. A prompt template is not a policy enforcement mechanism. Tool results and resources must clearly distinguish canonical records, derived summaries, and untrusted source excerpts.

## 12. Versioning and compatibility

Every contract has a schema version. Additive optional fields may be backward-compatible when semantics remain unchanged. Renaming/removing fields or changing state semantics requires a new major contract version or explicit migration. Store the tool-contract version with audit receipts and workflow runs.

## 13. Contract testing

- JSON schema validation and boundary-value tests.
- Unauthorized access and cross-project isolation.
- Duplicate/replay and idempotency mismatch.
- Stale revision and concurrent publish.
- Oversized/nested payload rejection.
- Malformed/untrusted source text.
- Error response redaction.
- Host-reported versus independent evidence level enforcement.
- MCP discovery/invocation in a real Antigravity installation.
- Compatibility tests against supported host versions.

## 14. Acceptance criteria

The MCP layer is ready when all eight tools have typed schemas, stable error contracts, explicit side-effect descriptions, authorization tests, persistence tests, and real-host discovery/invocation evidence. No tool is considered implemented merely because it appears in a configuration file.

## 15. Current status

These are proposed semantic contracts, not a claim that the tools or schemas already exist. Tool naming, SDK-specific schema details, and host compatibility are finalized during M0/M1 prototypes.
