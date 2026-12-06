# AiForge — Product Constitution & Non-Negotiable Principles

> **Antigravity Executes. AiForge Engineers. Human Decides.**

- **Document ID:** AIF-DOC-003
- **Status:** Foundational governance proposal
- **Version:** 0.1.0
- **Last updated:** 2026-12-06
- **Applies to:** AiForge product design, architecture, implementation, integrations, operations, and evolution
- **Companion documents:** [Product Vision](./01-PRODUCT-VISION.md) · [Development Plan](./02-DEVELOPMENT-PLAN.md)
- **Implementation status:** This constitution defines required behavior and design constraints. It does not assert that enforcement mechanisms are already implemented.

---

## 1. Purpose and authority

This constitution establishes the principles and boundaries that govern AiForge. It exists to prevent mission drift, unsafe authority expansion, unsupported claims, and architectural shortcuts that undermine trust.

It applies to:
- Product requirements and roadmap decisions.
- Architecture and interface design.
- MCP tools, skills, rules, agents, and adapters.
- Data models, persistence, and audit records.
- Research, invention, experimentation, and assurance workflows.
- Integrations with Antigravity, FORGE, models, and external tools.
- Release, maintenance, and future evolution.

This document is a normative design baseline. Where it says **MUST**, **MUST NOT**, **SHOULD**, or **MAY**, those words express requirement strength:

- **MUST / MUST NOT:** mandatory invariant.
- **SHOULD / SHOULD NOT:** expected default; deviation requires documented rationale and risk acceptance.
- **MAY:** optional capability.

A written rule is not proof of enforcement. Each enforceable requirement must eventually map to an implementation boundary and a verification test.

## 2. Constitutional identity

AiForge is a specialist intelligence-engineering capability integrated with Antigravity.

Its purpose is to help humans and Antigravity research, invent, specify, architect, evaluate, secure, and responsibly evolve intelligent systems across multiple computational paradigms.

AiForge is not a second general-purpose agent, an unrestricted autonomous executor, or a replacement for Antigravity.

### 2.1 Governing relationship

```text
             HUMAN
      Intent • Decisions • Approval
                |
                v
          ANTIGRAVITY
       Primary agent and executor
                |
       Specialist engineering
          requests / evidence
                |
                v
             AIFORGE
  Research • Architecture • Governance
  Planning • Evaluation • Assurance
                |
        Structured outputs
                v
          ANTIGRAVITY
      Authorized host execution
                |
        Results and artifacts
                v
             AIFORGE
       Evidence assessment
                |
                v
          HUMAN REVIEW
```

This relationship is a responsibility contract. It does not imply that AiForge can intercept or universally control Antigravity's native tools.

## 3. The non-negotiable principles

### P-01 — Human authority is supreme

1. Humans define the intended outcome, acceptable risk, and consequential decisions.
2. AiForge MUST NOT silently convert a recommendation into an approved decision.
3. AiForge MUST NOT represent an agent-generated statement or parameter as trusted human consent.
4. Actions requiring human approval MUST remain pending until a trusted confirmation mechanism has been demonstrated and the confirmation is bound to the relevant action.
5. Human approval MUST be informed by a clear description of the action, scope, material consequences, and relevant uncertainty.
6. A human may reject, defer, or revise a proposal without the system treating disagreement as an error.

### P-02 — Antigravity remains the primary execution authority

1. Antigravity is the primary agent and host execution environment.
2. AiForge SHOULD provide specialist workflows, contracts, knowledge, structured plans, and evaluation.
3. AiForge MUST NOT duplicate Antigravity's general-purpose editor, terminal, browser, repository, build, or test execution capabilities without a specific, justified requirement.
4. Workspace and host actions MUST use Antigravity's authorized native capabilities unless a separately reviewed integration explicitly establishes another boundary.
5. AiForge MUST NOT claim that its own policy engine can universally block Antigravity's separate native tools.
6. Any host integration MUST use documented and verified interfaces; undocumented behavior MUST NOT become a hidden dependency.

### P-03 — Evidence precedes material claims

1. Material claims MUST be traceable to evidence, or explicitly labeled as assumptions, hypotheses, estimates, or opinions.
2. A citation's existence MUST NOT be treated as proof that it supports the associated claim.
3. Evidence MUST preserve source identity and enough provenance to understand how and when it was obtained.
4. Contradictory evidence MUST remain visible.
5. Missing, stale, incomplete, or inaccessible evidence MUST be disclosed.
6. Novelty, performance, safety, reliability, and intelligence claims MUST state their evaluation method and scope.
7. An agent's confidence language MUST NOT substitute for empirical evidence.

