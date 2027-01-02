> **Archived Session Artifact (Sanitized for Public Repo)** — original `aiforge_master_plan_v2_5.md`.
> VM paths, private issue references, and placeholder IDs redacted. For current live truth, read `docs/HANDOFF_MEMORY.md` and `docs/ADR-001.md` first.

# AiForge v2.5 Master Plan (Swarm-Designed & Red-Team Verified)

> **Status:** Planning baseline only — **zero edits, zero pushes, zero `UniForge` changes made.**
> **Pre-Execution Score:** **`8.7 / 10`** *(up from `5.5 / 10` v2.2 and `6.4 / 10` v2.3)*. Pre-execution ≠ earned score; earning `9.5+` requires executing Phases 0–4, green CI, passing `T1..T12`, running the frozen benchmark, and human-merging PR `#3`.

> [!CAUTION]
> **Live Public-Repo Safety Hazard:** `UniAiOwner/AiForge` is **`public`** (`main` unprotected, `0` workflows); `UniAiOwner/UniAI-Founder-Edition` is **`private`**. Local `main` AND `local-v2.1-offline-archive` BOTH point to `8030f2b`, which tracks `data/corpus.jsonl` (`326 KB`) + `data/quarantine.jsonl` (`1.3 KB`) referencing private Issue `#48` comments, and `origin` is set to public `AiForge.git`. **NEVER push `8030f2b` or current local `main`.**

---

## 1. Honest Category-by-Category Score (`/10`)

| Category | Score | Why (honest deductions) |
|---|---:|---|
| **Architecture** | **8.8** | Single JSONL spine, CAS, `AF-03`, 5-tool registry, fresh-clone contract. *(− `O(N)` append ceiling ~5k events; deliberate `aiforge_dialogue_step` break vs frozen `UniForge`.)* |
| **Security / Governance** | **8.5** | Out-of-band receipt, honest `fencing.py`, strict MCP caps/redaction, public-repo CI gate. *(− VM holds `sudo NOPASSWD: ALL` & `UniAiOwner` push token; `main` still unprotected; local `8030f2b` hazard.)* |
| **Scientific Rigor** | **8.7** | Dual-env `z3`, non-tautological F1/F2/F3, H1/H2a/H2b/H3/H4, Wilson/bootstrap/McNemar, lit gate. *(− `n=20` F2 planted-SAT `±20.1 pts`, `n=40`/family `±14.8 pts`; single-VM CPU only; no real PDFs yet.)* |
| **Scope / Simplicity** | **8.9** | 0-dep stdlib core, `<100`-line ADR (~96% doc cut), 1 integration branch. *(− `~2.9K` `src/` + `~1.1K` `benchmarks/` requires staged Phases 0–4.)* |
| **Implementation Readiness** | **8.6** | Measured baselines, exact port/drop matrix, patched CI YAML, `T1..T12`, rollbacks. *(− `agy` absent on headless VM; ports/CI YAML/`benchmarks/` unexecuted.)* |
| **Overall Pre-Execution Plan** | **8.7 / 10** | All 9 prior P0/P1/P2 defects and all 4 cross-specialist P1 contradictions closed & spot-checked. |

---

## 2. All 9 Prior Defects — Closed

- **P0 #1 Persistence:** Extended pure-stdlib hash-chained JSONL (`runs.jsonl`, `ledger/claims.jsonl`, `afir/events.jsonl`) with CAS & `AF-03` idempotency.
- **P0 #2 Isolated `z3`:** 0-dep `.venv/` + optional `.venv-verify/` (`z3-solver==5.5.0.0`).
- **P1 #3 Benchmark & kill rules:** Non-tautological F1/F2/F3, disjoint `dev`/`test`, H1/H2a/H2b/H3/H4, `<60s`, Wilson/bootstrap/McNemar.
- **P1 #4 Human approval:** Out-of-band `origin/main` receipt + orthogonal `review_state` (phone-usable via GitHub Mobile/web PR merge).
- **P1 #5 Single MCP registry:** 5 underscore tools, `"aliases": prohibited`, unified `aiforge-mcp/1.0` error map.
- **P1 #6 Measured LOC budget:** Complete file-by-file split including `approvals.py`, `contracts.py`, `evidence.py`, `service.py` guards, and `benchmarks/`.
- **P2 #7 Honest `fencing.py`:** 64-bit nonce + ANSI/bidi/HTML escape + caps + explicit *does / does-not prevent* table.
- **P2 #8 Minimal docs:** `<100`-line `docs/ADR-001.md` replacing `phase3`'s `6,316` doc lines (~96% cut).
- **P2 #9 Fresh-clone startup:** `python3 -u -m aiforge.mcp_server` + lazy `AIFORGE_DATA_DIR` fallback (no `.venv`, `uv`, or `PLUGIN_DATA` crash).

