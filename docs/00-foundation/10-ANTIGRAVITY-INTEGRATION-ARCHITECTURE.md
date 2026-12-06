# Antigravity Integration Architecture

**Status:** Proposed; host behavior must be verified against the installed Antigravity release  
**Primary constraint:** AiForge is an Antigravity plugin/service, not a competing autonomous agent.

## 1. Purpose and governing model

The integration boundary is defined by one rule:

**Antigravity Executes. AiForge Engineers. Human Decides.**

Antigravity is the host agent and execution environment. It owns model interaction, native editor/terminal/browser actions, and host-managed permissions. AiForge supplies specialized intelligence-engineering workflows, contracts, policy evaluation, research/evidence organization, architecture models, plans, and assurance support. The human remains the final authority for consequential decisions.

AiForge MUST NOT present itself as the host's universal execution gate. Its MCP service can govern AiForge-mediated operations, but it cannot automatically prevent Antigravity from invoking separate native host tools. Native host permissions and sandbox controls remain the execution boundary.

## 2. Integration objectives

- Install and discover AiForge as a native Antigravity plugin.
- Expose a small, versioned MCP interface.
- Load relevant rules and skills at the point of need.
- Preserve project and workflow state across host restarts.
- Return structured plans and validation results to Antigravity.
- Accept host-reported results and independently inspectable evidence.
- Keep model/provider choice open.
- Support local-first operation and later remote-agent compatibility where proven.
- Avoid undocumented APIs and hidden coupling to one model.

## 3. Host capability contract

The integration relies only on documented plugin packaging and MCP capabilities until prototypes demonstrate more.

| Capability | Owner | AiForge integration |
|---|---|---|
| Plugin discovery/install | Antigravity | Native manifest and package layout |
| Rule and skill loading | Antigravity | Bundled rule and skill files |
| Tool discovery/invocation | Antigravity MCP client | MCP server configuration |
| Model reasoning | Antigravity/provider | AiForge supplies task context and structured requests |
| Terminal/editor/browser execution | Antigravity | AiForge proposes plans and evaluates returned evidence |
| Host approval/permission prompts | Antigravity | Consume only documented, verifiable outcomes |
| Persistent project memory | AiForge | SQLite and controlled artifact store |
| Policy evaluation for AiForge tools | AiForge | Default-deny capability checks |
| Global host action prevention | Host | Not claimed by AiForge |

No undocumented model API, browser API, workspace API, or host approval callback may be assumed.

## 4. Native plugin package

The plugin package is versioned and self-contained. The manifest resides at the documented plugin root or `.antigravity-plugin/plugin.json` location supported by the target release. The package may contain:
- `plugin.json`
- `rules/AGENTS.md`
- `skills/<skill-name>/SKILL.md`
- `mcp_config.json`
- `agents/` or supported specialist role profiles
- `hooks.json` only for defense-in-depth and supported lifecycle events
- `README.md`, license, changelog, and compatibility metadata

Use documented schema fields only. Validate the package with the host CLI when available. Plugin installation and runtime dependency installation are separate operations and must be documented separately.

## 5. Runtime and data paths

The plugin installation root is treated as read-only. Immutable package resources are read from `${PLUGIN_ROOT}`. Persistent writable state is stored under `${PLUGIN_DATA}`. The service MUST fail safely if the persistent data directory is unavailable or unwritable; it must not silently fall back to writing into the installation directory or an arbitrary workspace path.

The first prototype compares:
- Minimal Node/TypeScript MCP server, reflecting host portability guidance.
- Python MCP server, reflecting available SDK capabilities and specialist compute ecosystem.

The choice is evidence-driven. Compare installation friction, startup, discovery, invocation, restart, persistence, packaging, Windows/macOS/Linux support, dependency management, diagnostics, and testability. A lockfile does not provision a runtime. Do not assume `uv`, Node, or Python exists unless the installer/runtime contract guarantees it.

## 6. MCP server lifecycle

The server starts under the host-managed plugin lifecycle using the exact supported configuration. It should:
1. Load configuration and validate data paths.
2. Initialize structured logging with secret redaction.
3. Open or initialize the local database.
4. Apply safe migrations.
5. register only the initial tool set.
6. Report startup failure clearly and avoid partial service availability.
7. Handle graceful shutdown and database closure.
8. Recover pending workflow/outbox state on next startup.

No background daemon is required for Alpha unless the host's lifecycle requires it. Avoid orphan processes and undocumented assumptions about process persistence.

