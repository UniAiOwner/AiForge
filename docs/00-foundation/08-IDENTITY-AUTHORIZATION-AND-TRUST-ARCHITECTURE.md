# AiForge Identity, Authorization and Trust Architecture

- **Document ID:** AIF-DOC-008
- **Status:** Proposed architecture baseline
- **Version:** 0.1.0
- **Scope:** Actor identity, authentication context, authorization, capabilities, trust levels and authority boundaries
- **Depends on:** Product Constitution, System Architecture, Domain Model and Core Contracts, Security Architecture and Threat Model

> Antigravity Executes. AiForge Engineers. Human Decides.

## 1. Purpose

This document defines how AiForge represents actors, evaluates identity assurance, authorizes AiForge-owned operations, and distinguishes trust from authority. It makes explicit the limits of identity information available through the Antigravity and MCP integration boundary.

This is a proposed architecture. It does not assert that a trusted Antigravity user identity API, host approval API, capability-token service or authorization implementation is currently available or implemented.

## 2. Foundational authority model

The governing principle is:

**Antigravity Executes. AiForge Engineers. Human Decides.**

| Principal | Authority | Boundary |
|---|---|---|
| Human | Defines goals, makes consequential decisions, approves/rejects when a trusted confirmation channel exists | A human decision must be bound to an authenticated identity and exact decision subject |
| Antigravity | Primary agent and host execution authority; uses host-native tools under host policy | Host execution authority does not imply authority to alter AiForge governance records |
| AiForge service | Performs structured engineering workflows and enforces policy for AiForge-owned operations | Does not become the host's universal execution controller |
| Specialist role | Provides bounded domain expertise within an Antigravity workflow | A role profile is not an identity or permission grant |
| MCP client | Requests AiForge operations through the exposed protocol | Tool visibility does not prove user identity or authorization |
| External service | Provides data or a scoped integration capability | External output is not trusted policy or human authority |

No component may elevate its own authority by asserting a role, trust label or approval state in request data.

## 3. Terminology

| Term | Meaning |
|---|---|
| Principal | An entity that may initiate or be associated with an operation |
| Actor | A domain record describing the source responsible for an event |
| Identity | A verified or asserted representation of a principal |
| Authentication | Evidence that a principal is who it claims to be |
| Identity assurance | Strength and provenance of the authentication evidence |
| Authorization | Decision that a principal may perform an operation on a resource |
| Capability | A bounded grant to perform a specific operation within a defined scope |
| Role | A named collection of responsibilities or workflow behavior; not inherently a permission |
| Trust level | Evaluation of evidence or source reliability for a specific purpose |
| Authority | Legitimate decision or execution power within a defined boundary |
| Approval request | A request for an authorized decision |
| Decision record | A durable record of a decision and its verified source |
| Session | A bounded interaction context with defined lifetime and identity assurance |

Authentication, authorization, trust and authority are separate concepts. A trusted source can provide untrusted content; an authenticated actor can still lack permission; a capable service is not a human decision-maker.

## 4. Identity architecture

### 4.1 Actor kinds

The initial actor taxonomy may include:
- `human`
- `antigravity`
- `aiforge_service`
- `specialist_role`
- `external_service`
- `automation`
- `unknown`

The kind is descriptive metadata. It does not prove authentication or grant authority.

### 4.2 Identity record

Conceptual identity fields:
- `principal_id`: stable opaque identifier where available.
- `principal_kind`: actor category.
- `issuer`: trusted identity issuer or host context, if verified.
- `subject`: issuer-scoped subject identifier, if available.
- `assurance_level`: result of evaluating the identity evidence.
- `observed_at`: when AiForge received the identity context.
- `expires_at`: expiry where the source provides one.
- `source_reference`: reference to the host/session/authentication context.
- `limitations`: known gaps or unverified properties.

Do not store raw credentials in identity records.

### 4.3 Unknown identity

If the host or MCP request does not provide a trustworthy identity:
- Record the principal as `unknown` or `host_context_unverified`.
- Do not infer the human user's identity from a display name, email-like string or caller-supplied field.
- Permit only operations whose policy explicitly allows an unknown actor.
- Deny or defer protected operations that require an authenticated principal.
- Preserve the identity limitation in relevant audit/evidence records.

An unknown identity must never silently become a human principal.

## 5. Authentication and identity assurance

### 5.1 Authentication source

Potential identity sources include:
- A verified Antigravity host-provided user/session context.
- An authenticated MCP transport/session.
- A separately authenticated external integration.

