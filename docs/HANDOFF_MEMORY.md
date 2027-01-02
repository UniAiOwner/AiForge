# AiForge — Session Memory & Laptop Antigravity Handoff

> **Last updated:** 2027-01-02 UTC
> **Audience:** Next Antigravity session (laptop) + Founder
> **Safety:** Public-safe summary — zero secrets, zero tokens, zero VM paths, zero private repository data.

---

## 1. Quick Orientation (Read This First)

- **Active Focus:** **100% on `AiForge`** (`https://github.com/UniAiOwner/AiForge`, public).
- **What `AiForge` Is (Simple Definition):** A standalone, CPU-first, pure-Python-stdlib **AI research, architecture & testing lab** — it designs, tests, falsifies, and verifies AI ideas with tamper-evident hash-chained logs, deterministic claim-evidence gates, reproducible multi-seed experiments, and human-in-the-loop approvals. *("Antigravity Executes. AiForge Engineers. Human Decides.")*
- **Separate Project Boundary:** `UniForge` (`https://github.com/UniAiOwner/UniForge`) is kept **strictly separate** — zero imports, zero coupling.

---

## 2. Repository & Branch Map (Verified Live)

### `UniAiOwner/AiForge` (public)
| Ref / PR | Commit SHA | State | Purpose |
|---|---|---|---|
| `main` | `2c72111` | **Untouched** | Original 4-file plugin skeleton (`.gitignore`, `plugin.json`, `rules/AGENTS.md`, `skills/aiforge-foundation/SKILL.md`) |
| `feat/v2.5-unified-core` | `70f4fb6` (+ this doc) | **Active / Draft PR #3** | Complete `v2.5` pure-stdlib core, 5-tool MCP, approvals, CI, `docs/ADR-001.md`, F1/F2/F3 benchmark |
| `feat/v2.1-thin-slice` | `4c04b33` | Pushed snapshot | Earlier clean `v2.1` core (no `data/`, superseded by `v2.5`) |
| **Draft PR #3** | → `main` | **Open (Draft)** | `https://github.com/UniAiOwner/AiForge/pull/3` (`aiforge-ci` GREEN) |
| **PR #1** | `24c5b01` | Closed unmerged | Archived via tag `archive/pr1-docs-vision-and-plan` |
| **PR #2** | `c9c2cf2` | Closed unmerged | Archived via tag `archive/pr2-m0-host-feasibility` |
| Tag `archive/feat-phase1-afir-core` | `57c6106` | Pushed tag | Preserves Phase 1 history |
| Tag `archive/feat-phase2-evidence-bridge` | `09d581d` | Pushed tag | Preserves Phase 2 history |
| Tag `archive/feat-phase3-invention-proof` | `2e60c85` | Pushed tag | Preserves Phase 3 history |

*Deliberately NOT pushed:* An earlier offline-only local snapshot contained private notes and local search DB fixtures (`data/`). It stays strictly off the public repo.

### `UniAiOwner/UniForge` (public — separate repo)
| Ref | Commit SHA | State | Purpose |
|---|---|---|---|
| `main` | `648f4e2` | **Untouched** | Original `UniForge` main branch |
| `backup/offline-fixes-20270102` | `1934b11` | Pushed backup branch | `21` files (`+64/-49`): CI `hypothesis` fix, `40` `uniexec` ruff fixes, `uniskill` missing-DB guard, `cli.py` `activate --timeout` `5.0->30.0`, `README.md`/`pyproject.toml` `3.0.0`, 2 test fixes. Pre-commit security scan passed. |

*Deliberately NOT pushed:* 16 auto-generated local timestamp lines inside `PROJECT_VISION_AND_PLAN/` (contained remote VM filesystem path).

---

## 3. Full Execution History (What Happened in This Session)

1. **Plan & Audit Iteration (Caught Real Flaws Before Coding):**
   - `v2.2` sketch (**`5.5/10`**): caught tool-name drift (`AF-02`), missing `</untrusted-source>` escape, spoofable free-form `reviewer`, circular search eval, missing exit gates.
   - `v2.3` revision (**`6.4/10`**): caught missing persistence layer after dropping `storage.py`, `z3` missing inside isolated `.venv`, tautological solver benchmark, undefined phone approval path, unrealistic LOC budget, fresh-clone `mcp_config.json` breakage.
   - **`v2.5` swarm-designed & red-team verified plan (`8.7/10` pre-execution):** 4 specialists (`arch-persistence`, `sec-governance`, `sci-benchmark`, `branch-integrator`) + 1 independent auditor (`plan-redteam`) closed all 9 prior defects and 4 cross-specialist P1 contradictions before coding.
2. **Built `AiForge v2.1` Thin Slice (Offline Verified):**
   - Pure-stdlib `experiments.py`, `ledger.py`, `harness.py`, `ingestor.py`, `search.py`, hardened `mcp_server.py`.
   - Verified `19/19` local tests, `16 PASS / 3 skipped` clean-clone tests, isolated `.venv` with zero `UniForge` import leakage.
   - Pushed clean code-only branch `feat/v2.1-thin-slice` (`4c04b33`).