---

## 3. Unified Architecture Contracts

### A. Persistence Spine (`$AIFORGE_DATA_DIR`, POSIX local FS, `0o700` dirs / `0o600` files)
- **Source of Truth** (append-only SHA-256 `prev_hash`-chained JSONL, Unicode NFC + `sort_keys=True` + `allow_nan=False`):
  - `runs.jsonl` (**`aiforge-run/0.2`**, reads `0.1`); raw per-instance `<exp_id>.instances.jsonl` under `$AIFORGE_DATA_DIR/runs/` (never in git).
  - `ledger/claims.jsonl` (**`aiforge-ledger/0.2`**, reads `0.1`).
  - `afir/events.jsonl` (**`aiforge-afir-event/0.1`**).
  - `corpus.jsonl`, `quarantine.jsonl` (soft quarantine only; never hard-deleted).
- **Derived index only:** `search.db` (SQLite FTS5, `0o600`, rebuildable from `corpus.jsonl`; MCP opens `?mode=ro`, `uri=True`).
- **CAS & `AF-03`:** Single-file atomic event line (no 2PC, no separate `idempotency.jsonl`). Strict non-negative int `expected_rev` (reject `bool`) → mismatch = `CONFLICT_STALE_REVISION`. `request_id`/`correlation_id` = trace IDs (excluded from hash). Required `idempotency_key` (`^[A-Za-z0-9._:-]{1,128}$`) scoped to `(operation, project_id, idempotency_key)` + full-payload NFC `request_fingerprint` (replay returns `idempotent_replay: true`; mismatch = `DUPLICATE_REQUEST_MISMATCH`).
- **Locking & crash:** Shared helper in `experiments.py` using `os.O_NOFOLLOW|O_CREAT|O_RDWR` `0o600` + `flock(LOCK_EX/LOCK_SH)` (zero nested locks) + `fsync` + `dir_fsync`. Torn tail fails closed (`INVARIANT_VIOLATION`). Scale ceiling: ~5k events (~10 MB); >10k events or multi-host triggers swap behind store interface to `0o600` SQLite WAL.
- **Orthogonal governance state:** Epistemic `CLAIM_STATUSES` stays `{UNKNOWN, PROPOSED, EXPERIMENTAL, VALIDATED, REPRODUCED, ESTABLISHED, REJECTED}` (`PENDING_HUMAN_REVIEW` is **not** added there). Separate **`review_state` ∈ `{DRAFT, PENDING_HUMAN_REVIEW, HUMAN_APPROVED, HUMAN_REJECTED}`** lives on both `claims` and `afir/events.jsonl`; attaching `PRIMARY_EXPERIMENT` or `AFIR_PUBLISHED` forces `PENDING_HUMAN_REVIEW`.

### B. Canonical 5-Tool MCP Registry (`aiforge-mcp/1.0`, `"aliases": prohibited`)

