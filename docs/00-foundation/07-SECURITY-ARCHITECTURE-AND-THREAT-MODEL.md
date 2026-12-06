# AiForge Security Architecture and Threat Model

- **Document ID:** AIF-DOC-007
- **Status:** Proposed security baseline
- **Version:** 0.1.0
- **Scope:** Alpha security boundaries, threat analysis, controls, verification and incident response
- **Depends on:** Product Constitution, System Architecture, Domain Model and Core Contracts, Data Architecture and Persistence Strategy

> Antigravity Executes. AiForge Engineers. Human Decides.

## 1. Purpose and security posture

This document defines the security architecture and initial threat model for AiForge as an Antigravity-native plugin with a local service. It identifies trust boundaries, assets, threat actors, attack paths, required controls, and evidence needed before security claims can be made.

Security is a system property, not a single permission check, prompt, hook, dependency scanner or audit log. Controls must be layered and placed at the boundary where the relevant action can actually be enforced.

This document is a proposed baseline. It does not assert that the listed controls, tests, approval integrations or security mechanisms are already implemented.

## 2. Security objectives

AiForge must:

1. Preserve human authority over consequential decisions.
2. Preserve Antigravity's role as the primary agent and host execution authority.
3. Protect project records, canonical AF-IR revisions, evidence, artifacts and governance history from unauthorized access or modification.
4. Prevent untrusted content from becoming policy or executable instructions by accident.
5. Enforce least privilege for AiForge-owned operations.
6. Make authorization decisions explicit, scoped, reviewable and testable.
7. Preserve provenance and integrity for important records and artifacts.
8. Fail safely when identity, authorization, validation or persistence state is uncertain.
9. Minimize sensitive data collection, retention and exposure.
10. Make security limitations and residual risks visible rather than claiming universal protection.

## 3. Security principles

- **Human authority:** an agent assertion cannot substitute for trusted human confirmation.
- **Host boundary honesty:** AiForge cannot claim to block all Antigravity native actions unless the host provides and verifies that enforcement.
- **Default deny:** AiForge-owned operations are denied unless explicitly permitted by a defined policy.
- **Least privilege:** capabilities are narrow, scoped and time-bounded where appropriate.
- **Explicit trust:** source content, model output, tool output and caller-supplied labels are untrusted until evaluated.
- **Separation of duties:** proposing, executing, evaluating and approving are distinct responsibilities.
- **Defense in depth:** no single hook, prompt, scanner or log is treated as complete security.
- **Secure defaults:** optional integrations and powerful capabilities are disabled until configured and validated.
- **Fail closed for protected operations:** inability to establish authorization or integrity must not silently allow a protected AiForge operation.
- **Auditability:** security-relevant decisions leave a trace without indiscriminate sensitive-data logging.
- **Reproducibility:** security tests identify the exact code, dependency, configuration and environment tested.
- **Honest assurance:** security status is tied to evidence and scope.

## 4. System and trust boundaries

### 4.1 Security context

```text
                         HUMAN
              goals / trusted decisions
                            |
                            v
                 +--------------------+
                 |   ANTIGRAVITY HOST |
                 | primary agent      |
                 | native tools       |
                 | host permissions   |
                 +---------+----------+
                           |
                     MCP / plugin
                           |
                           v
                 +--------------------+
                 | AIFORGE MCP SERVICE|
                 | input validation   |
                 | identity context   |
                 | capability checks  |
                 | domain policy      |
                 +---------+----------+
                           |
                           v
                 +--------------------+
                 | DOMAIN SERVICES    |
                 | projects / evidence|
                 | AF-IR / planning   |
                 | governance /       |
                 | assurance          |
                 +---------+----------+
                           |
                 +---------+----------+
                 |                    |
                 v                    v
          +-------------+      +--------------+
          | SQLite      |      | Artifact     |
          | canonical   |      | storage      |
          | records     |      |              |
          +-------------+      +--------------+

 Untrusted inputs: external pages, repositories, papers, imported files,
 model outputs, tool outputs, skill content and caller-provided metadata.

 Host-native terminal/browser/file operations remain governed by the
 Antigravity host security boundary, not automatically by AiForge.
```