3. **Built `AiForge v2.5` Unified Core (4-Worker Swarm, Verified & Pushed):**
   - **Phase 1 (`v25-core`):** Added `config.py`, `contracts.py`, `canonical.py`, `evidence.py`, `afir_schema.py`, `validator.py` (`STRUCT-001..003`, `SEM-DUP-001`, `SEM-REF-001..008`, `SEM-CYC-001..002`), `afir_store.py` (`aiforge-afir-event/0.1`, CAS + `AF-03` idempotency); upgraded `experiments.py` (`aiforge-run/0.2`) and `ledger.py` (`aiforge-ledger/0.2`, orthogonal `review_state`); fixed `harness.py` `F401`; ported `phase3` edge-case tests.
   - **Phase 2 (`v25-sec-mcp`):** Added `fencing.py` (64-bit random nonce, ANSI/bidi/HTML escape, explicit *does / does-not prevent* threat model), CLI-only `approvals.py` (`aiforge-human-decision/1` out-of-band `origin/main` receipt verifier; never imported by MCP), hardened `ingestor.py`/`search.py` (`?mode=ro`, `O_NOFOLLOW`, `fenced_snippet`), rebuilt `mcp_server.py` (`aiforge-mcp/1.0`, exact 5 canonical tools, `256 KiB` caps, depth `<=16`, `5s` timeout, `additionalProperties: false`, zero subprocesses), `mcp_config.json`, `docs/ADR-001.md` (`59` lines `< 100`), hardened `.gitignore`, `.github/workflows/ci.yml`, `test_approvals_fencing.py` (`T1..T12`), `test_mcp_contract.py`.
   - **Phase 3 (`v25-bench`):** Built non-tautological F1/F2/F3 benchmark (`benchmarks/`, `tests/test_benchmark.py`, frozen `manifest_v1.json` with SHA-256 `349b87e1...` and zero host paths), ran live CPU evaluation against optional `z3-solver==5.5.0.0`.
   - **Independent Audit (`v25-verifier`):** Passed all read-only checks with 0 blocking defects.
   - **Commit, Push & CI:** Pushed `feat/v2.5-unified-core` (`70f4fb6`), opened Draft PR `#3`, both GitHub Actions `aiforge-ci` runs passed (`PR` run `53322988358` in `17s`, `push` run `53322988121` `success`).
4. **Repository Hygiene Completed:**
   - Archive-tagged `PR #1`, `PR #2`, and `feat/phase{1,2,3}-*`, then closed `PR #1` & `PR #2` unmerged.
   - Pushed `UniForge` offline fixes to separate backup branch `backup/offline-fixes-20270102` (`1934b11`).

---

## 4. Key Architecture Contracts (Do Not Break)

- **Pure stdlib core:** `src/aiforge/` (`16` files) has **`0` non-stdlib imports** (`pyproject.toml`: `dependencies = []`). Optional extras: `verify = ["z3-solver==5.5.0.0"]`, `dev = ["pytest>=8.0.0", "ruff>=0.6.0"]`.
- **Single JSONL Persistence Spine (`$AIFORGE_DATA_DIR`, `0o700` dirs / `0o600` files):** `runs.jsonl` (`aiforge-run/0.2`), `ledger/claims.jsonl` (`aiforge-ledger/0.2`), `afir/events.jsonl` (`aiforge-afir-event/0.1`), `corpus.jsonl`, `quarantine.jsonl`. `search.db` is a rebuildable derived FTS5 index opened `?mode=ro` by MCP.
- **Data dir fallback:** `AIFORGE_DATA_DIR` → `PLUGIN_DATA/aiforge` → `XDG_DATA_HOME/aiforge` → `~/.local/share/aiforge` (never crashes on missing `PLUGIN_DATA`).
- **Canonical 5-Tool MCP Surface (`aiforge-mcp/1.0`, `"aliases": prohibited`):**
  1. `aiforge_search` (READ — mandatory non-empty `project_scope`)
  2. `aiforge_claim_record` (WRITE — `register_claim` / `add_evidence`; forbids self-promotion)
  3. `aiforge_afir_validate` (READ — AF-IR v1 structural + semantic + 3-color DFS cycles)
  4. `aiforge_afir_publish` (WRITE — CAS `expected_rev`, forces `review_state="PENDING_HUMAN_REVIEW"`)
  5. `aiforge_afir_get` (READ — returns revision + verified `content_hash`)
- **Orthogonal Governance State:** Epistemic `status` (`UNKNOWN`..`ESTABLISHED`/`REJECTED`) stays separate from `review_state` (`DRAFT`, `PENDING_HUMAN_REVIEW`, `HUMAN_APPROVED`, `HUMAN_REJECTED`).
- **CI Gates (`.github/workflows/ci.yml`):** Required files + `docs/ADR-001.md < 100` lines, forbidden-path regex, secret/private-ref/placeholder regex, AST pure-stdlib audit, `ruff` (`E9,F63,F7,F82,F401,F841,F541,E402,W`), clean-clone `unittest`.