| Tool | Class | Key Inputs (+ opt `request_id`, `correlation_id`) | Key Outputs / Side Effect |
|---|---|---|---|
| `aiforge_search` | READ | **req** `project_scope` (`1..64`, no `null`/`""`/`"*"`), `query` (`1..256`, `<=32` tokens), opt `limit` (`1..10`, def `5`; CLI `1..9`) | `hits[{rank,doc_id,project_scope,score,title,source_ref,date,has_tacit_signal,fenced_snippet}]`, `total_returned`, `scope`, `truncated` (`search.db?mode=ro`) |
| `aiforge_claim_record` | WRITE | `action` (`register_claim` \| `add_evidence`), `project_scope`, `claim_id`, `idempotency_key`; `add_evidence`: `direction` (`SUPPORT` \| `COUNTER` \| `METHOD_LIMITATION`), `source_tier` (`PRIMARY_EXPERIMENT` \| `PREPRINT` \| `CODE_REPO` \| `SECONDARY_SUMMARY` \| `HUMAN_NOTE`), `source_ref`, fenced `summary`, `uncertainty`, `experiment_run_sha256` (req & verified in `runs.jsonl` for `PRIMARY_EXPERIMENT`) | `event_id`, `claim_id`, `action`, `status`, `review_state`, `event_sha256`, `idempotent_replay` (forbids `REPRODUCTION`/`PEER_REVIEWED_PAPER` promotions) |
| `aiforge_afir_validate` | READ | `document` (AF-IR v1 dict, `<=200 KiB`) | `valid`, `validator_version`, `structural_errors`, `semantic_errors`, `warnings`, `canonical_hash_preview` (`isError:false` even if `valid:false`) |
| `aiforge_afir_publish` | WRITE | `project_id`, `document` (`<=200 KiB`), `expected_rev` (`int>=0`), `idempotency_key`, opt `actor_context` | `event_id`, `project_id`, `afir_id`, `revision`, `parent_revision`, `content_hash`, `event_sha256`, `review_state:"PENDING_HUMAN_REVIEW"`, `idempotent_replay` |
| `aiforge_afir_get` | READ | `project_id`, opt `revision` (`int>=1` \| `null`) | `event_id`, `project_id`, `afir_id`, `revision`, `parent_revision`, `content_hash`, `hash_verified:true`, `event_sha256`, `validator_version`, `review_state`, `document` |

- **Deferred:** `aiforge_dialogue_step` *(deliberate breaking change vs frozen `UniForge/dialogue_orchestrator.py:82`)*, `aiforge_project_{create,get_context}`, `aiforge_plan_create` (Doc 11 only), `aiforge_assurance_record_result`, `aiforge_evidence_record`, `aiforge_claim_evaluate`, `aiforge_claim_transition` (out-of-band CLI only), `aiforge_ledger_{list,show}`.
- **Doc 11 supersession note:** *Doc 11 is superseded for v2.5 by `docs/ADR-001.md`: canonical MCP names are the 5 underscore tools above with aliases prohibited.*
- **Hard caps & safety:** Inbound `262,144 B` (`readline(262145)`), outbound `262,144 B`, `document <= 204,800 B`, depth `<=16`, list `<=64`, timeout `5.0s` (`busy_timeout=1000ms`), `additionalProperties: false`, strict bool-free types, **0 subprocesses in MCP handlers**, **0 writes outside `$AIFORGE_DATA_DIR`**, output token/path redaction.
- **Error map:**
  - **JSON-RPC:** `-32700` (bad JSON/UTF-8/`NaN`/`Inf`), `-32600` (missing/bad `"jsonrpc":"2.0"`, non-dict, frame `>256 KiB`, depth `>16`), `-32601` (unknown method), `-32602` (non-dict `params`/`arguments`, non-str tool name).
  - **Tool (`isError:true`, `error:{code,message,retryable,details:{reason,...},correlation_id}`):** `INVALID_ARGUMENT`, `SCHEMA_UNSUPPORTED`, `NOT_FOUND`, `CONFLICT_STALE_REVISION`, `DUPLICATE_REQUEST_MISMATCH`, `POLICY_DENIED` (`HUMAN_APPROVAL_REQUIRED`, `INVALID_APPROVAL_RECEIPT`, `PATH_CONFINEMENT_VIOLATION`, `SCOPE_VIOLATION`, `TRUST_TIER_DENIED`), `EVIDENCE_INSUFFICIENT`, `INVARIANT_VIOLATION`, `RESOURCE_LIMIT`, `TEMPORARY_UNAVAILABLE` (`TIMEOUT`), `INTERNAL_ERROR`.