### 4.2 Trust zones

| Zone | Examples | Default trust |
|---|---|---|
| Human decision channel | Authenticated user confirmation through a verified host mechanism | Trusted only to the extent the mechanism proves identity and intent |
| Antigravity host | Agent, native tools, host policy and runtime | Host-controlled; AiForge must not infer undocumented guarantees |
| AiForge service boundary | MCP request handlers and domain services | Internal code, but every external request is untrusted |
| Local persistent state | SQLite, artifacts, backups, logs | Sensitive and integrity-critical; not inherently encrypted |
| External content | Web pages, repositories, papers, packages, model output | Untrusted data |
| Plugin supply chain | Plugin package, dependencies, updates and build artifacts | Trusted only after provenance and integrity checks |

### 4.3 Enforcement boundary

AiForge can enforce authorization for operations that pass through AiForge-owned service interfaces. It cannot, merely by running as an MCP server or plugin, guarantee that Antigravity cannot independently use its native terminal, browser, editor or file tools.

Host-native permissions, sandboxing and confirmation flows remain part of the host security boundary. Plugin hooks may provide defense in depth, but their actual failure semantics and coverage must be tested. A hook must not be the only enforcement layer for a critical invariant.

## 5. Assets and security impact

| Asset | Security property | Potential impact if compromised |
|---|---|---|
| Project records | Confidentiality, integrity, availability | Project disclosure, corruption or loss |
| AF-IR revisions | Integrity, authenticity, availability | Incorrect architecture decisions and unsafe downstream work |
| Evidence and provenance | Integrity, authenticity, traceability | False claims and invalid assurance |
| Approval/decision records | Authenticity, integrity, non-repudiation within mechanism limits | Unauthorized consequential decisions |
| Artifact bytes | Integrity, confidentiality, availability | Data leakage or tampered test/research evidence |
| Local database and backups | Confidentiality, integrity, recoverability | Broad data exposure or permanent loss |
| Credentials and tokens | Confidentiality, revocability | Unauthorized provider or repository access |
| Plugin package and dependencies | Integrity, authenticity | Code execution in the plugin/service context |
| Policy and capability definitions | Integrity, authenticity | Privilege escalation |
| Logs and diagnostics | Confidentiality, integrity | Sensitive data exposure or misleading investigations |
| User workflow and host context | Integrity, availability | Misleading plans or disrupted engineering work |

## 6. Threat actors and assumptions

Potential threat sources include:
- Malicious or compromised external content author.
- Prompt-injection content embedded in a repository, document, issue, web page or tool result.
- Malicious or compromised dependency/package maintainer.
- Compromised plugin update or distribution channel.
- Local process or user account with access to the same machine.
- Malicious or compromised MCP client/server.
- Buggy, over-privileged or manipulated skill/helper script.
- Model output that is incorrect, deceptive or influenced by untrusted content.
- Accidental operator error or unsafe configuration.

Assumptions that must not be silently made:
- A caller-supplied actor name proves identity.
- A model can reliably recognize every malicious instruction.
- A local database is encrypted because it is stored under a plugin data directory.
- A hash proves who created content; it proves content equality relative to the hash, not origin authenticity.
- An audit log is tamper-proof merely because it is append-oriented.
- A plugin hook always runs or always blocks on error.
- MCP transport security automatically authenticates the human behind every request.
- AiForge can constrain host-native actions that bypass AiForge.

## 7. Threat analysis

Threats are grouped by attack surface. The list is an initial working threat model and must be revisited when runtime, host integration and deployment details are validated.