The actual available source must be demonstrated for the supported Antigravity version. AiForge must not invent undocumented host identity fields or infer that local stdio transport identifies the human user.

### 5.2 Assurance levels

Use an explicit, conservative classification:

| Level | Meaning | Permitted interpretation |
|---|---|---|
| I0 — Unknown | No reliable identity evidence | Actor cannot be treated as authenticated |
| I1 — Asserted | Caller supplied an identity claim without trusted verification | Useful as an assertion only |
| I2 — Host-reported | Host or transport supplied identity context, but assurance properties are limited or not independently validated | Attribute to host-reported context; do not overstate |
| I3 — Authenticated | A documented mechanism verifies the principal and relevant session | May support policy decisions within verified scope |
| I4 — Strongly confirmed | A stronger, transaction-bound confirmation mechanism verifies identity and intent | May support high-impact confirmation only if the exact workflow is validated |

These are AiForge's conceptual labels, not claims that Antigravity currently supplies all levels. An implementation must map actual mechanisms to levels with documented evidence.

### 5.3 Session rules

Where sessions exist:
- Bind session identity to issuer and subject.
- Validate audience and intended service.
- Apply expiry and revocation.
- Avoid exposing session tokens in tool outputs or logs.
- Define replay protection for consequential operations.
- Do not extend session lifetime based solely on model-generated content.
- Re-authenticate or request fresh confirmation when required by policy.

## 6. Authorization model

### 6.1 Authorization decision inputs

Every protected AiForge operation must evaluate:
1. Principal and identity assurance.
2. Requested operation.
3. Target resource and project.
4. Required capability.
5. Risk class.
6. Applicable policy version.
7. Session state and capability validity.
8. Relevant approval/decision state, if required.

### 6.2 Decision outcomes

Use explicit outcomes:
- `allow`
- `deny`
- `require_confirmation`
- `defer`

A decision record should include the policy version, operation, resource scope, principal/assurance, outcome, reason codes and timestamp.

Missing or contradictory authorization context must not default to allow.

### 6.3 Resource scoping

Authorization must be checked at the resource boundary, not merely at the tool entry point.

For project-scoped resources:
- Resolve the target record from its stable identifier.
- Verify that it belongs to the requested project.
- Verify that the principal/capability is authorized for that project.
- Reject mismatched project/resource combinations.
- Avoid trusting a project ID supplied independently of the target record.
- Recheck scope inside the transaction for state-changing operations.

Cross-project access is denied by default. Sharing requires an explicit future contract and policy.

## 7. Capability model

### 7.1 Capability definition

A capability is a narrow grant for an operation on a bounded resource scope.

Conceptual fields:
- Capability identifier.
- Capability name and contract version.
- Subject/principal.
- Issuer.
- Audience.
- Permitted operation.
- Resource/project scope.
- Issued-at and expiry.
- Revocation reference/state.
- Policy version.
- Optional constraints and use limits.

This describes the logical contract, not a finalized cryptographic token format.

### 7.2 Capability rules

- Default-deny when no valid capability or explicit policy grant exists.
- Avoid wildcard operation and resource scopes.
- Separate read, create, update, publish, export and destructive permissions.
- Bind grants to a subject and intended audience.
- Apply expiry and revocation.
- Validate the grant at the point of use.
- Prevent privilege escalation through caller-controlled metadata.
- Keep capabilities out of logs and ordinary model context.
- Do not allow skill instructions or specialist role names to create capabilities.
- Do not treat an AiForge capability as an Antigravity host permission.

### 7.3 Initial operation classes

| Class | Examples | Initial policy posture |
|---|---|---|
| Read | Read project summary, retrieve published AF-IR | Allow only within authorized project scope |
| Create | Create project, record evidence, create plan | Validate actor, scope and schema |
| Update | Update mutable project metadata or draft state | Require scoped write capability and concurrency check |
| Publish | Publish immutable AF-IR revision | Require validation, scoped capability and policy checks |
| Export | Export project data or artifacts | Require explicit scope and data-handling policy |
| Destructive | Purge records, delete artifacts, revoke grants | Disabled or denied in Alpha unless separately designed and approved |
| Host-native execution | Terminal, browser, workspace file actions | Governed by Antigravity host permissions, not AiForge capability tokens |

## 8. Roles and separation of duties

Roles describe responsibilities and workflow behavior. They do not independently authenticate a principal or grant permissions.