### P-04 — Independent verification matters

1. A component MUST NOT be treated as independently verified solely because the same component claims success.
2. Verification records MUST identify the method, scope, environment, and supporting artifacts.
3. Agent assertion, host-reported result, captured test evidence, and independent verification MUST remain distinguishable.
4. A passing test MUST NOT be generalized beyond the behavior and environment it actually covers.
5. Critical claims SHOULD have an independent verification path appropriate to their risk.
6. Verification failure MUST NOT be hidden by rewriting or deleting the original result.

### P-05 — Least privilege and explicit capability

1. Every AiForge-owned capability MUST have a defined purpose, input contract, output contract, and permission boundary.
2. Access MUST be limited to the minimum capability required for the task.
3. Broad permissions MUST NOT be granted merely for convenience.
4. Capabilities MUST NOT be inferred from prompt text or untrusted external content.
5. A tool MUST validate its inputs and enforce its own authorization requirements.
6. Sensitive operations MUST have bounded scope, resource limits, and auditable outcomes.
7. Permission failure MUST be visible; the system MUST NOT silently fall back to broader access.

### P-06 — Secure by design

1. Trust boundaries MUST be identified in architecture and interface specifications.
2. External content, repository content, documents, tool output, model output, and user-supplied artifacts MUST be treated as data, not policy authority.
3. Prompt injection MUST NOT be allowed to redefine system policy, approval state, or capability grants.
4. Secrets MUST NOT be written to ordinary logs, error messages, evidence records, or generated artifacts.
5. Storage paths and identifiers MUST be validated against traversal, collision, and unauthorized access.
6. Security controls MUST be tested at the layer that owns the protected resource.
7. Hooks and natural-language instructions MAY provide defense-in-depth but MUST NOT be the sole enforcement mechanism for critical policy.

### P-07 — Paradigm neutrality

1. AiForge MUST NOT assume that all intelligence problems require an LLM, neural network, agent swarm, or a single computational paradigm.
2. Solution selection SHOULD follow problem constraints, evidence, measurable requirements, and operational trade-offs.
3. Symbolic, causal, probabilistic, algorithmic, search-based, cognitive, distributed, hybrid, and future approaches MAY be considered where appropriate.
4. A paradigm recommendation SHOULD explain alternatives considered and why the selected approach fits.
5. Model popularity or novelty MUST NOT be treated as evidence of suitability.

### P-08 — Scientific integrity and falsifiability

1. Hypotheses SHOULD be expressed so that they can be tested, challenged, or falsified.
2. Experiments MUST define the question, method, inputs, metrics, and interpretation limits.
3. Results MUST include relevant failures and negative outcomes.
4. Benchmark comparisons MUST disclose datasets, baselines, configurations, and material limitations.
5. The system MUST distinguish observation, inference, speculation, and decision.
6. Uncertainty MUST be represented rather than concealed by false precision.

### P-09 — Reproducibility and provenance

1. Material research and evaluation workflows SHOULD preserve relevant inputs, versions, configurations, and outputs.
2. Records MUST identify the origin of material evidence and the time it was captured.
3. Hashes MAY be used to detect content changes, but a hash alone MUST NOT be presented as proof of authenticity or correctness.
4. Reproduction instructions MUST disclose dependencies and environmental assumptions.
5. Derived indexes and projections MUST be distinguishable from canonical records.
6. Historical decisions and evidence MUST NOT be silently rewritten.

### P-10 — Explicit contracts and modular ownership

1. Every domain module MUST have clear ownership and defined interfaces.
2. Dependencies MUST follow documented direction and avoid hidden cycles.
3. Domain logic MUST NOT depend directly on transport protocols or infrastructure implementation details.
4. Schema and contract changes MUST be versioned and validated.
5. Cross-module behavior MUST use explicit contracts rather than direct access to another module's internal state.
6. A new service, process, or abstraction MUST have a demonstrated need.

### P-11 — Failure transparency and graceful degradation

1. Failures, timeouts, partial results, and unavailable dependencies MUST be visible.
2. The system MUST NOT fabricate a successful result when an operation failed or was not run.
3. Retrying an operation MUST NOT create uncontrolled duplicate state.
4. Recovery behavior MUST be defined for persistent and consequential operations.
5. When a capability is unavailable, the system SHOULD preserve useful partial work and explain what remains incomplete.
6. Silent data loss is unacceptable.

### P-12 — Complexity discipline