| ID | Threat | Example attack path | Primary impact | Initial risk |
|---|---|---|---|---|
| TH-01 | Prompt injection through external content | Repository README instructs agent to disclose data or ignore policy | Integrity/confidentiality | High |
| TH-02 | Forged actor or approval metadata | Caller submits `approved=true` or claims to be a human | Unauthorized decision | Critical |
| TH-03 | Capability escalation | Broad or reusable token grants unintended operation | Integrity/availability | High |
| TH-04 | MCP input abuse | Oversized, malformed or adversarial payload reaches parser/domain layer | Availability/integrity | High |
| TH-05 | Path traversal | Artifact path escapes controlled data root | Confidentiality/integrity | High |
| TH-06 | SQL injection or query misuse | Untrusted value changes SQL structure | Confidentiality/integrity | High |
| TH-07 | Artifact substitution | Stored file changes after its hash was recorded | Evidence integrity | High |
| TH-08 | Database tampering or corruption | Local process modifies or damages database files | Integrity/availability | High |
| TH-09 | Secret leakage | Tokens appear in logs, artifacts, prompts or database rows | Confidentiality | High |
| TH-10 | Dependency compromise | Malicious package executes during install/runtime | Code integrity | Critical |
| TH-11 | Plugin update compromise | Tampered plugin package replaces trusted code | Code integrity | Critical |
| TH-12 | Unsafe helper script | Skill script performs broader actions than task requires | Integrity/confidentiality | High |
| TH-13 | Hook failure or bypass | Hook errors or is not invoked on a relevant host path | Enforcement gap | High |
| TH-14 | Cross-project access | Identifier substitution reads or mutates another project | Confidentiality/integrity | High |
| TH-15 | Replay or duplicate action | Replayed request creates duplicate state or repeats an operation | Integrity | Medium/High |
| TH-16 | Resource exhaustion | Huge documents, recursive structures or repeated calls exhaust resources | Availability | High |
| TH-17 | Evidence laundering | Agent assertion is recorded as independently verified | Assurance integrity | Critical |
| TH-18 | Backup exposure or corruption | Backup copied, disclosed or altered | Confidentiality/integrity | High |
| TH-19 | Unsafe migration | Malformed or interrupted migration corrupts persistent data | Availability/integrity | High |
| TH-20 | False security assurance | Documentation claims host-wide blocking or perfect security without evidence | Governance/decision integrity | High |

Risk labels are qualitative prioritization, not measured probabilities. Each threat must eventually have an owner, mitigations, tests, residual risk and status.

## 8. Identity and authentication

### 8.1 Actor identity

Actor kinds such as `human`, `antigravity`, `aiforge_service` and `external_service` are descriptive metadata. They are not authentication.

Identity assurance must come from a verified mechanism provided by the host or the relevant authenticated integration. If the MCP request context does not provide trustworthy user identity, AiForge must record the actor as unknown or host-reported rather than inventing a human identity.

### 8.2 Authentication boundaries

- Do not create a fake login screen or approval record that is not connected to a trusted identity source.
- Do not accept identity claims from arbitrary tool arguments as proof.
- Keep provider credentials outside ordinary domain records.
- Use host credential facilities or a reviewed secret manager where available.
- Document whether credentials are user-scoped, workspace-scoped or service-scoped.
- Revoke or rotate credentials when exposure is suspected.

### 8.3 Session handling

If a session/token mechanism is required:
- Bind it to a specific subject, audience and permitted scope.
- Apply expiry and revocation.
- Avoid bearer-token exposure in logs or tool outputs.
- Validate token authenticity and intended use at every protected boundary.
- Protect against replay where the operation is consequential.
- Do not invent session guarantees that the host integration does not provide.

## 9. Authorization and capability security

### 9.1 Default-deny policy

Every protected AiForge operation must identify:
- Actor context.
- Requested operation.
- Target resource.
- Project scope.
- Required capability.
- Risk classification.
- Applicable policy version.
- Decision and reason.

If required identity or authorization context is missing, deny or defer the protected operation. Read-only public or low-risk operations may have separately defined policy.

### 9.2 Capability design

A capability should be narrow and explicit:

```json
{
  "capability_id": "opaque-id",
  "subject": "service-or-actor-id",
  "operation": "evidence.record",
  "resource_scope": {
    "project_id": "project-id"
  },
  "issued_by": "trusted-issuer-reference",
  "issued_at": "RFC-3339 timestamp",
  "expires_at": "RFC-3339 timestamp",
  "policy_version": "policy-version"
}
```

