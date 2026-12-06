# Testing, Verification and Assurance Strategy

**Status:** Proposed quality architecture  
**Principle:** A passing test is evidence for a bounded claim, not proof of total correctness.

## 1. Purpose

This strategy defines how AiForge verifies its own implementation and evaluates systems designed through AiForge. It separates developer feedback, automated tests, independent review, security assurance, and release decisions. It also defines how evidence is represented so claims remain proportional to what was actually tested.

## 2. Assurance principles

1. Requirements precede test design.
2. Tests are traceable to requirements, invariants, and risks.
3. Test results include environment, method, version, and artifacts.
4. Independent verification is distinct from author self-report.
5. Negative and failure-path tests are first-class.
6. Security testing is continuous, not a final checkbox.
7. Reproducibility and deterministic fixtures are preferred.
8. Known limitations and residual risks are disclosed.
9. No test suite can establish 100% correctness for a complex system.
10. Human release authority remains explicit.

## 3. Verification levels

| Level | Purpose | Examples |
|---|---|---|
| Static checks | Detect defects without executing behavior | Formatting, lint, type checks, dependency analysis |
| Unit | Verify isolated logic | State transition rules, canonicalization, policy predicates |
| Component | Verify a module with controlled dependencies | Repository, validator, outbox dispatcher |
| Contract | Verify boundary compatibility | MCP schemas, adapter contracts, AF-IR schema |
| Integration | Verify collaborating modules | SQLite + application services |
| Host integration | Verify real Antigravity behavior | Plugin install, MCP discovery, skill load |
| End-to-end | Verify a complete user workflow | Objective to validated architecture plan |
| Security | Challenge trust and attack surfaces | Injection, authorization, path handling |
| Recovery/fault | Verify behavior under interruption | Crash injection, backup restore, outbox replay |
| Independent assurance | Challenge results through separate method | Independent rerun, review, reproducibility check |

## 4. Requirements-to-test traceability

Every material requirement has an ID and at least one verification method or an explicit reason why it cannot be directly tested. Tests link to:
- Requirement or invariant.
- Component and interface.
- Risk/threat ID.
- Test case ID and version.
- Environment and fixture.
- Result and raw evidence.
- Defect or waiver reference where relevant.

A test that is not linked to a requirement may still be useful exploratory testing, but it does not close a requirement by itself.

## 5. Test pyramid and suite organization

Prefer many fast unit tests, a focused set of component/contract tests, fewer integration tests, and a small number of reliable end-to-end host tests. Avoid making every test depend on a live model or external network.

Candidate suites:
- `tests/unit/`
- `tests/contracts/`
- `tests/integration/`
- `tests/security/`
- `tests/recovery/`
- `tests/host/`
- `tests/e2e/`
- `tests/fixtures/`

The actual layout follows the selected runtime and test tooling.

## 6. Determinism and reproducibility

Use fixed fixtures, seeded randomized tests where applicable, pinned dependencies, controlled clocks, and recorded environment metadata. External research and model outputs are nondeterministic; test their parsers, provenance, and policy handling with captured fixtures rather than asserting exact generated prose.

For benchmark or experiment results, record hardware/software environment, dataset/version, parameters, random seeds, baseline, repeated trials, uncertainty, and exclusions. Never compare results from materially different environments without qualification.

## 7. Core invariant test catalogue

At minimum:
- Default-deny authorization.
- Project isolation and resource ownership.
- Immutable evidence and AF-IR revisions.
- Atomic AF-IR publication and compare-and-swap.
- Canonical serialization/hash stability.
- No agent-supplied approval escalation.
- Correct evidence-level transitions.
- Outbox at-least-once delivery and idempotent consumers.
- Artifact staging and orphan reconciliation.
- Legal workflow state transitions.
- Unknown host outcome remains unknown.
- No arbitrary workspace access in Alpha.
- Secrets absent from logs and error messages.
- Schema migration preserves supported historical records.

## 8. Security verification

Map tests to the threat register and include:
- Prompt injection in source documents and repository files.
- Malformed MCP inputs and resource exhaustion.
- Cross-project IDOR-style access.
- Capability scope escalation.
- Approval spoofing and replay.
- Path traversal and symlink attacks.
- SQL injection and unsafe deserialization.
- Dependency compromise and lockfile drift.
- Log/diagnostic secret leakage.
- Backup exposure and data retention.
- Hook failure and host permission boundary assumptions.

Security tests should include both positive controls (expected allowed behavior) and negative controls (expected denial).

## 9. Independent verification

A result is independently verified only when the method is meaningfully separate from the original assertion. Examples:
- Another environment reruns a test from a recorded commit.
- A reviewer inspects the exact artifact and reproduces the issue.
- A separate test harness validates a schema or invariant.
- A release candidate is tested from a clean checkout.

A second model response, repeated assertion, or copied test log is not sufficient by itself. Independence level and limitations must be recorded.

## 10. Evidence levels and result semantics

- `unverified`: assertion or plan without inspectable result.
- `host_reported`: Antigravity reports an action/result.
- `test_evidence`: captured test output and artifacts.
- `independently_verified`: independent rerun/inspection.

Test outcomes include passed, failed, skipped, blocked, inconclusive, and not-run. Skipped or blocked tests do not count as passing. Flaky tests remain visible and are investigated; they are not repeatedly rerun until green and then represented as reliable.

## 11. Quality gates

### Pull request gate
- Formatting/lint/type checks.
- Unit and contract tests.
- Dependency/security checks appropriate to the repository.
- No unexplained failing tests.
- Change summary and risk notes.

### Integration gate
- Component and integration tests.
- Migration and persistence checks.
- MCP contract tests.
- Relevant security tests.

### Release candidate gate
- Full supported test suite.
- Host compatibility smoke tests.
- Backup/restore and recovery checks.
- Threat register review.
- Open defects and residual risks documented.
- Version/changelog and rollback plan.

A gate may be waived only through a recorded, scoped decision by an authorized human; the waiver does not convert a failed test into a pass.

## 12. Defect severity and triage

Classify by impact, exploitability, scope, and recoverability:
- Critical: compromise of authority, data integrity, or severe security boundary.
- High: major user/project impact or exploitable weakness.
- Medium: degraded behavior with bounded workaround.
- Low: minor defect or usability issue.

Severity does not dictate automatic release. Critical and high unresolved issues normally block release unless an explicitly authorized exception is documented with mitigation and expiry.

## 13. Assurance case

For material release claims, maintain:
- Claim: what is asserted.
- Argument: why evidence supports it.
- Evidence: tests, inspections, logs, artifacts.
- Assumptions: conditions under which the claim holds.
- Defeaters: known facts that weaken the argument.
- Residual risk: what remains uncertain.

Do not claim "secure", "correct", "production-ready", or "99% reliable" without a defined scope, method, threshold, and evidence.

## 14. Metrics

Candidate measures include test coverage by requirement, escaped defect rate, flaky test rate, time to detect/regress, security finding age, restore-test success, and independent verification coverage. Coverage percentages are diagnostic; high line coverage is not equivalent to assurance. Numeric targets are set after baseline measurement.

## 15. Acceptance criteria

- Critical invariants have automated tests.
- Requirements and risks map to verification evidence.
- Host integration is tested on actual supported Antigravity versions.
- Failure and recovery paths are tested.
- Evidence trust levels cannot be self-promoted.
- Release claims have an inspectable assurance case.
- Known limitations and residual risks are published.

## 16. Current status

This strategy defines intended verification practice. It does not assert that test suites, security gates, host tests, coverage targets, or independent assurance are already implemented.