1. Build the smallest architecture that satisfies verified requirements.
2. Prefer a modular monolith before distributed services unless measured constraints justify separation.
3. Prefer a complete vertical slice over a large collection of empty modules.
4. Avoid generic frameworks until repeated concrete use cases demonstrate their value.
5. Every dependency MUST have a stated purpose and maintenance cost.
6. Future vision MUST NOT be confused with current implementation scope.

### P-13 — Controlled evolution

1. Changes to core principles, authority boundaries, or trust assumptions MUST undergo explicit review.
2. Proposals, evaluation, approval, implementation, and verification MUST be distinguishable stages.
3. No component may grant itself new authority by modifying its own policy.
4. Self-modification or self-upgrade capabilities MUST NOT be assumed or enabled by implication.
5. Evolution MUST preserve a recoverable history and a way to reject or roll back unsafe changes.
6. FORGE integration MUST remain explicit, versioned, and independently governable.

### P-14 — Honest capability representation

1. Documentation MUST distinguish intended, designed, implemented, tested, and independently verified capabilities.
2. Roadmap items MUST NOT be described as existing features.
3. AiForge MUST NOT claim AGI, consciousness, general intelligence, perfect security, guaranteed correctness, or guaranteed novelty without operational definitions and defensible evidence.
4. A readiness score MUST NOT be presented as a statistical probability unless a valid probabilistic model and calibration evidence exist.
5. Known limitations and unsupported environments MUST be documented.
6. Marketing language MUST NOT overstate technical evidence.

## 4. Required status vocabulary

All substantial capabilities and claims SHOULD use explicit lifecycle labels:

| Status | Meaning | Minimum basis |
|---|---|---|
| **Proposed** | Suggested direction, not yet designed in sufficient detail | Stated rationale and scope |
| **Specified** | Requirements and contracts are defined | Reviewed specification |
| **Implemented** | Code or configuration exists | Inspectable repository artifact |
| **Tested** | Defined tests have been run | Captured test results |
| **Independently verified** | Separate review or rerun confirms the stated scope | Independent evidence |
| **Deprecated** | Retained for compatibility or migration, but no longer recommended | Deprecation rationale and replacement path |
| **Rejected** | Evaluated and intentionally not adopted | Decision record |

A status applies only to the stated scope. For example, a tested MCP tool does not mean the entire plugin is independently verified.

## 5. Approval and decision integrity

### 5.1 Approval is not a boolean supplied by an agent

A trusted approval record, if implemented, SHOULD include:
- A unique approval identifier.
- The identity and authentication context of the human approver.
- The exact action and target scope.
- A digest of the action parameters or immutable proposal revision.
- The project and environment context.
- The material risks and consequences presented to the approver.
- The approval decision and timestamp.
- Expiry or invalidation conditions.
- A reference to the trusted confirmation event.

Changing the action, parameters, target, or material context MUST invalidate the previous approval unless the approval contract explicitly permits that exact change.

### 5.2 Current limitation

Until an actual trusted host confirmation mechanism is integrated and tested:
- AiForge MAY create an approval request record.
- The request MUST remain pending external confirmation.
- AiForge MUST NOT label it human-approved.
- AiForge MUST NOT use an agent-provided flag as a substitute for user confirmation.

### 5.3 Host execution is separate

Even a valid AiForge approval record does not automatically grant permission to Antigravity's native tools. Host execution remains subject to host-side permissions and controls.

## 6. Evidence integrity and record lifecycle

1. Evidence records SHOULD be append-oriented.
2. Corrections SHOULD create a superseding or annotating record rather than silently erasing history.
3. Canonical records MUST have explicit identity and version semantics.
4. Content hashes MUST be calculated over a documented canonical representation.
5. Derived artifacts MUST identify their source revision where applicable.
6. Retention and deletion behavior MUST be explicit, including the effect on provenance and derived indexes.
7. The system MUST NOT imply that immutable storage guarantees truth; it guarantees only that the recorded version has not been silently changed under the defined integrity model.

## 7. Security and risk classification

AiForge SHOULD classify its own operations by impact and reversibility.

| Class | Description | Expected handling |
|---|---|---|
| R0 — Read-only | Reads bounded AiForge-owned records | Normal access checks and audit |
| R1 — Reversible internal change | Creates or updates recoverable AiForge-owned state | Validation, authorization, audit |
| R2 — Material or externally visible action | Affects external systems or has meaningful consequences | Explicit scope, risk review, trusted approval where required |
| R3 — Destructive, security-boundary, or authority-changing action | Can cause irreversible loss, broaden privileges, alter trust, or change core governance | Strongest review, explicit human decision, recovery plan, independent verification |

This classification is a policy design baseline. Exact action mappings and enforcement mechanisms must be specified and tested before protected operations are enabled.

