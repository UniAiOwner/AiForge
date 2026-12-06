# AiForge — Product Vision & Foundational Direction

> **The Intelligence Systems Foundry**
>
> **Antigravity Executes. AiForge Engineers. Human Decides.**

- **Document ID:** AIF-DOC-001
- **Status:** Foundational proposal
- **Version:** 0.1.0
- **Last updated:** 2026-12-06
- **Scope:** Product intent, boundaries, principles, target capabilities, and long-term direction
- **Implementation status:** This document describes intended direction. It is not evidence that the capabilities below exist.

---

## 1. Executive vision

AiForge is a specialist intelligence-engineering capability for Google Antigravity. Its purpose is to help humans and Antigravity research, invent, design, architect, evaluate, secure, and responsibly evolve intelligent systems.

The intended scope is broader than building applications that call language models. AiForge should support the engineering of diverse intelligence paradigms: language-model-based systems, symbolic and rule-based systems, causal and probabilistic systems, search and optimization, cognitive architectures, distributed and hybrid systems, and future paradigms that can be specified and evaluated.

AiForge is not intended to become a second general-purpose coding agent or a replacement for Antigravity. It contributes structured methods, specialist workflows, domain knowledge, engineering contracts, governance, and assurance. Antigravity remains the primary agent and execution environment. The human remains the final authority for consequential decisions.

The long-term ambition is to make complex intelligence-system development more rigorous, explainable, testable, reproducible, and responsibly evolvable.

## 2. Mission

To turn ambitious ideas about intelligent systems into research-grounded, explicitly specified, architecturally coherent, testable, and responsibly engineered systems — while preserving human authority and distinguishing evidence from assumption.

## 3. What AiForge is

AiForge is:

1. **An intelligence-engineering foundry** — a disciplined environment for turning problems and hypotheses into evaluated system designs.
2. **A specialist Antigravity capability** — a plugin-first package of skills, policies, MCP-accessible services, and structured workflows.
3. **A research-to-engineering bridge** — connecting sources, claims, requirements, architecture, implementation plans, and verification evidence.
4. **A paradigm-aware engineering system** — not assuming that every intelligence problem requires an LLM, neural network, or agent swarm.
5. **An assurance-oriented system** — making uncertainty, provenance, limitations, risks, and verification status visible.
6. **A human-governed system** — supporting decisions without silently taking authority away from people.

## 4. What AiForge is not

AiForge must not:

- Replace Antigravity's native agent, editor, terminal, browser, repository, build, or test capabilities.
- Claim control over host actions that Antigravity's own permission and execution boundaries govern.
- Become an unrestricted autonomous agent with broad implicit permissions.
- Treat an LLM response, agent assertion, generated citation, or plausible explanation as verified evidence.
- Assume that intelligence means an LLM, or that adding agents automatically improves a system.
- Claim novelty without prior-art research and a stated comparison method.
- Claim AGI, consciousness, general intelligence, perfect security, or guaranteed correctness without defensible operational definitions and independent evidence.
- Hide failed experiments, contradictory evidence, uncertainty, or known limitations.
- Make FORGE an internal implementation detail or silently merge its identity and governance into AiForge.

## 5. Operating model and authority

The governing relationship is:

| Actor | Responsibility | Authority boundary |
|---|---|---|
| Human | Defines goals, constraints, priorities, and consequential decisions | Final authority |
| Antigravity | Primary agent; performs authorized research and host-side execution using its native capabilities | Governed by host permissions and user instructions |
| AiForge | Provides specialist intelligence-engineering workflows, structured contracts, policy checks, and evidence assessment | Cannot override human decisions or Antigravity host permissions |
| External tools and models | Supply information or bounded capabilities through explicit integrations | Untrusted until validated for the intended use |

### 5.1 Responsibility flow

```text
Human intent and decisions
          |
          v
     Antigravity  <------>  Host tools and workspace
          |
          | structured requests, context and evidence
          v
       AiForge
          |
          +--> Research and provenance
          +--> Requirements and architecture
          +--> Intelligence-system design
          +--> Risk and governance assessment
          +--> Plans and verification criteria
          |
          v
  Structured engineering outputs
          |
          v
     Antigravity executes
          |
          v
 Evidence returned to AiForge
          |
          v
 Assessment and human review
```

This is a responsibility model, not a claim that every integration path has already been implemented.

### 5.2 Host boundary

AiForge may enforce policy over its own tools, services, data, and state transitions. It must not claim that it can universally block or authorize Antigravity's separate native tools. Host-side execution remains subject to Antigravity's permissions, policies, and sandbox.

Hooks and plugin instructions may provide defense-in-depth, but must not be represented as the sole security boundary.

### 5.3 Human approval

An approval record is trustworthy only when it is connected to a demonstrated, trusted human-confirmation mechanism. An agent-supplied `approved=true`, a generated message, or an MCP argument is not proof of human approval.

Until a trusted approval channel is implemented and verified, consequential actions requiring approval must remain pending external confirmation. AiForge must not fabricate an approval experience or silently promote a pending request to approved.