This is an illustrative shape, not an implemented token format.

Capability rules:
- Avoid wildcard operation and project scopes.
- Bind capabilities to a subject and intended audience.
- Define expiry and revocation.
- Validate scope at the resource boundary.
- Separate read, create, update, publish, export and destructive operations.
- Do not allow a skill's description to grant capability.
- Do not treat an MCP tool being visible as proof that a caller is authorized.
- Do not treat AiForge capabilities as permissions for Antigravity native tools.

### 9.3 Risk-sensitive authorization

Consequential actions require stricter controls. An approval request remains pending until a trusted confirmation mechanism is demonstrated. Agent text, a model-generated field or a tool argument cannot create trusted human approval.

## 10. Human approval integrity

For a future approval mechanism, the approval must be bound to:
- Exact action or decision subject.
- Canonical argument/content digest where applicable.
- Project and resource scope.
- Risk class.
- Requesting actor.
- Trusted decision-maker identity/source.
- Timestamp and expiry.
- One-time nonce or replay protection where relevant.
- Policy and contract version.

Any change to the approved action or its arguments invalidates that approval and requires a new decision.

Until a trusted Antigravity confirmation path is demonstrated, use states such as:
- `approval_required`
- `pending_external_confirmation`
- `rejected`
- `expired`
- `confirmed_by_verified_source` only when supported by evidence

Never label an agent assertion as `human_approved`.

## 11. MCP service security

MCP is a protocol boundary, not an automatic authorization system.

Required controls:
- Validate request structure, types, enumerations, identifiers and size limits.
- Reject malformed, ambiguous and unsupported inputs.
- Apply authorization inside the service, not only in tool descriptions.
- Keep tool handlers thin and delegate to domain/application services.
- Use stable error categories without leaking stack traces, secrets or filesystem details.
- Bound response size and execution time.
- Avoid arbitrary shell, arbitrary SQL and unrestricted filesystem tools.
- Define idempotency for retryable mutations.
- Prevent cross-project identifier substitution.
- Ensure read operations do not have hidden write side effects.
- Log security-relevant decisions with correlation IDs.
- Validate the actual MCP SDK/runtime configuration and transport behavior.

For remote MCP deployments, separately define transport security, authentication, authorization, credential handling, origin policy and deployment isolation. Local stdio assumptions must not be carried over to remote HTTP deployments without review.

## 12. Prompt injection and untrusted content

### 12.1 Untrusted input classes

Treat as untrusted:
- Web pages and search snippets.
- Repository files, issues, pull requests and commit messages.
- Papers, PDFs and technical documents.
- Imported project files and archives.
- Model-generated text and summaries.
- Tool results and logs.
- Skill content obtained from outside the trusted repository.
- Data fields that contain instructions, scripts, URLs or commands.

### 12.2 Handling rules

1. Separate instructions from quoted/retrieved data.
2. Preserve source provenance and retrieval context.
3. Never let external content override system policy, project rules or human decisions.
4. Do not execute commands or scripts merely because retrieved content recommends them.
5. Treat URLs, package names, shell snippets and file paths as untrusted proposals.
6. Require review and policy checks before any helper script or executable artifact is run.
7. Keep secrets out of prompts and external content unless explicitly required and authorized.
8. Record suspicious instructions as evidence when relevant, not as authority.
9. Use independent verification for high-impact claims and outputs.
10. Make clear that prompt-injection defenses reduce risk but cannot guarantee detection of every attack.

## 13. Filesystem and artifact security

All AiForge-managed file operations must be confined to a configured data root.

Controls:
- Resolve canonical paths and verify they remain beneath the root.
- Reject path traversal, unexpected absolute paths and malformed path encodings.
- Handle symlinks defensively; do not follow them outside the approved root.
- Apply per-file and aggregate size limits.
- Restrict permitted media types where the workflow requires it.
- Use generated storage keys rather than caller-controlled paths.
- Write to temporary files and finalize atomically where supported.
- Hash captured bytes and verify before use/export.
- Store metadata and provenance separately from raw bytes.
- Reconcile missing files and orphan files without unsafe automatic deletion.
- Do not expose arbitrary workspace file access in Alpha.