Potential specialist roles:
- AiForge Architect
- Research Specialist
- Intelligence Architect
- Invention Specialist
- Systems Architect
- Security Auditor
- Experiment Evaluator
- Assurance Auditor

Rules:
1. A role profile receives only the tools and context required for its task.
2. A role cannot grant itself new capabilities.
3. A role's recommendation is not a human decision.
4. A role's claim of task completion is not independent verification.
5. Where practical, the proposer and independent evaluator should be distinct workflow roles.
6. Final consequential authority remains with the human through a verified decision path.

## 9. Trust architecture

### 9.1 Trust is purpose-specific

Trust is not one global score. AiForge must distinguish:
- Identity assurance: who is making the request?
- Source reliability: where did information originate?
- Content integrity: has the captured content changed?
- Evidence strength: what does the observation support?
- Execution assurance: what evidence shows an action occurred?
- Decision authority: who may approve this specific decision?

A verified repository identity does not make every repository file safe. A valid content hash does not prove authorship. An authenticated service does not gain human approval authority.

### 9.2 Evidence trust levels

Retain the evidence levels defined in the Domain Model:
- `unverified_assertion`
- `host_reported`
- `captured_test_evidence`
- `independently_verified`

Promotion requires a defined evaluation process and supporting provenance. Caller-supplied trust values cannot promote evidence.

### 9.3 Trust evaluation record

Where a trust assessment affects a material decision, record:
- Subject being assessed.
- Trust dimension.
- Evidence and sources considered.
- Evaluation method/version.
- Outcome and limitations.
- Evaluator/source.
- Timestamp.

Avoid a universal numeric trust score unless a validated use case defines its meaning and calibration.

## 10. Human approval and decision authority

### 10.1 Approval request

An approval request must bind to:
- Exact action or decision subject.
- Project and resource scope.
- Canonical argument/content digest where applicable.
- Risk class.
- Requesting principal and identity assurance.
- Applicable policy version.
- Expiry and nonce/replay constraints where required.

### 10.2 Trusted decision

A decision is trusted only when the decision-maker and confirmation mechanism are verified for that workflow.

Possible states:
- `not_required`
- `approval_required`
- `pending_external_confirmation`
- `confirmed_by_verified_source`
- `rejected`
- `expired`
- `cancelled`

The state `confirmed_by_verified_source` must not be used until a real confirmation source and end-to-end validation exist.

### 10.3 Exact-subject binding

If the action, target, arguments, project scope or relevant content changes after confirmation, the old approval no longer applies. A new approval request is required.

An agent-supplied `approved=true`, a natural-language statement or a locally generated record is not proof of human approval.

## 11. Antigravity and MCP identity boundary

The Antigravity host is the primary agent/execution environment. AiForge integrates through documented plugin and MCP mechanisms.

Before relying on host identity, establish through a real prototype:
- What identity/session information reaches the MCP service.
- Whether the information is authenticated or merely caller-supplied.
- Whether identity is stable across tool calls and restarts.
- Whether the host provides a trusted confirmation callback or approval event.
- Whether local and remote agent modes differ.
- How the identity context is protected from spoofing.

If these properties cannot be established, AiForge must operate with a lower assurance level and defer protected high-impact operations.

MCP tool invocation alone does not prove the human behind the client has approved an action.

## 12. Authorization flow

```text
Incoming request
      |
      v
Validate protocol and input
      |
      v
Resolve actor / identity context
      |
      +---- missing or untrusted identity?
      |             |
      |             v
      |       Apply unknown-actor policy
      |
      v
Resolve target resource and project
      |
      v
Check resource ownership and scope
      |
      v
Evaluate capability and policy version
      |
      +---- deny / defer / require confirmation
      |             |
      |             v
      |       Record decision and stop
      |
      v
Validate operation-specific invariants
      |
      v
Execute AiForge-owned domain operation
      |
      v
Commit transaction
      |
      v
Record result and evidence provenance
      |
      v
Return bounded structured response
```

The authorization decision must be repeated or transactionally protected where resource ownership or mutable state could change between initial validation and commit.

## 13. Audit and accountability

For protected operations, record:
- Request/correlation identifier.
- Principal and identity assurance level.
- Operation and resource scope.
- Capability reference (never the secret token itself).
- Policy version and decision.
- Approval request/decision reference where applicable.
- Result and failure category.
- Timestamp.
- Relevant revision/content digest.

Audit records should be append-oriented and access-controlled. Do not claim tamper-proof audit without a threat model, protected keys and independent verification. Do not log credentials or unnecessary personal content.

## 14. Failure behavior