## 6. Product outcomes

AiForge should help a user move through the following outcomes:

1. Clarify the problem, intended outcome, and success criteria.
2. Discover relevant research, prior art, constraints, and unknowns.
3. Separate source material, claims, assumptions, hypotheses, and decisions.
4. Compare viable intelligence paradigms and justify the selected approach.
5. Translate the chosen direction into explicit requirements and architecture.
6. Define interfaces, data contracts, dependencies, and trust boundaries.
7. Produce an implementation plan that Antigravity can execute.
8. Define experiments, tests, benchmarks, and independent verification criteria.
9. Assess evidence and report what is verified, unverified, failed, or unresolved.
10. Propose controlled improvements without self-authorizing consequential changes.

## 7. Long-term capability pillars

The following pillars describe the intended product capability space. They are a strategic map, not a commitment to implement every subsystem in the first release.

### P01 — Intelligence Systems

Design and evaluate systems across multiple paradigms.

Potential capabilities:
- Intelligence paradigm and capability registry
- LLM and model adapter contracts
- Symbolic and rule-based reasoning design
- Causal and probabilistic reasoning design
- Search, planning, and optimization methods
- Hybrid and distributed intelligence architectures
- Capability and task-fit evaluation

### P02 — Research & Knowledge

Build a traceable foundation for engineering decisions.

Potential capabilities:
- Literature, paper, documentation, repository, and patent research
- Evidence and source provenance
- Claim, assumption, and contradiction management
- Knowledge graph and structured knowledge
- Freshness and source-quality assessment

### P03 — Invention & Discovery

Support disciplined exploration of new approaches.

Potential capabilities:
- Problem decomposition and first-principles analysis
- Hypothesis generation and comparison
- Cross-domain synthesis
- Prior-art and novelty analysis
- Algorithm and design-space exploration
- Feasibility and falsification planning

### P04 — Architecture & Specification

Translate validated understanding into explicit system designs.

Potential capabilities:
- Requirements and constraint modeling
- System and cognitive architecture
- Distributed systems, data, and interface design
- Dependency and contract analysis
- AiForge Intermediate Representation (AF-IR)
- Architecture consistency and feasibility checks

### P05 — Engineering Intelligence

Prepare high-quality implementation work for Antigravity.

Potential capabilities:
- Engineering plans and task decomposition
- Repository understanding and change-impact analysis
- Build, integration, and migration planning
- Code and algorithm design review
- Implementation review guidance

Antigravity performs the actual workspace and repository edits, terminal operations, builds, and tests using its authorized native capabilities.

### P06 — Experimentation & Assurance

Make system claims testable.

Potential capabilities:
- Experiment and benchmark design
- Simulation coordination
- Independent test evaluation
- Formal-verification adapters where appropriate
- Adversarial and robustness evaluation
- Statistical analysis and release assurance

### P07 — Security & Trust

Make security and authority explicit throughout engineering.

Potential capabilities:
- Threat modeling and trust-boundary analysis
- Capability and risk policy
- Identity and provenance contracts
- Supply-chain and artifact-integrity checks
- Security review, incident learning, and recovery planning

### P08 — Evolution & Meta-Engineering

Improve systems through controlled, evidence-backed change.

Potential capabilities:
- Capability-gap and architecture analysis
- Optimization and upgrade proposals
- Regression and compatibility evaluation
- Versioning and migration planning
- Evolution proposal and review lifecycle
- Explicit integration boundary for FORGE

## 8. Cross-cutting foundations

These concerns apply across all pillars:

- **Governance:** human authority, risk classification, approval provenance, policy decisions, and auditability.
- **Memory and knowledge infrastructure:** working context, episodic records, semantic knowledge, procedural guidance, and research provenance.
- **Runtime and integration:** Antigravity plugin integration, MCP interfaces, model/tool adapters, local persistence, and compute boundaries.
- **Observability and reliability:** structured events, diagnostics, traceability, backup, recovery, and reproducibility.

Cross-cutting foundations should be implemented only when a concrete vertical workflow requires them. They are not a reason to create empty packages or premature microservices.

## 9. FORGE relationship

FORGE is a distinct architecture and research initiative with its own identity, principles, and governance. AiForge may provide an explicit integration adapter when a concrete use case and stable contract exist.

The integration must:
- Preserve FORGE's independent identity and value constraints.
- Use explicit, versioned interfaces.
- Avoid circular dependencies.
- Avoid granting either system implicit authority over the other.
- Be independently testable and removable.

FORGE integration is not an Alpha prerequisite.

## 10. Foundational engineering principles

