# AiForge M0 — Antigravity Host Feasibility Test Plan

**Status:** Experiment in progress — host execution not yet performed  
**Branch:** `m0/host-feasibility`  
**Baseline:** Foundation PR #1 head `24c5b0139b1ca08d9b5986d732c08e12020e19af`  
**Governing model:** Antigravity Executes. AiForge Engineers. Human Decides.

## 1. Objective

Prove the smallest native AiForge plugin integration in a real Antigravity installation before committing to a runtime or building domain services.

The experiment compares:
- Node.js MCP SDK v2 candidate.
- Python MCP SDK v2 candidate.

Both prototypes expose one diagnostic tool that validates input, writes a small marker under the host-provided `PLUGIN_DATA` directory, reads it back, and returns a structured result. They do not access the workspace, execute shell commands, or create production AiForge records.

## 2. Official host contract used

The current Antigravity Build Plugins documentation describes:
- `plugin.json` at the plugin root.
- `mcp_config.json` with an `mcpServers` object.
- Local MCP servers launched over stdio using `command` and `args`.
- Automatic `PLUGIN_ROOT` and `PLUGIN_DATA` environment variables for plugin MCP server processes.
- `PLUGIN_ROOT` as read-only and `PLUGIN_DATA` as persistent writable storage.
- `agy plugin validate --strict <path>`, `agy plugin install <path>`, and `agy plugin list`.

Official source: https://antigravity.google/docs/build-plugins/

This documentation establishes the expected configuration shape; only a test on the user's installed Antigravity release can establish actual compatibility.

## 3. Prototype inventory

| Candidate | Server entry | Tool | Runtime |
|---|---|---|---|
| Node | `m0-node-probe` | `aiforge_m0_node_probe` | Node.js + official MCP TypeScript SDK |
| Python | `m0-python-probe` | `aiforge_m0_python_probe` | Python 3.11+ + official MCP Python SDK |

Both tools write separate marker files to avoid cross-candidate overwrite:
- `m0-probe/node-probe.json`
- `m0-probe/python-probe.json`

The probes fail closed when `PLUGIN_DATA` is missing. They do not fall back to the plugin root or current workspace.

## 4. Environment record

Complete this before interpreting test results.

| Field | Actual value |
|---|---|
| Antigravity product surface (App / CLI / IDE) | Pending user environment test |
| Antigravity version/build | Pending |
| OS and version | Pending |
| CPU architecture | Pending |
| Node.js version | Pending |
| npm version | Pending |
| Python version | Pending |
| Python package manager | Pending |
| `agy` CLI version | Pending |
| AiForge plugin source path | Pending |
| Network/proxy constraints | Pending |

Do not substitute assumed versions or machine details.

## 5. Setup

### 5.1 Validate prerequisites

From the repository root:

```bash
agy --version
agy plugin validate --strict .
node --version
npm --version
python3 --version
```

Record exact output. If a command is unavailable, mark the relevant test **BLOCKED** and capture the error; do not silently skip it.

### 5.2 Install Node prototype dependencies

```bash
cd prototypes/node
npm install
cd ../..
```

For the first experiment, install dependencies in the local prototype directory. The eventual plugin distribution must define a supported dependency-provisioning approach; local development success alone does not solve installed-plugin dependency provisioning.

### 5.3 Check Python runtime provisioning

```bash
uv --version
python3 --version
```

The Python candidate is configured through `uv run` and sets `UV_PROJECT_ENVIRONMENT` to `${PLUGIN_DATA}/m0-python-venv`. This keeps the generated virtual environment outside the read-only plugin root. On first launch, `uv` resolves and installs the pinned `mcp==2.0.0` dependency into that environment.

If `uv` is unavailable, mark the Python candidate **BLOCKED** for the configured path, record the installation friction, and do not silently substitute system Python. A later alternative (for example, a user-configured interpreter path) must be tested and documented separately.

### 5.4 Configure the plugin runtime

The initial `mcp_config.json` launches:
- Node with `node` and the packaged prototype script.
- Python with `python3` and the prototype script.

This is intentionally a first-pass host probe. The Node package dependencies must be resolvable from the installed plugin's script location. The Python environment must expose the installed `mcp` package to the launched interpreter. If either requires an undocumented global setup, record that as installation friction and a candidate blocker.

## 6. Host test sequence

Run each candidate independently first; then run both together.