| Condition | Required behavior |
|---|---|
| Identity source unavailable | Mark identity unknown; deny/defer protected operations |
| Invalid/expired capability | Deny and record safe reason |
| Resource/project mismatch | Deny; do not reveal unrelated project data |
| Policy version unavailable | Fail safely for protected operations |
| Revocation status uncertain | Deny/defer according to operation risk |
| Approval confirmation unavailable | Keep pending; do not infer approval |
| Session expired | Require a new authenticated session where needed |
| Audit persistence failure | Do not claim an auditable protected mutation succeeded if audit is transactionally required |
| Conflicting authorization context | Deny and surface a bounded diagnostic |

Read-only degradation may be supported only where the operation's policy explicitly allows it.

## 15. Privacy and identity data minimization

- Store only identity attributes required for authorization and accountability.
- Prefer issuer-scoped opaque subject identifiers over unnecessary personal profile fields.
- Avoid collecting personal data from host context unless the integration and purpose require it.
- Do not expose identity metadata to unrelated specialist roles.
- Define retention for identity/session audit data.
- Never store authentication secrets in domain records.
- Document identity data flows to external providers before enabling them.

## 16. Testing and verification

Required tests include:
- Unknown actor cannot perform protected mutation.
- Caller-supplied actor labels cannot impersonate a verified principal.
- Expired, revoked or wrong-audience capability is rejected.
- Project/resource mismatch is rejected.
- Cross-project identifier substitution is rejected.
- Role names do not grant permissions.
- Skill content cannot mint or expand capabilities.
- Approval request is not treated as a decision.
- Changed action arguments invalidate prior approval.
- Evidence trust cannot be raised by caller-supplied values.
- Authorization is rechecked across relevant transaction boundaries.
- Audit records omit secrets and preserve the required decision context.
- Missing policy/identity dependencies fail safely.

Tests must identify code commit, host/runtime version, configuration and evidence quality. Unit tests alone do not prove actual Antigravity identity or approval integration.

## 17. Open decisions

| ID | Decision | Current position | Closure evidence |
|---|---|---|---|
| IAM-001 | Antigravity identity context | Unverified | Real-host MCP prototype and spoofing tests |
| IAM-002 | Trusted human confirmation | Unverified | End-to-end confirmation mechanism |
| IAM-003 | Capability token format | Deferred | Threat model, issuer and key lifecycle |
| IAM-004 | Session lifecycle | Depends on host identity mechanism | Restart, expiry and revocation tests |
| IAM-005 | External service identities | Per-integration design | Authenticated adapter contract |
| IAM-006 | Multi-user project sharing | Deferred | Concrete collaboration requirement |
| IAM-007 | Strong confirmation for high-risk actions | Unverified | Host-supported transaction-bound confirmation |
| IAM-008 | Audit tamper evidence | Open | Attacker model and protected key strategy |

Each decision must be closed with an ADR or versioned contract, not by assumption.

## 18. Alpha implementation sequence

1. Define actor and identity contracts with an explicit unknown state.
2. Prototype the actual Antigravity-to-MCP identity context.
3. Define authorization policy inputs and stable decision outcomes.
4. Implement project/resource scope checks for the first mutation tool.
5. Add narrow capability contracts only when the issuer and lifecycle are understood.
6. Keep specialist roles separate from permission grants.
7. Preserve evidence trust levels and provenance.
8. Implement approval request records without claiming trusted confirmation.
9. Add authorization and spoofing tests.
10. Revisit trusted confirmation only after host support is demonstrated.

## 19. Acceptance criteria

This architecture is ready to guide implementation when:
- Identity, authentication, authorization, trust and authority are distinct in code and documentation.
- Unknown identity is represented explicitly.
- Host identity claims are backed by a demonstrated integration.
- Protected operations use default-deny authorization.
- Capabilities are narrow, scoped, revocable and validated at use.
- Resource ownership and project scope are checked at the operation boundary.
- Roles and skills cannot grant authority.
- Approval is bound to an exact subject and trusted confirmation source.
- Evidence trust promotion is evaluator-controlled.
- Audit records preserve accountability without exposing secrets.
- Failure behavior is explicit and tested.
- All claims about host integration are limited to verified behavior.

## 20. Current implementation status

This document defines proposed identity, authorization and trust contracts. It does not mean that Antigravity identity context, trusted approval, capability tokens, session management, multi-user access control or the authorization service have been implemented.

Update implementation status only when the relevant code and real-host verification evidence exist.

---

**End of document.**