---

## 5. Exact Verified Results

- **Clean-clone `env -i` test suite:** **`64` tests → `61 PASS, 3 skipped (local gitignored data/), 0 fail`** (`4.921s`)
- **Ruff (`src tests benchmarks`):** `All checks passed!`
- **Fresh-clone `env -i` stdio MCP smoke:** exact 5 tools, `validate`, `publish` (`PENDING_HUMAN_REVIEW`), retry `idempotent_replay=True`, stale CAS `CONFLICT_STALE_REVISION`, missing `"jsonrpc"` `-32600`, `NaN` `-32700`, smuggled `human_approved:true` rejected, `project_scope:null` `SCOPE_VIOLATION` — all **PASS**.
- **Phase 3 Benchmark (`phase3_test_v1`, `n=120` + `150` adversarial, `30.64s`, `71.28 MB` peak RSS):**
  - **H1 (Verifier):** `PASS` (`FA=0/150`, Wilson 95% UB `2.50%`; `FR=0/170`; `p95=0.0494ms`)
  - **H2a (Pooled `@250ms`):** `METHOD_LIMITATION` (`A=55/120` vs `C@250=93/120`, `+31.67 pts`, McNemar `p=1.21e-6`, `wall_p95=293.61ms`; **breaches:** `TO@1000=25/120 = 20.83% > 20%`, `A_p95=27.07ms > 25.0ms`)
  - **H2b (Union-known-SAT, `n=68`):** `UNSAT_ONLY_OR_NULL` (`A=55/68` vs `C=56/68`, `p=1.0` — Z3 gain is UNSAT certification, not superior feasible search)
  - **H3 (`N=200` speedup):** `PASS` (`11.06×` median)
  - **H4 (Encoding soundness):** `PASS` (`0/57` distinct Arm C SAT witnesses rejected by Arm B)
  - **`CLM-BENCH-DEV-V1` (`dev`, `n=30`):** honestly **`FALSIFIED`** (`COUNTER`, `PENDING_HUMAN_REVIEW`)

---

## 6. Known Honest Limits & Pending Laptop Tasks

1. **Run `agy plugin validate --strict .` on laptop** (was **`BLOCKED`** on headless VM because `agy` CLI was absent). Also verify live MCP discovery of `aiforge` in a fresh laptop Antigravity session.
2. **Protect `main` on GitHub** before relying on single-account `origin/main` approval receipts (and remember single-account receipts protect against bugs/flags/prompt-injection, not a compromised dev host with push access).
3. **Review & merge Draft PR `#3`** (`https://github.com/UniAiOwner/AiForge/pull/3`) once laptop validation passes.
4. **Optional small cleanup:** `benchmarks/runner.py` creates `$AIFORGE_DATA_DIR/runs/` with default `0o755` (parent is `0o700`, files inside are `0o600`).
5. **LOC honesty:** Actual size (`src/aiforge/` `6,215 L`, `tests/` `3,148 L`, `benchmarks/` `3,060 L`) exceeded the pre-code estimate (`docs/ADR-001.md` is `59 L`).
6. **JSONL scale ceiling:** `O(N)` verify-on-append fits ~5k events (~10 MB); >10k events or multi-host triggers swapping behind the store interface to SQLite WAL.
7. **`UniForge` compatibility:** Frozen `UniForge` still calls the deferred `aiforge_dialogue_step` tool + `uv run` — do not assume drop-in compatibility until updated separately in `UniForge`.

---

## 7. Laptop Quick-Start & Prompt for Laptop Antigravity

```bash
git clone https://github.com/UniAiOwner/AiForge.git
cd AiForge
git checkout feat/v2.5-unified-core
PYTHONPATH=src python3 -m unittest discover -s tests -v
agy plugin validate --strict .
```

**Full sanitized conversation & artifact archive:** See [`docs/memory/README.md`](memory/README.md) and [`docs/memory/CONVERSATION_LOG.md`](memory/CONVERSATION_LOG.md) (all 7 sanitized plans, audits, briefing pack, and mindmap HTML are stored in `docs/memory/`).

**Paste this first message to Antigravity on your laptop:**
```text
Read docs/HANDOFF_MEMORY.md, docs/ADR-001.md, and docs/memory/CONVERSATION_LOG.md first.
We are on branch feat/v2.5-unified-core (Draft PR #3) of UniAiOwner/AiForge.
Run:
1. PYTHONPATH=src python3 -m unittest discover -s tests -v
2. agy plugin validate --strict .
3. Check live MCP discovery for the 5 canonical tools in mcp_config.json.
Report exact PASS/FAIL/BLOCKED results concisely. Do not modify UniForge or auto-merge main.
```