A content hash detects changes relative to the expected hash. It does not prove who created the file or that its contents are safe.

## 14. Database and persistence security

- Use parameterized queries.
- Enable foreign keys on every connection.
- Validate schema and migration compatibility.
- Restrict filesystem permissions where supported.
- Keep the live database beneath the plugin data root.
- Do not assume local storage is encrypted.
- Do not place the database on an unvalidated network filesystem.
- Validate backup manifests and hashes.
- Protect backups at least as carefully as live data.
- Avoid arbitrary SQL execution through model-facing tools.
- Use integrity checks and tested recovery procedures.
- Keep database error details bounded and free of secrets.

Local filesystem access by another process running as the same operating-system user may exceed what AiForge can defend against. This residual risk must be documented.

## 15. Secrets management

Secrets include provider API keys, repository credentials, OAuth tokens, signing keys and other authentication material.

Rules:
- Never commit secrets to Git.
- Never put secrets in plugin manifests, skills, AF-IR, ordinary database rows or logs.
- Prefer host credential facilities or an approved secret manager.
- Keep scopes narrow and expiry short where supported.
- Redact secrets from error messages and diagnostic output.
- Avoid passing secrets to models or external tools unless explicitly necessary and authorized.
- Define rotation and revocation procedures.
- Treat secret exposure as an incident requiring containment and credential rotation.
- Do not claim secure secret storage until the actual mechanism is tested.

## 16. Plugin and software supply-chain security

### 16.1 Source and release integrity

- Protect the default branch with reviewed changes and required checks where available.
- Use pull requests for material changes.
- Require CI checks appropriate to the language/runtime.
- Review plugin manifest, rules, skills, hooks and MCP configuration as executable/security-relevant product surfaces.
- Build release artifacts from a known commit.
- Record release version, commit and artifact digest.
- Publish checksums and provenance where supported.
- Do not install unreviewed plugin packages from unknown sources.

### 16.2 Dependency controls

- Pin and lock dependencies.
- Prefer well-maintained packages from trusted registries.
- Minimize dependency count and privilege.
- Review transitive dependencies for material risk.
- Scan for known vulnerabilities and license issues.
- Update dependencies through reviewed changes and tests.
- Avoid install-time scripts where unnecessary.
- Do not assume a lockfile alone proves a dependency is safe.

### 16.3 Build and release pipeline

The release pipeline should eventually:
1. Check formatting, lint and type constraints as applicable.
2. Run unit and integration tests.
3. Validate plugin package structure using the real host validator.
4. Scan dependencies and repository secrets.
5. Build the distributable package from a clean checkout.
6. Generate artifact digest and provenance.
7. Preserve CI logs and release evidence.
8. Require authorized release approval.

No release should claim security certification merely because automated scans pass.

## 17. Skills, helper scripts and specialist roles

Skills are instructions/workflows, not an implicit security sandbox.

- Review skill content like code when it directs consequential behavior.
- Load only relevant skills.
- Treat scripts as executable code.
- Inspect script source and dependencies before invocation.
- Restrict script inputs and outputs.
- Do not grant broad filesystem or network access by default.
- Prefer Antigravity's authorized execution path for host actions.
- Keep specialist role profiles bounded by explicit tool allowlists and task scope.
- Do not let a specialist role grant itself additional permissions.
- Record which skill/version informed a material workflow where traceability matters.

## 18. Hooks and host-native security

Hooks can be useful for observability and defense in depth, but their actual coverage, ordering, failure behavior and platform support must be verified.

- Do not rely on hooks as the only enforcement for critical policies.
- Test hook behavior when the hook process crashes, times out, returns malformed output or is unavailable.
- Document which host tool events are covered and which are not.
- Keep domain authorization inside AiForge for AiForge-owned operations.
- Rely on Antigravity host permissions for native tool authorization.
- Never claim AiForge blocks every unsafe host action unless an end-to-end host enforcement mechanism proves that claim.

