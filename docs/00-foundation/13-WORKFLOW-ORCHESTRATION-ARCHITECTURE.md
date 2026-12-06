# Workflow Orchestration Architecture

**Status:** Proposed Alpha workflow model  
**Design constraint:** Orchestrate durable state and decisions; Antigravity remains the execution agent.

## 1. Purpose

AiForge workflows convert an open-ended engineering objective into traceable stages, explicit artifacts, decisions, and verification evidence. They coordinate AiForge services and Antigravity handoffs without creating a competing autonomous agent or a premature generic workflow platform.

## 2. Orchestration principles

- Start with one explicit end-to-end vertical slice.
- Persist meaningful state transitions and checkpoints.
- Keep model/host calls outside database transactions.
- Separate planning, authorization, execution, and verification.
- Make human decision points explicit.
- Support pause, resume, cancellation, and reconciliation.
- Use typed artifacts between stages.
- Do not infer success from a stage being invoked.
- Avoid hidden loops and unbounded agent delegation.

## 3. Workflow definition

A workflow definition is versioned and contains:
- Identity, purpose, version, owner.
- Trigger and input contract.
- Preconditions and required project context.
- Ordered stages and allowed transitions.
- Stage input/output artifact types.
- Required skills and role profiles.
- Risk classification and approval checkpoints.
- Retry and timeout policy.
- Compensation/reconciliation rules where applicable.
- Completion and failure criteria.

A workflow run captures the exact definition version, input snapshot/reference, project revision, correlation ID, timestamps, stage attempts, outputs, evidence, and terminal state.

## 4. First vertical slice: objective to verified architecture plan

The first workflow should prove the complete AiForge value without arbitrary code execution:

1. **Intake:** capture objective, intended users, context, and success criteria.
2. **Clarification:** identify ambiguity, missing constraints, and assumptions.
3. **Research plan:** formulate questions and source requirements.
4. **Evidence capture:** Antigravity researches using its available tools; AiForge records source references and trust labels.
5. **Requirements synthesis:** separate requirements, constraints, assumptions, and non-goals.
6. **Architecture proposal:** create component model, boundaries, interfaces, and trade-offs.
7. **AF-IR validation:** validate structure, references, consistency, and invariants.
8. **Risk review:** assess security, reliability, privacy, and operational risks.
9. **Human decision:** present unresolved trade-offs and approval-required items. No synthetic approval.
10. **Plan generation:** produce bounded implementation tasks and acceptance criteria.
11. **Handoff:** Antigravity may execute authorized implementation work outside AiForge's transaction boundary.
12. **Evidence review:** record host reports, tests, and independent inspections at their proper trust levels.
13. **Completion assessment:** mark complete only when the defined criteria are supported.

The initial workflow may stop after the architecture plan. Code implementation is a later stage gated by M0 host verification and governance design.

## 5. Workflow state machine

Canonical workflow-run states:
`draft → validated → ready → active → waiting_for_host → waiting_for_human → evaluating → completed`

Exceptional run states:
`blocked`, `failed`, `cancelled`, and `superseded`. `outcome_unknown` and `reconciliation_required` describe a host-operation/handoff record; the workflow run enters or remains in `waiting_for_host` or `blocked` as appropriate until reconciliation determines the next legal transition. They are not substitutes for the run lifecycle.

Stage-attempt states are separate: `pending`, `running`, `waiting`, `succeeded`, `failed`, `skipped`, and `cancelled`. A completed stage attempt is immutable; a rerun creates a new attempt. A host-operation record has its own lifecycle: `pending`, `dispatched`, `running`, `reported_success`, `reported_failure`, `outcome_unknown`, `reconciliation_required`, and `reconciled`. A host report is not independent verification.

All transitions are validated centrally. This is the canonical lifecycle contract for Document 09 and all workflow implementations. Exact transition guards and terminal-state rules must be encoded in tests before workflow persistence is considered stable.

## 6. Checkpoints and resume

Persist checkpoints after meaningful durable outputs:
- Intake accepted.
- Research questions approved.
- Evidence batch recorded.
- Requirements baseline created.
- AF-IR proposal validated/published.
- Risk review completed.
- Human decision reference received.
- Plan version created.
- Host execution result recorded.
- Assurance result evaluated.

On restart, resume from the last valid checkpoint after rechecking current project revision and prerequisites. If the project has changed, the workflow must identify stale assumptions and require re-evaluation.

## 7. Human decision points

Human review is required when risk policy demands it, including consequential scope changes, external commitments, destructive operations, publication/release, sensitive data handling, or unresolved high-impact trade-offs. A workflow can create a decision request and explain options. It cannot claim the human approved unless a verifiable host confirmation mechanism is available and recorded.

The human may approve, reject, defer, or request revision. The record includes decision scope, exact revision, decision source, timestamp, and any constraints. Approval is scoped; it does not authorize unrelated later actions.

## 8. Antigravity handoff contract

A handoff package includes objective, project revision, plan/task IDs, constraints, allowed scope, risk class, required host permissions, acceptance criteria, and requested evidence. It must clearly state that Antigravity performs native actions under host controls.

After handoff, the workflow waits without holding database locks. Results are ingested as host-reported until independently checked. If the host times out or disconnects, use `outcome_unknown` and reconcile before retry.

## 9. Dependencies and parallelism

Model dependencies explicitly as a directed acyclic graph. Parallelize only independent stages with bounded resource use. Writes to the same aggregate remain serialized. Avoid parallel research tasks that duplicate the same question without a reason. Merge stage outputs through explicit conflict resolution and provenance.

## 10. Retry, cancellation, and compensation

Retry only operations with defined idempotency and safe retry semantics. Cancellation stops future scheduling but does not imply already-started host actions were undone. A cancellation report must identify in-flight or uncertain actions.

Compensation is explicit and operation-specific. Never describe a compensating action as rollback unless it truly restores the previous state. Destructive or external compensations require human review.

## 11. Workflow engine scope

Alpha uses explicit application-level state machines and a small transition service. Do not build a generic BPMN engine, arbitrary scripting engine, dynamic workflow DSL, or distributed scheduler before a real requirement exists. Workflow definitions can be data-driven where stable, but transitions and policy remain code-enforced.

## 12. Context and memory use

Each stage receives a bounded context package containing relevant project revision, approved constraints, selected evidence, prior stage artifacts, and skill references. Include freshness and provenance. Do not dump all project history or all skills into every stage. Summaries are derived and must link to source records.

## 13. Observability

Every run and stage attempt carries run ID, stage ID, attempt number, correlation ID, definition version, project revision, timestamps, and outcome. Record blocked reasons, retries, host handoffs, human decision references, and evidence links. Logs should not duplicate sensitive payloads.

## 14. Testing

- Legal and illegal transition tests.
- Crash/restart at every checkpoint.
- Stale project revision during a workflow.
- Duplicate handoff/result delivery.
- Host timeout and unknown outcome.
- Human reject/defer/revise branches.
- Cancellation with an in-flight external action.
- Parallel stage conflict and resource limits.
- Workflow definition version upgrade.
- End-to-end real-host vertical slice.

## 15. Acceptance criteria

The first workflow is ready when it can create a traceable architecture plan, pause at human decisions, hand off to Antigravity, record evidence at the correct trust level, resume after restart, and never misrepresent an unknown host outcome.

## 16. Current status

This is a proposed workflow architecture. No general workflow engine or full end-to-end orchestration is claimed implemented.