- **Fresh-clone `mcp_config.json`:** `{"mcpServers":{"aiforge":{"command":"python3","args":["-u","-m","aiforge.mcp_server"],"env":{"PYTHONDONTWRITEBYTECODE":"1","PYTHONPATH":"src"}}}}`. `resolve_data_dir()`: `AIFORGE_DATA_DIR` → `PLUGIN_DATA/aiforge` → `XDG_DATA_HOME/aiforge` (`~/.local/share/aiforge`).

### C. Security, Fencing & Phone-Usable Human Approval
- **`approvals.py` (CLI-only, never imported by MCP):** `agent_review_note` is non-authoritative. Leaving `PENDING_HUMAN_REVIEW` requires `.aiforge/approvals/<decision_id>.json` (`aiforge-human-decision/1`, pinned allowlist login, `subject_sha256`, `expires_at_utc`, unused `nonce`, exact `acknowledge_counter_event_ids`) merged onto protected `origin/main` via GitHub Mobile/web. Removes spoofable `reviewer != created_by`, bulk `acknowledge_counters=True`, `runs_path=None` bypass, and caller-set `reproduced_independently` / `falsification_triggered` booleans.
  - *Honest caveat:* Single-account `UniAiOwner` token = `github_receipt_single_account` (blocks accidental bugs/prompt-injection/flags, NOT a compromised VM with `sudo NOPASSWD: ALL` + push token).
- **`fencing.py`:** `MAX_LOCATOR_CHARS=256`, `MAX_EXCERPT_CHARS=4000`, strip ANSI/control/bidi/zero-width chars, `raw_sha256` before truncation, `html.escape(..., quote=True)`, 64-bit nonce `<untrusted_source_{nonce}>`. **DOES prevent:** delimiter/attr breakout, ANSI/bidi spoofing, prompt stuffing. **DOES NOT prevent:** semantic prompt injection into LLM weights. Defense-in-depth: typed schemas + read-only tool split + `PENDING_HUMAN_REVIEW` gate + `trust="UNVERIFIED"` tagging.
- **Public-repo hygiene:** Keep `plugin.json` `Proprietary` + preserve `LICENSES/unigov-LICENSE` & `PROVENANCE.md`. Extend `4c04b33:.gitignore` with `.venv-verify/`, `*.db-*`, `*.sqlite-*`, `*.jsonl`, `ledger/`, `experiments/*.jsonl`, `*.pem`, `*.key`, `*.p12`.
- **12 Mandatory Negative Security Tests (`T1..T12`):** Spoofed reviewer, forged/stale/replayed receipt, unverified primary SHA, fence breakout/ANSI/bidi/overflow, smuggled flags (`allow_synthetic_unverified`/`cmd`), JSON-RPC framing/NaN/65KB+/depth-17, schema-vs-runtime drift, path traversal/symlink (`O_NOFOLLOW`), cross-project scope leak, secret/host-path redaction, DoS/timeout, privacy/license CI gate (dynamic canary concatenation).

