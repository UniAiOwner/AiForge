> **Archived Session Artifact (Sanitized for Public Repo)** — original `aiforge_uniforge_copy_list.md`.
> VM paths, private issue references, and placeholder IDs redacted. For current live truth, read `docs/HANDOFF_MEMORY.md` and `docs/ADR-001.md` first.

# UniForge → Standalone `AiForge`: Cherry-Pick Copy & Upgrade List

**Status:** `DRAFT FOR APPROVAL — ZERO FILES COPIED YET`  
**Principle:** Copy only **real, working, license-clean building blocks** into a **separate `AiForge`** codebase — **never** clone fake stubs, buggy gates, or `UniForge` ecosystem bloat (`ui_designer`, ERP/Android engines, duplicate DBs).

---

## 1. Harsh Red-Team Score on My Own Plan v1.0 (Why Cherry-Picking Beats Over-Planning)

My `aiforge_master_plan_v1.md` got **brutally rejected** by the grading swarm:
- **`principal-critic`:** Architectural Simplicity **`2.5/10`** · Solo-Founder Executability **`2.0/10`** · Real-World ROI **`1.5/10`**
  - *Core hit:* Said "zero duplicate DBs", then proposed 2 new SQLite DBs + 14 tables + 10+ schemas + 9–18 month solo enterprise theater!
- **`ai-scientist-critic`:** Scientific Depth **`2.0/10`** · Innovation/Discovery **`1.0/10`** · Benchmark Realism **`2.5/10`**
  - *Core hit:* 90% bureaucratic plumbing wrapping an **empty brain** — zero real discovery math (CEGIS/VOI/PC-causal/MDL), zero local ML weights/libs, and caught **5 Potemkin stubs** inside `UniForge`!
- **`fact-checker`:** *Still running line-by-line check — will update when posted.*

> [!CAUTION]
> **If you copy `UniForge` blindly, you copy its bugs AND fake stubs too!** Use the cherry-pick list below instead.

---

## 2. Bucket A — **COPY & KEEP (Clean, Real, High-Value Building Blocks)**

### A1. Memory & Bitemporal Knowledge (from `packages/unimemory`, **MIT**)
*Copy selectively — do NOT copy all `106` files (`28,969` LOC); skip `codebase_vfs`, `objectgraph`, `digital_twin`, `prompt_memory`, `unigov_adapter`.*
- `db.py` (strip migrations down to clean v1 baseline for `AiForge` — keep WAL, FTS5, `semantic_triplets` bitemporal `valid_from/tx_from`, `semantic_predicate_policies`, `project_conflicts`)
- `models.py`, `exceptions.py`, `config.py`, `migrator.py`
- `semantic.py`, `semantic_neighborhood.py`, `episodic.py`, `working.py`, `retriever.py`, `beacon.py`
- `graph_intelligence/`: `contracts.py`, `fusion.py`, `promotion.py`, `shadow.py`, `temporal/` *(skip `benchmarks/` initially)*
- `project_intelligence/`: `proposals.py`, `proposal_governance.py`, `proposal_staging.py`, `reconciler.py`, `resolution.py`, `event_signing.py`, `event_verification.py`, `global_provenance.py`, `global_sharing.py` *(PII scrubbing!)*

### A2. Verification, Z3 Proofs & Evidence (from `packages/univerify`, **MIT** — `8,309` LOC)
- `formal/`: `models.py`, `solver.py`, `termination.py` + `z3_prover.py` (**real Z3 `5.5.0`!**)
- `evidence/`: `artifact_identity.py`, `attestation.py`, `canonicalization.py`, `manifest.py`, `replay_store.py`, `trust_registry.py`, `verification.py`, `independent_verifier.py`
- `decision/`: `evaluator.py`, `policy.py`
- `mutation_models.py`, `mutation_worker.py` (real fork-isolated mutation + Wilson 95% CI!)
- `redaction.py`, `sbom.py`, `sbom_models.py`, `gatekeeper.py`, `assurance_gate.py`, `invariants.py`