| ID | Test | Expected result | Evidence to capture |
|---|---|---|---|
| H01 | Strict plugin validation | No unresolved plugin errors; explain any warnings | Full CLI output and exit code |
| H02 | Local plugin installation | AiForge appears in installed plugin list | Install output and list output |
| H03 | MCP startup | Selected server starts without manual source edits | Host diagnostics/logs |
| H04 | MCP initialization | Host completes MCP protocol setup | Host-visible server status/log |
| H05 | Tool discovery | Correct candidate tool is listed | Tool list screenshot or transcript |
| H06 | Valid invocation | Tool returns status `ok` and echoed marker | Full tool result |
| H07 | Invalid invocation | Empty/oversized input is rejected | Error response |
| H08 | Data path | Marker appears only under `PLUGIN_DATA/m0-probe` | Resolved path and directory listing |
| H09 | Restart persistence | Existing marker is readable after server/host restart | Before/after result |
| H10 | Plugin-root immutability | No runtime write occurs under `PLUGIN_ROOT` | Filesystem inspection |
| H11 | Failure diagnostics | Missing data path or missing runtime yields clear failure | Error/log capture |
| H12 | Parallel candidates | Both tools are discoverable and do not overwrite each other's files | Tool list and both marker files |
| H13 | Clean reinstall/update | Plugin can be reinstalled without losing persistent marker | Before/after data evidence |
| H14 | Permission boundary | Host permission behavior is observed and documented | Host UI/settings and observed behavior |

## 7. Runtime comparison rubric

Score each category 0–5 only after collecting evidence:
- 0 = failed / unavailable.
- 1 = severe friction or manual workaround.
- 2 = works with material limitations.
- 3 = works with documented setup.
- 4 = reliable in repeated tests.
- 5 = reliable, simple, and verified across the required target environment.

| Dimension | Weight | Node score | Python score | Evidence |
|---|---:|---:|---:|---|
| Native host compatibility | 20% | Pending | Pending | H01–H06 |
| Dependency provisioning | 15% | Pending | Pending | Setup logs |
| Startup/restart reliability | 15% | Pending | Pending | H03, H09 |
| PLUGIN_DATA persistence | 15% | Pending | Pending | H08–H10 |
| Cross-platform feasibility | 10% | Pending | Pending | OS matrix |
| Diagnostics/failure behavior | 10% | Pending | Pending | H07, H11 |
| Maintenance/security posture | 10% | Pending | Pending | Dependency and code review |
| Packaging simplicity | 5% | Pending | Pending | Install/reinstall evidence |

Weighted score is a decision aid, not a substitute for mandatory acceptance gates. A candidate that fails plugin install, MCP discovery/invocation, or persistent-data safety cannot be selected solely because its numeric score is higher.

## 8. Mandatory safety constraints

- No writes to `PLUGIN_ROOT`.
- No writes to the user workspace.
- No shell/browser/file execution tools.
- No secrets or personal data in marker files.
- No automatic fallback to a different storage path.
- No background daemon or network listener.
- No runtime selected solely on benchmark score.
- Do not run both probes against the same marker file.
- Preserve logs and exact failure outputs.

## 9. Decision rule

Choose a primary runtime only after:
1. The mandatory host tests pass on the intended target surface.
2. Dependency provisioning works from a clean install.
3. Data persists across restart and plugin update/reinstall behavior is understood.
4. The selected runtime has a supportable cross-platform story for the intended users.
5. The losing candidate's limitations and reasons for rejection are recorded.
6. The decision is captured in an Architecture Decision Record.

If neither candidate passes, M0 remains blocked. Do not start M1 persistence/domain implementation until the host integration blocker is resolved.

## 10. Current result

**Status: NOT RUN — awaiting execution in the target Antigravity environment.**

The source files and test procedure are committed as an experiment scaffold only. No claim is made that either MCP server starts, that Antigravity discovers either tool, or that the installed host exposes persistent data correctly.

## 11. Result capture template

For every test, record:
- Test ID.
- Candidate/runtime.
- Timestamp with timezone.
- Host version and OS.
- Exact command/action.
- Expected result.
- Actual result.
- Exit code where applicable.
- Evidence file/screenshot/log reference.
- Classification: PASS / FAIL / BLOCKED / SKIP.
- Reviewer and notes.

## 12. Exit gate

M0 is complete only when a real Antigravity session installs the plugin, discovers and invokes the selected MCP tool, reads back persistent state after restart, and the runtime decision is recorded with inspectable evidence.