1. **Evidence before claims:** every material claim has a traceable basis or is explicitly marked as an assumption.
2. **Human authority:** consequential decisions remain with the human.
3. **Least privilege:** capabilities are narrow, explicit, and granted only when needed.
4. **Secure by design:** trust boundaries, untrusted inputs, and failure modes are modeled early.
5. **Paradigm neutrality:** choose methods based on the problem and evidence, not fashion.
6. **Reproducibility:** preserve inputs, versions, configurations, and results needed to repeat evaluations.
7. **Independent verification:** the system that proposes a result should not be the only authority validating it.
8. **Failure transparency:** failed, partial, stale, and contradictory results remain visible.
9. **Explicit contracts:** interfaces, schemas, ownership, and lifecycle transitions are documented and validated.
10. **Smallest sufficient architecture:** prefer a modular monolith and proven vertical slices before distributed services.
11. **Controlled evolution:** proposals, evaluation, approval, implementation, and verification are separate stages.
12. **No impossible guarantees:** security, correctness, novelty, and intelligence claims require operational definitions and evidence.

## 11. Product quality attributes

AiForge should be engineered toward the following qualities:

| Quality | Intended property | Evidence expected |
|---|---|---|
| Correctness | Outputs satisfy explicit contracts and constraints | Schema, invariant, and behavior tests |
| Traceability | Decisions connect to sources, claims, and revisions | Provenance and audit inspection |
| Security | AiForge-owned boundaries enforce least privilege | Threat tests and policy tests |
| Reliability | State survives expected failures and restarts | Recovery and fault-injection tests |
| Reproducibility | Evaluations can be repeated with recorded inputs | Reproduction runs |
| Interoperability | Host integration uses documented, versioned interfaces | Real Antigravity integration tests |
| Maintainability | Modules have clear ownership and bounded dependencies | Architecture checks and review |
| Usability | Workflows make next actions and uncertainty clear | Task-based user evaluation |

These are target qualities. No quality is considered achieved solely because it appears in this table.

## 12. Initial product strategy

AiForge should begin as a **plugin-first modular monolith with a local MCP service**, subject to an initial runtime feasibility spike.

- Native Antigravity plugin packaging is the first-class integration surface.
- MCP is the structured interface between Antigravity and AiForge services.
- Domain logic remains in-process initially.
- Persistent writable data belongs under the host-provided plugin data directory, not the read-only plugin installation directory.
- SQLite is the initial local persistence candidate, subject to recovery and concurrency tests.
- No arbitrary workspace filesystem access is required for the first vertical slice.
- No general-purpose execution engine is required in Alpha.
- Node/TypeScript and Python MCP prototypes must be compared in the real host before the runtime is frozen.
- A Python specialist compute adapter may be added later if justified by a concrete workload.

## 13. First proof of value

The first meaningful proof should demonstrate an end-to-end **idea-to-engineering-plan workflow**.

Example input: "Design an offline-first intelligent research and knowledge system."

Expected outputs:
1. Problem definition and success criteria.
2. Research evidence with source provenance.
3. Claims, assumptions, contradictions, and open questions.
4. Requirements and constraints.
5. A versioned AF-IR document.
6. An architecture model with explicit dependencies and interfaces.
7. Security and trust-boundary assessment.
8. An implementation plan with acceptance criteria.
9. A verification and experiment plan.
10. A clear list of unresolved decisions and required human reviews.

Antigravity then performs any authorized implementation work. AiForge records and evaluates returned evidence without misrepresenting agent assertions as independent verification.

## 14. Success definition

AiForge is successful when it measurably improves the quality and trustworthiness of intelligent-system engineering work.

Success is demonstrated by:
- Fewer untraceable assumptions and unsupported claims.
- Clearer requirements and architecture contracts.
- Earlier discovery of feasibility, security, and integration risks.
- Reproducible experiments and evaluations.
- Better separation of proposals, decisions, implementation, and verification.
- Reliable Antigravity integration without duplicating its core execution role.
- Human reviewers having enough evidence and context to make informed decisions.

Success is not measured by the number of agents, tools, modules, lines of code, or grand claims.

## 15. Explicit non-goals for the initial release

- Building a standalone general-purpose agent platform.
- Replacing Antigravity's native tools.
- Running arbitrary commands or modifying arbitrary workspace files through AiForge.
- Building a distributed microservice fleet.
- Implementing every capability pillar.
- Creating a generic workflow engine before concrete workflows justify it.
- Claiming autonomous self-improvement or self-upgrade.
- Implementing direct model-provider integrations before host integration and requirements are proven.
- Integrating FORGE before a specific, testable adapter contract is justified.

## 16. Relationship to the development plan

The implementation sequence, milestones, gates, and acceptance criteria are defined in [Development Plan](./02-DEVELOPMENT-PLAN.md).

The plan may evolve as experiments produce evidence. Changes to product boundaries, authority, or foundational principles require explicit review rather than silent drift.

---

## 17. Current implementation truth

As of this document version, the repository contains a minimal Antigravity plugin foundation:
- Plugin manifest
- Agent operating rules
- Foundation skill
- Git ignore rules

The repository does **not yet** contain the AiForge MCP service, domain runtime, AF-IR implementation, persistence layer, or end-to-end proof workflow. Antigravity installation, strict plugin validation, and live MCP communication have not been demonstrated in this repository's verification record.

This section must be updated only when corresponding changes and evidence exist.