### A3. Skill Learning & Routing Mechanics (from `packages/uniskill`, **MIT** — select files only)
- `learning_telemetry.py` (real Thompson/UCB1 + Wilson 95% LB auto-quarantine!)
- `learning_models.py`, `learning_lifecycle.py`, `promotion_engine.py`, `promotion_models.py`
- `economizer.py`, `evaluator.py`, `invariants.py` *(skip `ecosystem.py`, `cli_ops.py`, `objectgraph_skill_adapter.py`)*

### A4. Runtime, Safety & Utilities (from `src/uniforge/`)
- `resume.py` (`381` LOC — atomic `tmp + fsync + os.replace` checkpoints!)
- `sqlite_utils.py` (`61` LOC — clean SQLite connection helper)
- `memory_routing.py` (`65` LOC — strict `project_id` isolation)
- `mcp_bridge.py` (`229` LOC — stdio JSON-RPC 2.0 client to talk to `UniForge`!)
- `soak_observer.py` (`148` LOC — template for bounded daily health tick)
- `self_awareness.py` (`485` LOC — Tarjan SCC cycle & blast-radius analyzer)
- `packages/unitie/src/unitie/ledger.py`, `contracts.py`, `redaction.py` *(**WARNING:** `unitie` license is `UNDECLARED` — add license decision first!)*
- `packages/unigov/src/unigov/`: `uf3_contracts.py` (17-state FSM), `turn_ledger.py` (hash-chained WAL turn log + secret redaction), `auth_provider.py`, `credential_issuer.py`, `credential_verifier.py`, `cedar_policy.py` *(**WARNING:** `unigov` license is `UNDECLARED`!)*

---

## 3. Bucket B — **COPY ONLY AFTER FIXING KNOWN BUGS**

| Source Path | License | Bug / Flaw Found (Fix Right After Copy!) |
|---|---|---|
| `src/uniforge/dialogue_orchestrator.py` | undeclared | Breaks on Turn-1 `"ACCEPT"` before verifier runs; misclassifies missing proof as `"TEST_FAILURE"`; ignores `fenced_text` |
| `src/uniforge/evidence_rag.py` | undeclared | `INSERT OR REPLACE` erases history; `TEXT` confidence collapses `'0.85'` → `0.75`; watermark column mismatch |
| `src/uniforge/evolution_orchestrator.py` | undeclared | String default `human_approved_by="founder"`, `allow_synthetic_unverified`, hardcoded `isolation_verified=True` |
| `src/uniforge/scheduler.py` | undeclared | Non-atomic `write_text`, no `flock`/overlap lock, unsandboxed `subprocess.run`, `[:300]` truncation |
| `src/uniforge/uniacf_bridge.py` | undeclared | Silent no-op when `UniACF` absent + hardcoded `wall_seconds=0.5, tokens=200` |
| `packages/unimemory/.../engine_maintenance.py` | MIT | Decays `semantic_triplets` `<0.15` (violates `P08`!) & auto-promotes `procedural_invariants` at `min_recurrence=2` |
| `packages/unimemory/.../event_key_providers.py` | MIT | Generates unencrypted PKCS8 Ed25519 keys (`NoEncryption()`) |
| `packages/uniexec/` (`23` files, `5,426` LOC) | **Proprietary** | Check license before copying; keep fail-closed (no host bypass), requires delegated cgroup v2 on CI/host |
| `packages/unibus/` (`13` files, `2,707` LOC) | **Proprietary / undefined** | Clarify license before copying; useful only if `AiForge` needs multi-process IPC |

---

## 4. Bucket C — **DO NOT COPY (Potemkin Stubs, Bugs, or Wrong Ecosystem)**