### D. Dual-Env `z3` & Non-Tautological Phase 3 Benchmark
- **Environments:** `.venv/` stays 0-dep (`dependencies=[]`). Optional `[verify] = ["z3-solver==5.5.0.0"]` lives in gitignored `.venv-verify/`. Resolution: `$AIFORGE_VERIFY_PYTHON` → `.venv-verify/bin/python` → `python3`. Missing `z3`: core/Arm A+B = `SKIP` (exit `0`); explicit Arm C = `BLOCKED` (exit `2`). Persistent JSONL worker pays `158.5 ms` import once; parent enforces `500ms + budget_ms` wall deadline.
- **Suite (`<60s` Xeon CPU — `41.8s` 1-core `50/250ms` + `42.5s` 4-core `1000ms`):** F1 disjunctive scheduling, F2 graph 3-coloring near phase transition, F3 correlated 3D 0-1 MKP (`z3.Bool`) × `N={10,25,50,100,200}` (`15` cells); disjoint `dev` (`30`) / `test` (`120`) + `150` adversarial mutated candidates. Frozen `benchmarks/manifest_v1.json` (git-tracked, zero host paths).
- **Pre-registered kill rules (Wilson 95% CIs, stratified paired bootstrap `B=10k`, exact McNemar):**
  - **H1 (Arm B verifier):** `0/150` FA (UB `<=2.5%`), `0/120` FR, `p95<=5.0ms`; else `FALSIFIED`.
  - **H2a (pooled verified sat/unsat, `n=120`, `@250ms`):** C − A `>=+20 pts` (McNemar `p<0.01`, boot LB `>=+10 pts`), TO@250 `<=35%`, TO@1000 `<=20%`, RSS `<=256 MB`, wall `p95<=450ms` *(deliberate strict ceiling — flags F1 `N=200` `497.3ms` as `METHOD_LIMITATION`)*.
  - **H2b (non-conflated known-SAT):** union-known-SAT McNemar `p<0.05` & boot LB `>0` (else claim limited to *"UNSAT certification only, not superior feasible search"*); planted-SAT F2 (`n=20`, `±20.1 pts`) descriptive only.
  - **H3 (hybrid rationale):** `N=200` `median(C_wall/A_wall)>=5.0×` (LB `>=3.0×`), A gap `<=5%`.
  - **H4 (encoding soundness):** `0/n_sat` Arm C models rejected by Arm B; `>=1` → hard stop `FALSIFIED`.
- **Primary literature gate:** CSV/issue rows remain `SECONDARY_SUMMARY`; `PEER_REVIEWED_PAPER` requires verified PDF/DOI + SHA-256 + date/ID check (no `<PLACEHOLDER_ARXIV_A>`); arXiv-only = `PREPRINT`; `ESTABLISHED` requires `>=2` independent primary refs + human receipt.

---

## 4. Measured LOC Budget & CI Spec

