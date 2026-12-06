# AiForge Foundation Architecture — Red-Team Audit Report

**Audit ID:** AF-AUDIT-FOUNDATION-001  
**Audit status:** Pass 1 — documentation-level review  
**Reviewed branch:** `docs/vision-and-plan`  
**Reviewed baseline:** 17 foundation documents, read back from GitHub  
**Review type:** Cross-document consistency, authority boundaries, implementation readiness, and contract completeness  
**Code/runtime verification:** Not performed; this is a documentation audit, not an implementation audit.

## 1. Executive result

The foundation set establishes a coherent product direction:

- AiForge is a specialist Antigravity plugin/service, not a competing general-purpose agent.
- Antigravity remains the primary model/reasoning and native execution environment.
- Human authority is retained for consequential decisions.
- AiForge owns structured project, evidence, AF-IR, planning, governance, and assurance records.
- Canonical AF-IR revisions are immutable and stored with their hashes in SQLite.
- Host-reported outcomes are distinguished from captured test evidence and independent verification.
- The initial delivery strategy favors a small vertical slice and defers broad platform ambitions.

The review identified **two P1 contract conflicts and two P2 ambiguities** that should be resolved before implementing the affected interfaces. It also records several intentional open decisions that must become explicit M0/M1 gates.

**Recommendation:** Keep PR #1 open and draft. Resolve the P1/P2 findings in the same feature branch, then perform a second audit pass before merge. Do not treat this report as evidence of runtime readiness.

## 2. Findings summary

| ID | Severity | Area | Finding | Required disposition |
|---|---|---|---|---|
| AF-01 | P1 | Workflow lifecycle | Two incompatible workflow run state vocabularies are proposed | Define one canonical run state machine and distinguish stage/host-operation states |
| AF-02 | P1 | MCP interface | Candidate tool names differ between system architecture and MCP contract | Declare one canonical tool-name registry and update references |
| AF-03 | P2 | Request identity | `request_id` and idempotency key are conflated in the common request envelope | Give them separate semantics and fields |
| AF-04 | P2 | Approval semantics | “Approved plan” wording can imply an approval capability that the architecture explicitly says is not yet demonstrated | Use neutral policy-cleared/planned terminology; preserve pending external confirmation |

## 3. Detailed findings

### AF-01 — Workflow state machine conflict

**Severity:** P1 — resolve before workflow implementation  
**Sources:**
- Document 09, section 10, “Long-running workflows and external actions”
- Document 13, section 5, “Workflow state machine”

Document 09 proposes these run states:

`created → validated → planned → awaiting_host → host_running → outcome_reported → evaluating → completed`

Document 13 proposes:

`draft → validated → ready → active → waiting_for_host → waiting_for_human → evaluating → completed`

Both are described as candidate workflow run states. They are not merely different labels for an explicitly documented parent/child lifecycle. They differ in:
- Whether `created` or `draft` is the initial state.
- Whether `planned` and `ready` are separate states.
- Whether `active` is a distinct run state.
- Whether `host_running` and `outcome_reported` are run states or stage/host-operation states.
- Whether `waiting_for_human` is a first-class run state.
- How `outcome_unknown` and `reconciliation_required` attach to the lifecycle.

**Risk:** Separate implementations may create incompatible persisted states, invalid transition checks, and inconsistent recovery logic.

**Required correction:**
1. Define one canonical workflow-run state machine.
2. Define stage-attempt states separately.
3. Define host-operation/handoff outcome states separately, including `outcome_unknown` and reconciliation.
4. Define legal transitions, terminal states, cancellation semantics, and resume behavior in one canonical section.
5. Make Document 09 reference that canonical lifecycle rather than define a second one.

The state vocabulary should not be frozen until the workflow vertical slice demonstrates all required transitions.

### AF-02 — MCP tool-name drift

**Severity:** P1 — resolve before MCP schema implementation  
**Sources:**
- Document 04, section 9, “Initial MCP surface”
- Document 11, section 3, “Initial tool set”

Document 04 uses names such as:
- `aiforge_project_get`
- `aiforge_project_create`
- `aiforge_evidence_record`
- `aiforge_afir_publish_revision`
- `aiforge_assurance_record`

Document 11 uses names such as:
- `aiforge.project.get_context`
- `aiforge.project.create`
- `aiforge.evidence.record`
- `aiforge.afir.publish`
- `aiforge.assurance.record_result`

Document 11 says names may be normalized during implementation, but there is no canonical registry or explicit alias/migration policy.

**Risk:** MCP configuration, tool definitions, skills, tests, examples, and workflow handoffs can refer to different names. Tool renaming can also break host-side prompts or saved workflows.

**Required correction:**
1. Select one canonical naming convention.
2. Add a single tool registry containing canonical name, purpose, read/write class, required capability, schema version, and side effects.
3. Make all architecture documents refer to that registry.
4. If aliases are supported, define deprecation and compatibility rules; otherwise explicitly prohibit aliases.
5. Keep tool names separate from internal Python/TypeScript function names.