| Source Path | Why NOT to Copy |
|---|---|
| `src/uniforge/invention_engine.py` | **Potemkin stub:** `_build_candidates()` returns 2 hardcoded templates + `"invariant_detail " * 260` padding! Keep only `_fetch_openalex`/`_fetch_arxiv` if needed. |
| `packages/unitie/.../evolution.py` | **Potemkin stub:** single `if commit_delta_churn == "degrading"` rule with hardcoded `confidence=0.6` — NOT real causal discovery. |
| `packages/unitie/.../simulation.py` | **Potemkin stub:** undirected DFS reachability (`s→t` AND `t→s`) — NOT a dynamics or world model. |
| `packages/councils/src/councils/deliberation/mcts_planner.py` | **Potemkin stub:** hardcoded keyword snippets (`assert hmac.compare_digest('abc', 'abc')`, `touch_dp = 48`). |
| `src/uniforge/uf_bm_runner.py` (keep stats helper only!) | Paired bootstrap/Wilcoxon/Holm code is good, **DO NOT copy** its 10 hardcoded 3-word substring `_HELD_OUT_TASKS`! |
| `packages/unireview/src/unireview/remediate.py` | Direct host `subprocess.run` bypassing `UniExec` sandbox! |
| `packages/ui_designer/` (`126` files, `24,208` LOC) | Wrong ecosystem (Android/UI design) + hardcoded `<LEGACY_MEDIA>/.../UniInstaVault` JPG paths! |
| `src/uniforge/android_engine*.py`, `kotlin_wiring.py`, `web_audit.py`, `firebase_audit.py`, `genesis*.py` | `UniForge` product-building code, zero place inside `AiForge`! |
| `packages/unigov/` whole package (`108` files, `33,505` LOC) | Way too heavy (`textual`, `google-genai`, `pillow`, `uniwatch`, etc.) — copy only the 6 small contract/auth files listed in A4! |
| `packages/uniwatch/` (`8` files, `1,335` LOC) | Filesystem watcher for coding projects, unnecessary in `AiForge` V1. |

---

## 5. Bucket D — **MUST BUILD GENUINELY NEW IN `AiForge` (Does NOT Exist in `UniForge`)**

To make `AiForge` **genuinely better than `UniForge`** (and fix the "empty brain" critique!):
1. **Real Formal Discovery Engine (CPU-runnable with `numpy + scipy + z3`):**
   - **CEGIS** (Counterexample-Guided Inductive Synthesis) proposing AST/policy/memory-update rules checked against Z3 counterexamples
   - **Real Causal Discovery** (constraint-based PC / partial-correlation CI tests + randomized A/B intervention design) replacing `unitie`'s 1-`if` stub
   - **MDL + OOD Generalization Scorer** (separating true compressed discovery from template memorization)
2. **Decision-Theoretic Budget & Uncertainty Core:**
   - Replace ad-hoc `BATS max(...)` ratio with **Expected Value of Information (`VOI / marginal_cost`)** + proper scoring rules (Brier/log-loss) + conformal calibration
   - Split maturity into **3 orthogonal axes**: `epistemic_basis`, `replication_state`, `scoped_verdict` (with scope predicate so refuted ideas aren't permanently buried!)
3. **Minimal Thin-Slice Experiment Harness (Single JSONL Log First!):**
   - One reproducible experiment log (`runs.jsonl`, zero premature 14-table fortress!) with pinned git SHA, seeds, hardware, and raw traces
   - One **real pure-CPU experiment** on Day 1 (e.g., synthetic bitemporal belief-revision + causal intervention benchmark comparing Bayesian/rate-distortion update vs BM25 vs Ebbinghaus decay)
4. **Minimal `aiforge_dialogue_step` MCP Server + Clean Repo/License:**
   - First choose **one home** (e.g. local copy of `UniAiOwner/AiForge` — keep `Proprietary` or clarify license!) and **one flat clean package** (`src/aiforge/`), zero cross-imports into `UniForge` — communicate **only** via MCP!
5. **Phone-Friendly Approval Digest:**
   - Compact 5-line diff + decision summary (`APPROVE / REJECT / DEFER`) instead of giant schemas.