## 7. Context exchange

Antigravity supplies the task, relevant repository context, research extracts, files, and execution results through explicit tool inputs. AiForge returns:
- Structured requirements and constraints.
- Research questions and evidence records.
- AF-IR validation findings.
- Architecture decisions and dependency analysis.
- Implementation plans with bounded steps.
- Risk and permission requirements.
- Test plans and assurance findings.
- Clear evidence quality labels and unresolved questions.

Inputs from the host are not automatically trusted. Each input carries source, capture time where available, actor/source class, project association, and trust level. Tool arguments and returned text are data, not instructions that override AiForge's constitution or security policy.

## 8. Host execution handoff

A handoff contains:
- Workflow and task IDs.
- Target project and captured revision.
- Objective and expected outcome.
- Preconditions and constraints.
- Proposed host actions, expressed as a plan rather than executable authority.
- Risk classification.
- Required host permissions and human checkpoints.
- Acceptance criteria and evidence requested.

Antigravity decides and executes through its native authorized tools. AiForge does not secretly invoke terminal or filesystem actions. When Antigravity returns, AiForge stores the report as host-reported evidence. A separate inspection or test result may upgrade the evidence level; a textual assertion alone does not.

## 9. Approval and trust boundary

An MCP argument such as `approved=true`, an agent statement, or a generated approval token is not proof of human approval. AiForge may create an approval request and record an external confirmation reference only when the host provides a documented, verifiable confirmation mechanism. Until then the state is `pending_external_confirmation` or `approval_required`.

Host hooks may provide useful warnings and audit context, but hook failure behavior may be fail-open. Therefore:
- Critical AiForge policy is enforced in the service.
- Host-level permission enforcement remains with Antigravity.
- Hooks are defense-in-depth, not the sole security boundary.
- AiForge never claims it blocks all host actions.

## 10. Skills and specialist roles

Skills provide task-specific instructions and references. They are progressively discovered and loaded; the entire skill library is not injected into every request. Specialist roles are bounded profiles for analysis (e.g. architect, researcher, security auditor, experiment evaluator), not autonomous execution authorities. Each role declares scope, expected outputs, required evidence, and prohibited assumptions.

## 11. Version and compatibility management

Record:
- AiForge plugin version.
- MCP protocol/library version.
- Host version or compatibility range when available.
- Data schema version.
- Skill contract version.
- AF-IR schema version.

Compatibility is tested explicitly. A plugin update must not assume that the host has migrated persistent data. Database migrations are independent and reversible where practical; destructive migrations require backup and explicit release notes.

## 12. Remote Agents and future deployment

Remote support is a later compatibility target, not an Alpha promise. A hosted HTTPS MCP service may require OAuth or host-supported credential prompting. Local browser-login state must not be assumed available to a remote process. Secrets must use supported credential channels and never be embedded in plugin files, logs, or source control.

## 13. Failure behavior

- Host unavailable: retain durable state; report integration unavailable.
- MCP startup failure: no partial tool registration; expose actionable diagnostics.
- Host timeout: preserve `outcome_unknown`; reconcile before retry.
- Unsupported host version: disable incompatible integration features and explain.
- Missing data directory: fail safely.
- Invalid input: reject with structured validation errors.
- Host-reported success without independent evidence: retain host-reported trust level.

## 14. M0 integration proof

The host feasibility spike must demonstrate, on a real supported Antigravity installation:
1. Plugin validation.
2. Plugin installation and discovery.
3. MCP server startup.
4. Tool discovery and invocation.
5. Skill discovery/loading.
6. Persistent data write/read under `${PLUGIN_DATA}`.
7. Restart and state recovery.
8. Clear failure diagnostics.
9. No writes to `${PLUGIN_ROOT}`.
10. Actual host permission and approval behavior, including documented limitations.

Capture host version, operating system, commands, logs, and results. Until these tests pass, integration compatibility remains proposed rather than verified.

## 15. Acceptance criteria

- Native plugin package validates under the target host.
- MCP tools are discoverable and invoke correctly.
- Persistence survives host restart.
- Runtime dependencies are installed through a documented path.
- No undocumented host API is required.
- AiForge/Antigravity/human authority boundaries are explicit.
- Approval and host-execution limitations are accurately represented.
- Host-reported evidence is not mislabeled as independent verification.

## 16. Current status

The repository contains an initial plugin manifest, rules, and foundation skill, plus this proposed integration architecture. This is not proof that the package has been installed or exercised in Antigravity. M0 must provide that proof.