The final names should be checked against actual Antigravity/MCP discovery behavior during M0.

### AF-03 — Request ID versus idempotency key

**Severity:** P2 — resolve before writing command handlers  
**Source:** Document 11, section 4, “Common request envelope”; Document 09, section 7, “Idempotency and duplicate handling”

Document 11 currently says a state-changing command carries `request_id` “or idempotency key”. Document 09 gives idempotency keys their own semantics: same key and same fingerprint returns the original outcome; same key with a different fingerprint is rejected.

These concepts solve different problems:
- Request ID identifies an invocation/receipt for diagnostics and correlation.
- Idempotency key identifies a logical operation across retries and prevents duplicate effects.

**Risk:** If the same field is used for both, clients may generate a new identifier on retry and duplicate an operation, or reuse a request identifier across unrelated operations.

**Required correction:**
- Define `request_id` as unique per invocation.
- Define `idempotency_key` as stable across retries of the same logical command.
- Store a request fingerprint with the idempotency record.
- Define the idempotency scope (at minimum operation + project/tenant scope + caller/source scope).
- Define behavior when the caller has no trustworthy identity.
- Keep `correlation_id` and `causation_id` separate from both.

### AF-04 — Ambiguous “approved plan” wording

**Severity:** P2 — wording and governance contract correction  
**Sources:**
- Document 09, section 10
- Documents 01 and 03, human approval sections
- Documents 08 and 10, identity and Antigravity approval boundaries
- Document 13, human decision points

Document 09 says: “Before asking Antigravity to perform a consequential operation, persist the approved plan and its constraints.”

The rest of the foundation explicitly states:
- An agent-supplied approval flag is not trusted human approval.
- A trusted host-level human confirmation mechanism has not yet been demonstrated.
- AiForge must not fabricate an approval experience.
- Host permissions remain authoritative for native Antigravity actions.

**Risk:** Implementers may interpret “approved plan” as an available approval state or infer that a persisted plan is authorized for execution.

**Required correction:**
Use language such as “persist the current plan revision, policy evaluation, and any verified external decision reference.” Where confirmation is unavailable, keep the decision in `approval_required` or `pending_external_confirmation`. A plan, policy pass, or workflow readiness state is not itself a human approval or host permission.

## 4. Important implementation gates — not documentation defects

These points are correctly left open in the foundation, but they must be resolved with evidence before the relevant milestone can pass.

### G-01 — Actual Antigravity host feasibility

Documents 01, 02, 04, 10, and 17 correctly require a real-host prototype. Before M0 closes, demonstrate:
- Strict plugin validation.
- Plugin installation and discovery.
- MCP startup, tool discovery, and invocation.
- Skill discovery/loading.
- `${PLUGIN_DATA}` persistence and restart behavior.
- Runtime provisioning and supported OS behavior.
- Actual host permission, approval, and hook behavior.

A valid manifest or successful unit test is not a substitute for this host test.

### G-02 — MCP caller identity and local trust boundary

Documents 08 and 11 correctly avoid treating host-supplied actor context as cryptographically authenticated. The implementation must still decide and test:
- What local process/transport identity can actually be established.
- Whether the stdio process boundary is sufficient for the first local deployment.
- How project scope is derived and protected.
- How untrusted caller-supplied actor/role fields are ignored or constrained.
- What happens when the host cannot provide trustworthy identity.

Do not claim user authentication merely because the host launches the MCP process.

### G-03 — Human approval integration

No trusted approval callback or confirmation protocol should be assumed. M0 must inspect the real host. If no verifiable mechanism exists, Alpha must preserve the pending-external-confirmation state and rely on Antigravity's native permissions for host actions without claiming AiForge independently enforces human approval.

### G-04 — Runtime selection and dependency provisioning

Node/TypeScript and Python are both candidates. Choose only after comparing the same real-host test matrix. Runtime availability, package installation, offline setup, platform compatibility, process lifecycle, and persistent data access must be tested. A lockfile alone does not provision a runtime.

### G-05 — Canonical AF-IR serialization

The canonical JSON profile and hash algorithm remain open. They must be fixed by a versioned specification and test vectors before canonical hashes are persisted as durable identifiers.

### G-06 — Outbox necessity and scope

The outbox is described as a reliability mechanism. Before implementing it, identify the first concrete downstream consumer and delivery requirement. If Alpha has no asynchronous event consumer, keep the design documented but do not build a generic event platform prematurely. If implemented, retain at-least-once semantics and idempotent consumers.

### G-07 — SQLite and artifact recovery

The SQLite configuration, artifact staging protocol, backup/restore behavior, disk-full handling, and crash recovery require fault-injection tests. Do not claim durability based only on selecting WAL or FULL synchronous mode.

## 5. Cross-document consistency checks passed at design level

The following architectural positions appear consistent across the reviewed documents:

1. **Authority boundary:** Antigravity performs native host execution; AiForge does not claim universal control over host tools.
2. **Human authority:** Agent-supplied approval is not trusted confirmation.
3. **Canonical AF-IR:** Immutable revision and hash are stored in SQLite; exports/projections are derived.
4. **Evidence integrity:** Agent assertion, host-reported outcome, captured test evidence, and independent verification remain distinct.
5. **Persistence:** Short SQLite transactions; no transaction held across model, host, network, or human waits.
6. **Security:** Default-deny for AiForge-owned tools; hooks are defense-in-depth, not the sole enforcement layer.
7. **Scope discipline:** Modular monolith and a small vertical slice; no premature microservices or generic workflow DSL.
8. **FORGE boundary:** FORGE remains a separately governed architecture, integrated only through explicit contracts.
9. **Release honesty:** CI success alone does not prove plugin installation or host compatibility.

These are consistency observations from the documents, not runtime verification results.

## 6. Additional specification gaps to close during implementation design

These are not currently classified as P1/P2 conflicts, but they need explicit decisions:
- Canonical evidence source schema and source-capture policy.
- Exact lifecycle and transition rules for evidence, claims, approvals, plans, tasks, and verification runs.
- Request identity, idempotency scope, retention, and replay protection.
- Artifact logical-path mapping, content-addressed layout, quota, and garbage-collection safety.
- Data retention, export, deletion, and privacy handling for project records and source snapshots.
- Migration failure recovery and downgrade policy.
- MCP cancellation and timeout semantics for long-running validation or orchestration calls.
- Context truncation strategy and how omitted source references remain discoverable.
- Version compatibility among plugin, MCP contracts, database schema, AF-IR schema, and skills.

## 7. Recommended remediation sequence

1. Resolve AF-01: canonical workflow lifecycle.
2. Resolve AF-02: canonical MCP tool registry.
3. Resolve AF-03: request and idempotency contract.
4. Resolve AF-04: approval wording and state semantics.
5. Update cross-references in affected documents.
6. Run a second consistency pass across all 17 documents.
7. Freeze M0 test matrix and host prototype acceptance criteria.
8. Only then begin M0 implementation work.

## 8. Audit limitations

- The review inspected the 17 foundation documents fetched from the feature branch.
- This was a documentation-level red-team review; no code execution, plugin installation, MCP invocation, database test, or host permission test was performed.
- It does not establish that all possible inconsistencies or security flaws have been found.
- External Antigravity behavior must be rechecked against the actual installed host version during M0.
- Severity is an engineering prioritization, not a statistical probability of failure.

## 9. Final disposition

**Foundation documentation:** Substantially coherent; remediation required before implementation contracts are frozen.  
**M0 readiness:** Not yet established.  
**PR disposition:** Keep open and draft pending remediation and second-pass review.  
**Merge recommendation:** Do not merge yet.


## 10. Remediation status — first-pass findings

The following corrections were applied on the same feature branch after recording the original findings:

| Finding | Remediation | Status |
|---|---|---|
| AF-01 | Document 13 now defines separate workflow-run, stage-attempt, and host-operation lifecycles. Document 09 references the canonical lifecycle instead of defining a competing run-state list. | **Applied; second-pass verification pending** |
| AF-02 | Documents 02 and 04 now use the canonical dotted MCP names defined in Document 11. | **Applied; repository-wide reference scan pending** |
| AF-03 | Document 11 now separates per-invocation `request_id` from retry-stable `idempotency_key`, and distinguishes both from correlation/causation IDs. | **Applied; implementation contract tests pending** |
| AF-04 | Document 09 now requires the exact plan revision, policy evaluation, constraints, and any verified external decision reference. It explicitly preserves pending approval states where trusted confirmation is unavailable. | **Applied; second-pass wording review pending** |

These edits resolve the identified documentation ambiguities at the specification level. They do not implement workflow persistence, an MCP registry, idempotency storage, or a trusted human approval mechanism.

A second pass must still verify that no legacy tool names or competing workflow state definitions remain elsewhere in the 17-document set.


## 11. Second-pass consistency scan

A repository-wide scan of Documents 01–17 was performed after remediation.

- No legacy underscore-style MCP candidate names from the original Documents 02/04 tables remain.
- Documents 02, 04, and 11 now use the dotted canonical tool names listed in Document 11.
- Document 09 no longer defines a competing workflow-run state list; it references Document 13.
- Document 13 now distinguishes workflow-run, stage-attempt, and host-operation lifecycles.
- Document 11 no longer uses `request_id` as an alternative name for the idempotency key.
- The ambiguous phrase “approved plan” no longer appears in Document 09.

**Second-pass result:** The four identified documentation conflicts/ambiguities are corrected in the reviewed files. This was a targeted textual consistency scan plus read-back verification, not a formal schema parser or exhaustive semantic proof. The M0/M1 implementation gates in section 4 remain open and must be demonstrated with the actual host/runtime.