## 19. Audit, provenance and tamper evidence

Security-relevant events should record:
- Event identity and timestamp.
- Actor/source context and its assurance level.
- Operation and target resource.
- Project scope.
- Policy version and decision outcome.
- Correlation/request identifier.
- Relevant content/revision digest where appropriate.
- Evidence reference and limitations.

Audit requirements:
- Avoid storing secrets or unnecessary raw content.
- Separate event time from source-provided time.
- Preserve failed and denied attempts where appropriate.
- Restrict mutation and deletion of historical decision records.
- Use integrity checks or hash chaining only if a threat model and key-management design support them.
- Do not call a local append-only table tamper-proof against a privileged local attacker.
- Treat audit records as evidence with a defined trust level, not absolute proof.

## 20. Logging and privacy

- Use structured logs with stable event categories.
- Redact credentials, tokens, private keys and sensitive payloads.
- Avoid logging full prompts, source documents or AF-IR bodies by default.
- Apply bounded retention and access controls.
- Keep diagnostics sufficient to investigate failures without collecting unnecessary personal/business data.
- Document external data flows when provider integrations are added.
- Ensure export and backup paths do not bypass data-protection controls.

## 21. Availability and resource controls

Protect the service from accidental or adversarial resource exhaustion:
- Bound request, document, artifact and response sizes.
- Limit nesting depth and collection counts.
- Apply timeouts to external operations and bounded execution.
- Avoid unbounded recursion and uncontrolled fan-out.
- Limit concurrent expensive workflows.
- Use pagination for large result sets.
- Bound retries and use backoff for transient failures.
- Avoid holding database transactions during expensive operations.
- Detect disk-space pressure before large artifact operations where feasible.
- Fail visibly when resource limits are reached.

## 22. Security testing and verification

### 22.1 Test layers

**Static and repository checks**
- Secret scanning.
- Dependency vulnerability review.
- Static analysis and linting.
- Manifest/configuration validation.
- License and provenance checks where applicable.

**Unit tests**
- Authorization decisions.
- Capability scope and expiry.
- Actor identity handling.
- Evidence trust promotion rules.
- Approval state transitions.
- Input schema and size validation.
- Path confinement and artifact metadata validation.

**Integration tests**
- MCP request validation and authorization.
- Cross-project access rejection.
- Database permission and transaction behavior.
- Artifact storage confinement.
- Migration and backup protections.
- Error serialization without secret leakage.

**Adversarial tests**
- Prompt injection embedded in repository/document content.
- Forged actor and approval metadata.
- Replayed mutation requests.
- Path traversal and symlink escape.
- Oversized/deeply nested inputs.
- Malformed archives and content-type mismatch.
- Tampered artifacts and backups.
- Hook failure/bypass behavior.
- Dependency and plugin package integrity checks.

### 22.2 Evidence requirements

Every material security claim must identify:
- Exact repository commit and release/build artifact.
- Test or inspection method.
- Runtime, host and platform.
- Configuration and dependency versions.
- Captured result.
- Scope and known exclusions.
- Whether the result is host-reported, captured test evidence or independently verified.

A clean dependency scan does not prove absence of vulnerabilities. A passing authorization unit test does not prove the host blocks unrelated native tools.

## 23. Incident response

Initial incident categories:
- Credential/secret exposure.
- Suspected unauthorized access.
- Plugin/dependency compromise.
- Database or artifact tampering.
- False or forged approval/decision record.
- Evidence integrity failure.
- Data disclosure.
- Destructive or unsafe host action.

Response lifecycle:
1. **Detect:** preserve relevant alerts, logs and user reports.
2. **Contain:** revoke exposed credentials, disable affected integration/capability, stop unsafe writes where necessary.
3. **Preserve:** retain relevant database, artifact, package and log evidence without modifying originals unnecessarily.
4. **Assess:** identify affected projects, revisions, users, artifacts and external services.
5. **Recover:** restore from verified sources, rotate credentials and rebuild from trusted commits where required.
6. **Verify:** independently inspect repaired state and rerun relevant tests.
7. **Communicate:** state what is known, unknown, affected and remediated without speculation.
8. **Learn:** record root cause, corrective actions and regression tests.