- **`src/aiforge/`:** **`~2,905 L`** (`0` non-stdlib imports; drops `storage.py` `993`, `invention_proof.py` `293`, `p3/mcp_server.py` `244`, `adapters/*` `182`, `pydantic`, `mcp==2.0.0`, `uv.lock`, `dev_logs.txt`).
- **`tests/`:** **`~2,179 L`** (core `1,959` + `test_benchmark.py` `220`, including ported `phase3` edge cases + `T1..T12`).
- **`benchmarks/`:** **`~1,140 L`** (`910` stdlib + `185` optional `z3` worker + `45` manifest).
- **`docs/`:** **`~241 L`** (`docs/ADR-001.md <=95` + `README.md ~60` + `PROVENANCE.md 86` — **~96% smaller than `phase3`'s `6,316 L`**).
- **Config/CI/licenses:** `~248 L`. **Grand total:** `~6,713 L` (staged).

**Fast CI (`.github/workflows/ci.yml`, `<10s` on `ubuntu-latest`):**
1. Required files present (`LICENSES/unigov-LICENSE`, `PROVENANCE.md`, `docs/ADR-001.md`) + `ADR-001.md < 100` lines.
2. Forbidden-path regex gate (`data/`, `_archive/`, `.venv(-verify)?/`, `venv/`, `ledger/`, `.env` excl. `.env.example`, `*.db*`, `*.sqlite*`, `*.jsonl`, `*.pem`, `*.key`, `*.p12`, `dev_logs.txt`, `uv.lock`) — `benchmarks/manifest_v1.json` allowed.
3. Secret / private-ref / placeholder scan (`gh[pousr]_`, `github_pat_`, `AKIA`, `ASIA`, `PRIVATE KEY`, `sk-`, `xox[baprs]-`, `AIza`, `FIREBASE_TOKEN`, `GOOGLE_APPLICATION_CREDENTIALS`, `<LEGACY_HOME>`, `<LEGACY_MEDIA>`, `<PLACEHOLDER_ARXIV_A>`, `<PLACEHOLDER_ARXIV_B>`, `<PRIVATE_REPO_ISSUES>/`, `<LOCAL_COMMENTS_SAMPLE_JSON>`, `<LOCAL_PAPERS_CSV>`).
4. Pure-stdlib AST import audit on `src/aiforge/`.
5. `ruff`: `--select E9,F63,F7,F82,F401,F841,F541,E402,W src tests` *(+ `benchmarks` in Phase 3)*.
6. Clean-clone `PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -v`.
7. `agy plugin validate --strict .` marked **`BLOCKED`** on headless Linux/GH runners (`agy` absent).

---

## 5. Phased Execution, Branch/PR Table & Rollbacks

| Phase | Deliverables | `PASS` Gate / `BLOCKED` | Rollback |
|---|---|---|---|
| **0. Branch prep** | Keep `local-v2.1-offline-archive` (`8030f2b`, local-only forever); create `feat/v2.5-unified-core` from `origin/main` (`2c72111`) seeded from `4c04b33` | 0 `data/` tracked, `8030f2b` unpushed | `git checkout -B feat/v2.5-unified-core origin/main` |
| **1. Core + AF-IR + Spine** | `config`, `contracts`, `canonical`, `evidence` enums, `afir_schema`, `validator`, `experiments 0.2`, `ledger 0.2` (`review_state`), `afir_store`, ported tests, `harness` `F401` fix | 0 non-stdlib, golden SHA/CAS/tamper/2-thread tests green | `git revert --no-edit <sha>` |
| **2. Security + MCP + CI + ADR** | `fencing`, CLI-only `approvals`, 5-tool `mcp_server`, `mcp_config.json`, `ADR-001.md`, `.gitignore`, `ci.yml`, `T1..T12` | `T1..T12` pass, `env -i` fresh-clone stdio OK, CI `<10s` green; `agy validate` = **`BLOCKED`** | `git revert --no-edit <sha>` |
| **3. `[verify]` Benchmark** | `[verify]` extra, `benchmarks/*`, frozen `manifest_v1.json`, `test_benchmark.py` | Clean `SKIP`/`BLOCKED` w/o `z3`; H1–H4 + CIs logged to `runs.jsonl` → `ledger` → `PENDING_HUMAN_REVIEW` | `git revert --no-edit <sha>` |
| **4. Draft PR `#3` & Archive** | Open Draft PR `#3` (`feat/v2.5-unified-core` → `main`), enable branch protection, tag archives before closing PR `#1`/`#2` unmerged | Human reviews & merges PR `#3` | `git revert -m 1 <merge-sha>` |

**Branch disposition:** PR `#1` (`24c5b01`) → tag `archive/pr1-docs-vision-and-plan`, close unmerged; PR `#2` (`c9c2cf2`) → tag `archive/pr2-m0-host-feasibility`, close unmerged; `feat/phase{1,2,3}-*` → archive tags; `feat/v2.1-thin-slice` (`4c04b33`) → base for `v2.5`, tag post-merge; `local-v2.1-offline-archive` (`8030f2b`) → **local-only forever, NEVER push**.

---

## 6. Residual Honest Limits
1. Real Antigravity host discovery & `agy plugin validate --strict .` remain `UNVERIFIED_ON_HEADLESS_VM`.
2. Single-account `UniAiOwner` GitHub receipts + VM `sudo NOPASSWD: ALL` do NOT stop a compromised VM holding the push token.
3. `O(N)` JSONL verify-on-append degrades past ~5k events (~10 MB); multi-host/NFS locking unsupported.
4. Benchmark runtimes (`41.8s`/`42.5s`) and H1–H4 outcomes are calibrated from probes — actual run results cannot be predicted pre-execution.
5. `n=40`/family (`±14.8 pts`) and `n=20` F2 planted-SAT (`±20.1 pts`) are underpowered for tight per-family gating.
6. Corpus currently holds secondary CSV/issue summaries only (zero primary PDF/DOI verification yet).
7. `UniForge` (`dialogue_orchestrator.py:82`, `mcp_bridge.py:58`) stays frozen and incompatible with `v2.5`'s dropped `aiforge_dialogue_step` + `uv run` removal unless updated separately in `UniForge`.
8. `LICENSES`: `unimemory`/`univerify`/`uniskill` lack standalone `LICENSE` files; 6 `core_utils` are `UNIFORGE_ROOT_UNDECLARED` (documented in `PROVENANCE.md`).