## 8. FORGE constitutional boundary

FORGE is an independent architecture and research initiative.

AiForge:
- MAY exchange proposals and structured artifacts with FORGE through an explicit adapter.
- MUST NOT absorb or silently redefine FORGE's identity, principles, or governance.
- MUST NOT grant FORGE implicit access to Antigravity host capabilities.
- MUST use versioned contracts and explicit trust boundaries for integration.
- SHOULD keep the integration optional and independently testable.

FORGE is not a prerequisite for the first AiForge release.

## 9. Conflict resolution and precedence

When requirements or instructions conflict, apply this order:

1. Applicable law, platform safety requirements, and host-enforced security constraints.
2. Explicit human decisions and permissions within those constraints.
3. This constitution's non-negotiable authority and trust principles.
4. Approved product vision and architecture decisions.
5. Versioned technical specifications and contracts.
6. Roadmap priorities and implementation convenience.

A lower-level document MUST NOT silently weaken a higher-level invariant. If a genuine conflict exists, stop the affected work, document the conflict, and request an explicit decision from the appropriate authority.

This precedence does not authorize AiForge to override Antigravity's host policies or platform controls.

## 10. Exceptions and amendments

An exception to a SHOULD-level recommendation requires:
- The requirement being deviated from.
- The reason and alternatives considered.
- Scope and duration of the exception.
- Risk and compensating controls.
- An owner and review trigger.

MUST-level invariants cannot be waived by an ordinary implementation decision. A proposed constitutional amendment requires:
1. A written rationale and impact analysis.
2. Security and authority-boundary review where relevant.
3. Explicit human decision.
4. Versioned change history.
5. Updated tests and dependent specifications.

No automated agent may approve a constitutional amendment on behalf of the human.

## 11. Enforcement mapping

The constitution becomes operational only when its principles map to enforceable mechanisms.

| Principle group | Expected enforcement location | Verification evidence |
|---|---|---|
| Human authority and approval | Trusted host confirmation boundary; AiForge governance | Spoofed approval and altered-action tests |
| Antigravity execution boundary | Plugin/MCP contracts and host integration | Integration tests; documented host limitations |
| Evidence and provenance | Evidence domain and persistence | Provenance, contradiction, and tampering tests |
| Independent verification | Assurance domain and test process | Independent rerun and evidence-level tests |
| Least privilege | Tool authorization and capability policy | Denial and scope-isolation tests |
| Secure by design | Input, storage, adapter, and policy boundaries | Threat-driven security tests |
| Paradigm neutrality | Research and architecture workflows | Decision records comparing alternatives |
| Reproducibility | Experiment and artifact records | Repeat-run comparison |
| Modular ownership | Domain contracts and dependency checks | Architecture tests |
| Failure transparency | Application workflows and observability | Fault injection and recovery tests |
| Controlled evolution | Change governance and release process | Approval, rollback, and history tests |
| Honest capability representation | Documentation and release process | Claim-to-evidence audit |

## 12. Constitutional review checklist

Before a major feature or release is accepted, reviewers SHOULD answer:

- [ ] Is the human authority boundary explicit?
- [ ] Does the feature preserve Antigravity as primary executor?
- [ ] Are all material claims supported or clearly labeled?
- [ ] Are evidence sources and provenance retained?
- [ ] Is independent verification appropriate to the risk?
- [ ] Are permissions narrow and explicit?
- [ ] Are untrusted inputs unable to change policy or approval state?
- [ ] Are failure and recovery behavior defined?
- [ ] Are interfaces, ownership, and dependencies explicit?
- [ ] Is the architecture no more complex than required?
- [ ] Are proposed and implemented capabilities clearly distinguished?
- [ ] Are limitations and unresolved risks visible?
- [ ] Does FORGE remain independently governed where integration is involved?

A checked box is a review assertion until supporting evidence is linked.

## 13. Current implementation status

This constitution is a normative design document. At the time of writing, the repository has a minimal Antigravity plugin foundation and the initial product vision and development plan.

The following enforcement capabilities have not yet been demonstrated in the repository:
- Trusted host-level human approval integration.
- AiForge runtime authorization and capability enforcement.
- Evidence and claim persistence.
- Independent assurance workflow.
- Automated constitutional compliance tests.
- Full security and recovery test suite.

These limitations are intentional disclosures, not reasons to weaken the principles.

---

## 14. Change history

| Version | Date | Change |
|---|---|---|
| 0.1.0 | 2026-12-06 | Initial constitutional principles, authority boundaries, and enforcement mapping |