AiForge Alpha should provide a documented manual response procedure before claiming automated incident response.

## 24. Security configuration and operational defaults

Initial posture:
- Default-deny for protected AiForge mutations.
- No arbitrary shell or unrestricted filesystem MCP tool.
- No secrets in repository or ordinary records.
- No unverified approval states.
- No automatic execution of retrieved scripts.
- No remote service exposure by default.
- No implicit external-provider data sharing.
- Bounded request and artifact sizes.
- Explicit project scoping.
- Safe failure when authorization context is missing.
- Security-relevant events recorded with minimal necessary data.

Any exception requires a documented owner, scope, rationale, expiry/review date and compensating controls.

## 25. Open security decisions

| ID | Decision | Current position | Closure evidence |
|---|---|---|---|
| SEC-001 | Trusted user identity from Antigravity | Unverified | Demonstrated host identity context |
| SEC-002 | Trusted human approval mechanism | Unverified | End-to-end confirmation test |
| SEC-003 | Host-native action enforcement | Host boundary | Verified host permission/sandbox behavior |
| SEC-004 | Local data encryption | Not claimed; open | Threat model, key lifecycle and tested implementation |
| SEC-005 | Secret storage integration | Open | Selected host/secret facility and rotation test |
| SEC-006 | Plugin signing/provenance | Open | Supported release-signing workflow and verification |
| SEC-007 | Runtime sandbox for helper scripts | Deferred | Concrete execution requirement and isolation tests |
| SEC-008 | Remote MCP authentication | Deferred until remote deployment | Threat model and authenticated integration test |
| SEC-009 | Audit tamper evidence | Open | Attacker model and key-management design |
| SEC-010 | Security event retention | Open | Privacy and operational policy |
| SEC-011 | Hook coverage and failure semantics | Must be tested | Host-version-specific adversarial test results |
| SEC-012 | Vulnerability disclosure process | To define before public release | Published contact and response procedure |

## 26. Alpha security implementation sequence

1. Validate the actual plugin package and local MCP startup boundary.
2. Define actor context and explicitly represent unknown/unverified identity.
3. Implement default-deny authorization for the first AiForge-owned mutation tools.
4. Add project/resource scoping and cross-project access tests.
5. Validate MCP schemas, request sizes and error handling.
6. Implement artifact path confinement before artifact writes are exposed.
7. Ensure evidence trust levels cannot be promoted by caller input.
8. Ensure approval requests cannot be converted into trusted decisions by agent assertion.
9. Add secret redaction and safe structured logging.
10. Add dependency, secret and plugin-package checks to CI.
11. Test prompt-injection handling in a controlled adversarial suite.
12. Document and test manual incident response and data recovery.
13. Revisit host hooks and host-native permission integration only against demonstrated Antigravity capabilities.

Security controls must be implemented alongside the feature they protect, not postponed to a final checklist.

## 27. Acceptance criteria

The security baseline is ready to guide Alpha implementation when:
- Trust zones and host/service enforcement boundaries are explicit.
- Threats have owners, mitigations and verification plans.
- Protected AiForge operations default to deny without adequate authorization.
- Actor metadata is not mistaken for authentication.
- Approval requests are distinct from trusted human decisions.
- Untrusted content cannot override policy through ordinary data ingestion.
- MCP inputs and outputs are bounded and validated.
- Filesystem operations are confined to the controlled data root.
- Secrets are kept out of source, logs and ordinary domain records.
- Supply-chain checks are part of the release workflow.
- Security-relevant events preserve provenance without over-collecting sensitive data.
- Failure modes and residual risks are documented.
- Security claims are limited to the exact code, host, configuration and tests that support them.

## 28. Current implementation status

This document establishes a proposed security architecture and threat model. It does not mean that authentication, authorization, capability tokens, trusted approvals, filesystem confinement, secret management, supply-chain signing, security scans or incident automation are already implemented.

Update security status only when code, configuration, test results and relevant independent verification support the claim.

---

**End of document.**
