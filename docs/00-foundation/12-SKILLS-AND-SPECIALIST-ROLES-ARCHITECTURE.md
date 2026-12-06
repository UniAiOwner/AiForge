# Skills and Specialist Roles Architecture

**Status:** Proposed architecture for progressive capability loading  
**Primary rule:** Skills guide work; they do not grant authority.

## 1. Purpose

AiForge skills package repeatable intelligence-engineering methods, domain knowledge, checklists, and output contracts for Antigravity. Specialist roles focus analysis from a defined perspective. Neither skills nor roles are independent execution authorities, security principals, or substitutes for human judgment.

## 2. Skill model

A skill is a versioned, discoverable capability unit containing:
- Unique name and concise description.
- Trigger conditions and non-trigger conditions.
- Scope and prerequisites.
- Required inputs and expected outputs.
- Procedure and decision criteria.
- Evidence requirements.
- Safety constraints and prohibited actions.
- References and examples.
- Optional helper scripts with explicit trust and execution requirements.
- Tests and maintenance metadata.

Native Antigravity skill files use the documented `SKILL.md` structure and required frontmatter. Additional AiForge metadata may live in a separate manifest if supported; do not add undocumented frontmatter fields and assume the host understands them.

## 3. Skill lifecycle

`Discover → Route → Evaluate → Compose → Authorize → Invoke → Verify → Learn`

1. Discover candidate skills by name, description, tags, and capability metadata.
2. Route the task to a small candidate set.
3. Evaluate suitability, prerequisites, conflicts, freshness, and risk.
4. Compose only relevant instructions/references within a context budget.
5. Check whether the requested operation is permitted; skill selection itself grants no capability.
6. Invoke through Antigravity's supported skill mechanism.
7. Verify outputs against the skill's acceptance criteria.
8. Record feedback and failure signals for future curation.

A skill must not be loaded solely because its name matches one token in the request. Routing considers intent, task type, project domain, dependencies, exclusions, and required outputs.

## 4. Discovery and routing

The first router can be deterministic and explainable:
- Exact skill identity and declared aliases.
- Capability tags and task taxonomy.
- Required inputs and available context.
- Project and artifact compatibility.
- Prerequisite satisfaction.
- Explicit exclusions.
- Freshness and version compatibility.
- Risk and required reviewer role.

Token overlap may be a retrieval hint, not the final decision. The router returns candidate skills, match rationale, missing prerequisites, and confidence/uncertainty. Ambiguous cases should ask Antigravity or the human for clarification rather than silently choose a risky skill.

## 5. Evaluation and composition

A candidate is evaluated for:
- Relevance to task intent.
- Compatibility with the active project and schema versions.
- Quality and freshness of references.
- Conflicts with other selected skills.
- Output contract completeness.
- Context cost.
- Risk and trust level of scripts or external content.

Composition is progressive: load core operating principles, then the chosen skill, then only references needed for the current stage. Never preload the full library by default. Track which skill version and reference set informed a result.

## 6. Skill trust and scripts

A script is executable code and must not be trusted because it resides in a skill directory. Review scripts as supply-chain artifacts:
- Inspect source and declared purpose.
- Pin dependencies.
- Avoid network access unless necessary and approved.
- Restrict filesystem scope.
- Bound CPU, memory, time, and output.
- Validate inputs and outputs.
- Record hashes and versions.
- Prefer Antigravity's authorized execution path for actions requiring host tools.

AiForge Alpha should avoid arbitrary helper-script execution until a secure, tested execution contract exists. Read-only reference material is preferred initially.

## 7. Skill taxonomy

Initial domains:
- Intelligence systems: model/paradigm evaluation, symbolic/causal/probabilistic methods.
- Research: literature, technical docs, repositories, provenance.
- Invention: problem framing, hypotheses, design-space exploration.
- Architecture: requirements, system decomposition, interfaces, AF-IR.
- Engineering: implementation planning, repository analysis, migrations.
- Experimentation: benchmark design, reproducibility, statistical analysis.
- Security: threat modeling, secure design, supply-chain review.
- Assurance: test strategy, independent verification, release assessment.
- Evolution: capability gap analysis and controlled upgrade proposals.

The taxonomy is a discovery structure, not a requirement to implement every domain in Alpha.

## 8. Specialist role profiles

Candidate bounded roles:
- **AiForge Architect:** translates goals and constraints into architecture and AF-IR.
- **Research Specialist:** finds and assesses evidence, source quality, and contradictions.
- **Intelligence Architect:** evaluates computational paradigms and cognitive system composition.
- **Invention Specialist:** develops hypotheses and compares design alternatives.
- **Systems Architect:** analyzes interfaces, data, distribution, and operational qualities.
- **Security Auditor:** independently challenges trust boundaries, threats, and mitigations.
- **Experiment Evaluator:** assesses methodology, reproducibility, and results.
- **Assurance Auditor:** checks acceptance evidence and release claims.

Each profile specifies purpose, allowed scope, required inputs, output schema, evidence standard, conflict-of-interest notes, and prohibited authority. Roles do not possess broad tool permissions by default. Antigravity remains the primary agent orchestrating their use.

## 9. Role independence and review

When an independent review is required, the reviewer should not merely repeat the authoring role's conclusions. Independence may require separate context, distinct method, blind evaluation, or rerun evidence depending on the claim. A second generated opinion is not automatically independent verification.

## 10. Skill and role versioning

Version skills independently. Record skill version, content hash, host compatibility, dependencies, references, and deprecation status. Breaking output-contract changes require a major version. Retired skills remain identifiable in historical provenance but are not selected for new work.

## 11. Feedback and learning

Feedback may include success/failure, missing prerequisites, user correction, outdated references, and evaluation outcomes. Learning updates routing metadata or proposes skill revisions; it must not silently rewrite policy, constitution, or security rules. Skill improvement is reviewed and versioned.

## 12. Quality gates

A skill is publishable when:
- Purpose and triggers are precise.
- Inputs/outputs are explicit.
- Procedure is reproducible.
- Safety constraints are stated.
- References are attributable and current enough.
- Examples cover normal and failure paths.
- Tests validate expected behavior.
- No undocumented host capability is assumed.
- Scripts, if any, receive separate security review.

## 13. Alpha scope

Alpha begins with a small set of high-value skills: foundation, research/evidence capture, requirements/architecture, AF-IR validation, implementation planning, and assurance review. Specialist profiles can be concise role instructions rather than separate autonomous agents. Add more only when an end-to-end workflow proves the need.

## 14. Acceptance criteria

- Skill discovery returns explainable candidates.
- Only relevant skill content is composed.
- Skill selection does not grant permissions.
- Untrusted references and scripts are handled safely.
- Skill versions are recorded in workflow provenance.
- Specialist roles have bounded scope and explicit output contracts.
- A real Antigravity host demonstrates skill discovery/loading.

## 15. Current status

The repository contains a foundation skill. The broader taxonomy, router, lifecycle, role profiles, and quality gates are proposed and require implementation and host verification.
