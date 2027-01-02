> **Archived Session Artifact (Sanitized for Public Repo)** — original `aiforge_master_plan_v1.md`.
> VM paths, private issue references, and placeholder IDs redacted. For current live truth, read `docs/HANDOFF_MEMORY.md` and `docs/ADR-001.md` first.

# AiForge Master Research, Architecture & Engineering Plan — v1.0

**Status:** `DRAFT FOR FOUNDER APPROVAL — OFFLINE ONLY (ZERO GITHUB WRITES)`  
**Prepared:** `2027-01-01` (4-Specialist Swarm: `systems-architect`, `evidence-scientist`, `runtime-ops`, `assurance-auditor` + live `UniForge v3.0.0` audit)  
**Primary Grounding:** Local [UniForge](file://<VM_HOME>/UniAiOwner/UniForge) (`648f4e2` + 37 uncommitted offline edits), `~/.unicortex/brain_memory.db` (`AiForge_UniAi_Vision`: `46` FTS5 docs, `22` triplets, `24` evidence rows), [scispace_papers-8g9pme.csv](file://<VM_HOME>/upload/e034d7ff-894c-41c5-af22-6b287e4b7850/scispace_papers-8g9pme.csv) (`16` papers), and [MASTER-EXECUTION-PLAN.md](file://<VM_HOME>/UniAiOwner/UniAI-Founder-Edition/planning/UAI-FC-01/MASTER-EXECUTION-PLAN.md).

> [!IMPORTANT]
> **Empirical Baseline (`uniforge evolve awareness --no-persist`):**
> `578` modules · `326` test files (`321` `test_*.py`) · `141,335` LOC · `Tarjan SCC Cycles: 0` · `Untested High-Blast (>=3): 0`.  
> **Locked Kernels (DO NOT mutate destructively):** `unimemory.db` (`1,028` LOC, blast `54`, migrations v1–v14) & `unigov.db` (`722` LOC, blast `34`).  
> **Unmounted Sibling Repos:** `../AiForge` and `../UniACF` are **not** present locally. GitHub `UniAiOwner/AiForge` holds only a 4-file `v0.1.0` charter (`plugin.json`, `rules/AGENTS.md`, `skills/aiforge-foundation/SKILL.md`, `.gitignore`).  
> **Hard Execution Rule:** `MASTER-EXECUTION-PLAN.md` authorizes planning/spec work only until Founder approves implementation. **Zero** GitHub writes, merges, spend, or self-promotions.

---

## 1. Strategic Identity & Tri-System Architecture

> **AiForge** discovers & engineers intelligence · **UniAi** embodies intelligence · **UniForge** builds & evolves the Uni ecosystem · **Antigravity** executes · **Human Founder** decides.

- **Proposed Research Philosophy (Pending Founder Ratification):** `All AI fields` + `Balanced` (discovery & engineering) + `Both` (master existing science & pursue original discoveries).
- **Architectural Direction:** Retain **ACOA** as the higher-level cognitive constitution; implement **State-Centric, Model-Independent Hybrid Cognitive Architecture** (models are replaceable capabilities, state & governance are canonical).

```mermaid
flowchart LR
    HF["Human Founder (Key 2 Authority)"] --> AG["Antigravity (Executor)"]
    HF --> AF["AiForge (8 Protocol Subsystems)"]
    AF -->|"AF-IR v0.1 + EvidenceManifest (stdio MCP)"| UF["UniForge v3.0.0 (UniGov/Memory/Verify/Exec)"]
    UF -->|"Verified Specs & Skill/Model Cards"| UA["UniAi (6 Pillars · 8-State Runtime)"]
    AG -->|"Scoped Edits & Tool Runs"| UF
    UF -->|"Key 1 Receipts, Drift & P14 Harm Traces"| AF
    UA -->|"Real-World Feedback (L0 Immutable)"| AF
```

| Boundary | Protocol / Channel | Owns / Writes | Hard Prohibition |
|---|---|---|---|
| **AiForge ↔ UniForge** | Stdio JSON-RPC 2.0 MCP (`aiforge_dialogue_step`, `aiforge_paradigm_recommend`, `aiforge_causal_evaluate`) + `untrusted-source` fencing | **AiForge:** hypotheses, `AF-IR` drafts, experiments, routing specs. **UniForge:** `unigov` DAG, `UniMemory`, `UniVerify`/`UniReview`, builds | AiForge cannot write `.unigov/state.db`, `brain_memory.db`, or self-accept proposals |
| **AiForge → UniAi** | Versioned `AF-IR v0.1` + certified `EvidenceManifest` + benchmarked model/skill cards | **UniAi:** embodies 6 pillars (Understanding, Continuity, Intelligence, Agency, Evolution, Sovereignty) | Experimental branches cannot enter UniAi without benchmark + Key 1 + Key 2 |
| **UniForge ↔ Antigravity** | `src/uniforge/mcp_server.py` (32 tools) + `unigov mcp-serve` + CLI | **Antigravity:** executes authorized code/tool edits within task claims | Cannot bypass `UniGov`, `Law-000`, or modify locked kernels casually |
| **All ↔ Human Founder** | Ed25519 `HumanApprovalCredential` + out-of-band Key 2 + `approval_records` (`actor_type IN ('human','governor','founder')`) | Final authority: spend, creds/KMS, DB migrations, public pushes, licenses, `master` merges, `C4-AC-03`, skill/model promotion | Agents never impersonate `founder`/`human` or treat silent fail-open as approval |

---

## 2. Adversarial Readiness Audit (`0–10`) & Top 5 Project Killers

| Axis | Score | Empirical Justification |
|---|---:|---|
| **Vision Clarity** | **5.5 / 10** | Crisp North Star & non-goals, but blurred by Horizon-3 sprawl (`V-JEPA 2`, neuromorphic, `UniCyber`) and `C4-AC-03` / `v2`-vs-`v3` contradictions |
| **Evidence Grounding** | **3.5 / 10** | 16 CSV summaries inflated (`0.70–0.85`), 8 `EXTERNAL_NOT_IN_CSV` gaps, 0 primary PDFs/local CPU benchmarks, stale Phase 0 doc (`2026-12-18`) |
| **Local Tooling Readiness** | **5.0 / 10** | Strong 578-module monorepo + Z3 + unprivileged `bwrap 0.9.0`; dragged down by 3 `doctor` fails (`UniExec`/`UniSkill` cgroup, systemd), `100.0%` vanity parity on `0` skills, 37 dirty files, 3.11/3.12/3.14 drift |
| **AiForge Implementation** | **2.0 / 10** | Repo not cloned locally; GitHub holds 4-file `v0.1.0` stub only; Proprietary license clash; no `aiforge.mcp_server` yet |
| **Assurance / Independence** | **2.5 / 10** | Honest `C1` disclosure, but single-author `UniAiOwner`, same-UID keys, string-default `"founder"` approvals, `allow_synthetic_unverified`, host `subprocess.run` bypass, 0 `approval_records` |

**Top 5 Failure Modes That Could Kill This Project:**
1. **Self-Certifying Illusion Theater** — single author + same-UID agents approve themselves via `"founder"` string defaults, vanity `100%` on `0` skills, `allow_synthetic_unverified=True`, and inflated CSV scores.
2. **Scope Explosion / Khichdi Collapse** — building cognitive runtime, `AiForge`, `UniCyber`, `UniEvolution`, neuromorphic/world models, and duplicate DBs before `M0` exits.
3. **License & Asset Contamination** — mixing undeclared root `UniForge`, `MIT`, `Proprietary` (`uniexec`, `AiForge`), undefined `Sovereign UniAi License`, and hardcoded scraped `UniInstaVault` JPG paths across repos.
4. **Silent Trajectory Poisoning (`P14`) & Memory Contamination** — `GLOBAL`-scoped unencrypted `brain_memory.db` with zero prompt-injection sanitization feeding `remediate.py`'s direct host `subprocess.run` while exit codes report `PASS`.
5. **Unreproducible Phantom Platform** — targeting `Python 3.14.10`, assuming `C4-AC-03` prod keys & delegated `cgroup v2` exist everywhere, referencing stale `UniForge-2.0`, and building on 37 dirty files.

---

## 3. Concrete Live Code Bugs & Contradictions Found (Must Fix in M0–M3)

Every item below was verified empirically in the local repo / DB during this swarm audit:

1. **Unilateral `ACCEPT` Two-Key Bypass** — [`dialogue_orchestrator.py`](file://<VM_HOME>/UniAiOwner/UniForge/src/uniforge/dialogue_orchestrator.py#L115-L117): breaks *before* `verifier(packet, turn)` when AiForge returns `"ACCEPT"`, allowing Turn-1 self-acceptance. *Fix:* accept only if `prev_turn_verified == True AND formal_proven == True AND packet.afir_hash == verified_hash`.
2. **Misclassified `failure_kind`** — [`dialogue_orchestrator.py`](file://<VM_HOME>/UniAiOwner/UniForge/src/uniforge/dialogue_orchestrator.py#L143): rewrites `check.passed=True, formal_proven=False` to `"TEST_FAILURE"`. *Fix:* emit `"FORMAL_PROOF_MISSING"`.
3. **Unvalidated MCP Payload & Untrusted `seen_hashes`** — [`mcp_bridge.py`](file://<VM_HOME>/UniAiOwner/UniForge/src/uniforge/mcp_bridge.py#L203-L218): `fenced_text` is built but ignored by orchestrator; `seen_hashes` echoed without local cycle check; `afir_draft` lacks strict Pydantic validation (`extra="forbid"`).
4. **Silent Fail-Open `UniACFWorkflowSession` + Fake Budget Numbers** — [`uniacf_bridge.py`](file://<VM_HOME>/UniAiOwner/UniForge/src/uniforge/uniacf_bridge.py#L111-L162): silently no-ops when `UniACF` is absent; logs hardcoded `wall_seconds=0.5, tool_calls=1, tokens=200` (violates `P16`); mismatches `decision_owner="uniforge.verifier"` vs `verifier_agent_id="univerify.gatekeeper"`.
5. **String-Default Approval & Synthetic Bypass** — [`evolution_orchestrator.py`](file://<VM_HOME>/UniAiOwner/UniForge/src/uniforge/evolution_orchestrator.py#L248-L332): defaults `human_approved_by: str = "founder"`, exposes `allow_synthetic_unverified: bool = False`, and hardcodes `isolation_verified=True`.
6. **Host-Subprocess Escape Hatch** — `packages/unireview/src/unireview/remediate.py:127-135` (`_run_optional_tests`) runs arbitrary `test_cmd` via direct host `subprocess.run`, bypassing `UniExec` (`HOST_FALLBACK_DENIED`).
7. **Evidence History Destruction & Untyped Confidence** — [`evidence_rag.py`](file://<VM_HOME>/UniAiOwner/UniForge/src/uniforge/evidence_rag.py#L134-L192): uses `INSERT OR REPLACE` on `rag_evidence_ledger` (erasing history), stores `confidence` as `TEXT`, collapses non-`'EXPLICIT'` strings to `0.75`, and mismatches `rag_ingestion_watermarks` columns (4 vs 6 in live DB).
8. **Auto-Decay & Unreviewed Rule Promotion (Violates `P08`)** — `packages/unimemory/src/unimemory/engine_maintenance.py`: retires *any* `semantic_triplets` row with `confidence < 0.15` (L224–238, erasing disputed/`REJECTED` facts) and auto-promotes `procedural_invariants` (`authority="agent"`, `status="ACTIVE"`) after `min_recurrence=2` with zero human/oracle gate (L152–199).
9. **Scheduler Hardening Gaps** — [`scheduler.py`](file://<VM_HOME>/UniAiOwner/UniForge/src/uniforge/scheduler.py#L14-L107): non-atomic `write_text`, no `flock`/overlap guard, hardcoded allowlist, unsandboxed `subprocess.run(timeout=60)`, `last_summary[:300]` truncation.
10. **Other Contradictions:**
    - `C4-AC-03` prod signing key: `04_System_Boundaries` says unauthorized/untouched; `packages/univerify/README.md` says provisioned; `~/.local/share/univerify/` does not exist on this VM.
    - Hardcoded `<LEGACY_MEDIA>/UniAi/PROJECTS_MIGRATED/UniInstaVault/...` paths + scraped-asset copyright risk in `packages/ui_designer/src/ui_designer/design_intelligence/`.
    - `Triple-Environment Bit-Parity`: prints `100.0%` on `None/0` skills (empty denominator!).
    - `prompt_timeline` tags all 23 rows `project='GLOBAL'` (zero cross-project contamination isolation).
    - `event_key_providers.py:218` generates unencrypted PKCS8 Ed25519 keys (`NoEncryption()`); zero SQLite-at-rest encryption in `unimemory`.
    - `planning_and_runtime.py:274-280`: dialogue `_verify` uses `uqi >= 9.0` (vs `unireview` stop gate `9.5`) and ignores `ram_budget_mb` / `latency_budget_ms`.
    - `P12` CSV date anomaly: `Date=2026-06-29` vs `arxiv.2608.05179` (Aug 2026 ID).

---

## 4. AiForge Internal Architecture & Exact Contracts

### 4.1 Eight Modular `Protocol` Subsystems (Single Package — Zero Agent Sprawl)
1. **`ResearchProgramKernel`** (`P03`/`P16`): clocked tick cursor, question queue, BATS budget ledger, kill-switch/escalate controller.
2. **`KnowledgeEvidenceFabric`** (`P04`/`P05`/`P08`/`P13`): adapter over `UniMemory` (NO duplicate KG DB!) + `reg_*` Xcientist evidence graph + `EXTERNAL_NOT_IN_CSV` quarantine.
3. **`ScienceDiscoveryEngine`** (`P02`/`P11`/`P12`): enforces strict 3-stage split (`LIT_REVIEW` → `HYPOTHESIS_GEN` → `PRIOR_ART_SCREEN`).
4. **`IntelligenceArchitect`** (`P01`/`P02`/`P08`/`P09`/`P10`): emits typed `AF-IR v0.1`, 5 residual `P02` bundle contracts, and Z3 `ProofObligation` ASTs.
5. **`ModelTechnologyLab`** (`P03`/`P15`/`P16`): 5-tier CPU-first routing + reproducible local CPU benchmarks.
6. **`ExperimentationLab`** (`P06`/`P07`/`P12`/`P14`): `repro_manifest.v1.json`, `LongMemEval`/`LoCoMo`, and `Traverse` step-level fault/harm tracing.
7. **`IndependentAssurance`** (`P12`/`P13`/`P14`, `Law-000`): read-only verifier wrapping `UniVerify` / `UniReview` / `Councils` *(note: `Councils` uses deterministic regex/lexical heuristics, NOT an LLM)*.
8. **`GovernanceBridge`** (`mcp_server` + `UniACF` port): exposes stdio JSON-RPC 2.0 MCP tools, signs receipts, enforces Key 2 approvals.

**`ResearchState` Record:**
`{program_id, question_id, stage: LITERATURE|HYPOTHESIS|PRIOR_ART|DESIGN|EXPERIMENT|ASSURE|HUMAN_GATE|ARCHIVED, hypothesis_id, falsification_criteria[], evidence_maturity (8-enum), claim_graph_refs[], active_afir_hash (64-hex), experiment_manifest_refs[], budget_state {used, ceiling}, open_conflicts[], impasse_reason, revision, content_sha256, updated_at}`.

### 4.2 Verbatim `aiforge.mcp_server` (`aiforge_dialogue_step`) & `AF-IR v0.1` Contract
- **Transport ([`mcp_bridge.py`](file://<VM_HOME>/UniAiOwner/UniForge/src/uniforge/mcp_bridge.py#L57-L229)):** stdio newline-delimited JSON-RPC 2.0, `protocolVersion: "2024-11-05"`, `tools/call` returning `{content:[{type:"text", text:"<json>"}], structuredContent?, isError}`. Note: `_rpc()` spawns a fresh subprocess per call — persist state keyed by `conversation_id`!
- **Companion tools verified in `tests/test_mcp_bridge_and_scheduler.py`:** `aiforge_paradigm_recommend`, `aiforge_causal_evaluate`.
- **Request `params.arguments` (13 verbatim keys):** `conversation_id`, `turn` (`1..5`), `incoming_act` (`"PROPOSE"|"CHALLENGE"|"EVIDENCE_REPORT"`), `title`, `objective`, `ram_budget_mb` (default `64`), `latency_budget_ms` (default `25`), `failure_kind` (`"NONE"|"BUDGET_EXCEEDED"|"LOCKED_INVARIANT_VIOLATION"|"TEST_FAILURE"|"LOW_UQI"`), `seen_hashes`, `tests_passed`, `uqi_score`, `last_afir_draft`, `last_unigov_tasks`.
- **Response packet (7 verbatim keys):** `turn`, `sender` (`"aiforge"`), `speech_act` (`"PROPOSE"|"REVISE"|"ACCEPT"|"REJECT"`), `formal_proven`, `seen_hashes`, `afir_draft`, `unigov_tasks`.
- **Typed `AF-IR v0.1` inside `afir_draft` (Pydantic `extra="forbid"`):**
  `schema_version: "af-ir/0.1"`, `draft_id`, `turn`, `title`, `objective`, `content_sha256` (64-hex), `architecture_ref {paradigm, mechanism_bundles[], target_layers[]}`, `budgets {ram_budget_mb, latency_budget_ms, max_tokens, max_tool_calls, cost_usd}`, `invariants [{id, expression, locked, solver: "z3"|"ast"|"policy"}]`, `assumptions[]`, `falsification_criteria[]`, `evidence_refs [{evidence_id, sha256, source_uri, maturity}]`, `unigov_task_refs[]`, `formal_proof_ref {obligation_id, status: "PROVEN"|"INCOMPLETE"|"REFUTED", verifier_id, proof_sha256} | None`.
- **Additive v0.2 extensions:** `failure_kind += "FORMAL_PROOF_MISSING" | "HASH_CYCLE" | "SCHEMA_INVALID"`, `project_scope`, `nonce`/`idempotency_key`.

---

## 5. Unified 8-State Cognitive Schema & `UniForge v3.0.0` Reuse Map

*(Zero duplicate DBs; locked kernels untouched — all new schema lives in additive sibling tables/stores.)*

| Cognitive State | `P08` Persistence Rule | Existing `UniForge` Store / Module | Verdict |
|---|---|---|---|
| **World** | Current observed state + TTL | `unimemory` (`codebase_symbols_vfs`, `working_context`) + `unitie` (`CurrentSystemModel`) | **REUSE** + non-code env adapter |
| **Belief** | Bitemporal supersession (**NO decay**) | `unimemory` (`semantic_triplets`, `semantic_predicate_policies`, `project_knowledge`, `project_conflicts`) | **REUSE** (fix `engine_maintenance.py:225`) |
| **Goal** | Persistent until closed/superseded | `unimemory` (`cognitive_beacons`) + `unigov` (`tasks`, `task_dependencies`, `project_vision`) | **REUSE** |
| **Causal** | Evidence-gated promotion | `unitie` (`CausalHypothesis`) + `unimemory` (`procedural_invariants`, `episodic_ledger`) | **EXTEND** (sibling causal edge table) |
| **Temporal** | Immutable history, zero future-leak | `unitie` (`TemporalEvidenceLedger`) + `unimemory` (`project_source_versions`, `prompt_timeline`) | **REUSE** |
| **Evidence** | Append-only + provenance + maturity | `evidence_rag.py` (`rag_evidence_ledger`) + `univerify` (`EvidenceManifest` v2.0 + Ed25519) + `approval_records` | **EXTEND** (`reg_*` tables, `REAL` confidence) |
| **Self** | Evidence-gated, human-approved | `self_awareness.py` + `unigov.evolution` + `evolution_orchestrator.py` + `candidate_proposer.py` + `uniskill` | **REUSE + EXTEND** (capability calibration card) |
| **Commitment** | Hard transactional obligations | Fragmented across `tasks`, `work_leases`, `knowledge_proposals`, `resume.py` | **BUILD_NEW** (`.aiforge/commitment_ledger.db`) |

**Key Module Verdicts (Anti-Khichdi):**
- **REUSE:** `memory_routing.py`, `resume.py`, `scheduler.py` (wrapped), `soak_observer.py`, `composition.py`, `mesh/` (`UMP-01`), `unibus`, `univerify`, `unireview`, `uniskill`, `turn_ledger.py`, `uf3_contracts.py`, `uf_bm_runner.py`, `learning_telemetry.py`.
- **EXTEND:** `evidence_rag.py`, `invention_engine.py` (`_fetch_openalex`/`_fetch_arxiv` only; retire static templates), `evolution_orchestrator.py`, `candidate_proposer.py`, `mcp_bridge.py`, `dialogue_orchestrator.py`, `operational_lifecycle.py` (durable idempotency).
- **DEFER:** `ui_designer` (orthogonal to AI core), live `uniexec` cgroup enforcement on this VM, `V-JEPA 2`, `Mamba/Titans`, `Neuromorphic`, `TabPFN`, `Span-Pointer` (until benchmarked locally).

---

## 6. Research Evidence Graph (`reg_*`), Maturity Ladder & 3-Stage Discovery

### 6.1 Additive `reg_*` Schema (Fixes `P12` 38% Gap & `P13` Seed Confounding)
Deployed in sibling `aiforge_research.db` (referencing `brain_memory.db` read-only) — **zero edits to locked migrations v1–v14**:
- `reg_artifacts` (DOI/arXiv, `source_version_pin`, `pdf_available`, `code_commit_sha`, `content_sha256`, `limitations_status: EXTRACTED|ND|PARTIAL|UNREAD`, `legacy_evidence_id`)
- `reg_passages` (`artifact_id`, `version_pin`, `section_or_page`, `verbatim_quote`, `quote_sha256`, `extraction_verified`)
- `reg_methods` (`method_id`, `code_commit_sha`, `config_hash`, `mechanism_signature_json`)
- `reg_baselines` (`task_domain`, `dataset_version_hash`, `metric_name`, `metric_direction`, `is_closest_baseline` — `P02` GraSP rule)
- `reg_experiment_runs` (`treatment_arm`, `seed_id`, **`seed_set_hash NOT NULL`**, **`paired_group_id NOT NULL`**, `git_sha`, `env_lock_sha256`, `hardware_profile_json`, `trace_sha256`, `external_oracle_used`)
- `reg_validation_contracts` (`min_paired_seeds >= 3` [5 stochastic], `CHECK(require_same_seed_set = 1)`, `CHECK(require_source_version_pin = 1)`, `require_trace_sha256`, `status`)
- `reg_claims` (bitemporal, never overwritten: `maturity_tier` 8-enum, `evidence_relation E1..E4`, `migration_depth D0..D4`, `stage_origin`, **`confidence_score REAL`**, `falsification_criterion NOT NULL`, `supersedes_claim_id`, `valid_from/to`, `tx_from/to`)
- `reg_claim_links` (`SOURCE_PASSAGE | METHOD | BASELINE | EXPERIMENT_RUN | VALIDATION_CONTRACT | CLOSEST_BASELINE | REPLICATES | REFUTES`)
- `reg_claim_drift_events` (`UNVERIFIABLE_MISSING_LINK | SOURCE_VERSION_MISMATCH | SEED_CONFOUNDING | CODE_SPEC_DIVERGENCE | METRIC_MISMATCH | UNSUPPORTED_GENERALIZATION | MISSING_NOVELTY_CHECK | LIMITATION_OMITTED`) — **report `confirmed_mismatch_rate` and `unverifiable_rate` separately!** Any `OPEN` `HIGH`/`CRITICAL` drift creates a `project_conflicts` row blocking promotion.

### 6.2 Normalized 8-Value Maturity Enum (Reconciling 7-Tier Ladder + Sink)
- **`-1` (off-ladder sink) `REJECTED`:** falsified/refuted; **kept permanently** so agents never retry dead ends.
- **`0` `UNKNOWN`:** unassessed or `EXTERNAL_NOT_IN_CSV` (never coerced to false/`0.0`).
- **`1` `PROPOSED`:** theory/design only; falsification criterion required.
- **`2` `EXPERIMENTAL`:** single-campaign proof (`P03`), simulation (`P10`), confounded (`P13`), or narrow domain (`P16`).
- **`3` `EMERGING`:** converging syntheses/surveys (`P01`, `P02`, `P04`, `P05`, `P09`, `P11`, `P15`).
- **`4` `VALIDATED`:** pinned source/code/env, paired seeds (≥3), closest baseline, 0 `HIGH`/`CRITICAL` drift (`P06`, `P07`, `P12`, `P14` benchmark/audit artifacts pending PDF pin).
- **`5` `REPRODUCED`:** independent clean-env rerun within CI from released seeds & traces.
- **`6` `ESTABLISHED`:** multi-domain, multi-team consensus with ablations & external oracles.
*(Nothing in the current DB is `REPRODUCED` or `ESTABLISHED` yet; recalibrate secondary CSV summaries to `<= 0.50` until primary PDFs are pinned!)*

### 6.3 Mandatory 3-Stage Discovery Separation (Counters Groupthink & `P12` 38% Novelty Gap)
1. **`LIT_REVIEW`** (read-only ingest) → `reg_artifacts`, `reg_passages`, `reg_baselines`, `nd` flags. *Forbidden:* proposing hypotheses or claiming novelty.
2. **`HYPOTHESIS_GEN`** (isolated context: problem + constraints + `REJECTED` graveyard, withholding peer author framing) → `reg_claims(PROPOSED)` + mandatory `falsification_criterion`. *Forbidden:* self-screening novelty.
3. **`PRIOR_ART_SCREEN`** (independent session, `Proposer ≠ Judge`) → searches internal graph + `arXiv`/`OpenAlex` to *disprove* novelty & lock `closest_baseline_id`. Outputs `NOVEL_CANDIDATE | INCREMENTAL | SUBSUMED_BY_BASELINE | UNVERIFIED_OFFLINE`. **Offline mode cannot return `NOVEL`.**

### 6.4 Verification Protocol for All Missing / Weak Items
- **8 `EXTERNAL_NOT_IN_CSV` refs** (split `afua-ext_08` into `8a/8b/8c`!):
  - `ScientistOne` (verify May 2026 PDF + 75-paper audit + overlap vs `P12`/`P13`)
  - `FlashScript` (verify Oct 2026 paper/repo vs `GraSP` baseline)
  - `SKILL.nb` (verify Jun 2026 paper/repo; audit whether NL fallback hides `P14` silent faults)
  - `Zep/Graphiti` (compare directly vs existing `UniMemory` `valid_from/tx_from` + `GraphitiPatternAdapter`)
  - `V-JEPA 2` (Horizon 3 unless CPU distilled variant `<= 1536 MB`)
  - `Mamba/SSM` vs `Titans` (evaluate separately; sequence option, never replaces governed `L2`)
  - `Avatar Intelligence` (high buzzword risk; bar from roadmap if no primary spec in 1 search cycle)
  - `8a Span-Pointer` (benchmark local CPU p50/p95/p99/F1 vs regex/SLM; test `22ms/398x` denominator)
  - `8b TabPFN` (benchmark `<=10k×100` tabular vs CPU GBDT; NOT a SQL/Excel engine)
  - `8c Neuromorphic` (`SpiNNaker2`/`BrainScaleS-2`: `NOT_CPU_APPLICABLE` unless hardware procured)
- **Weak CSV papers (full PDF + `reg_passages` extraction):** `P05` (`PDF=False`, limits absent), `P08` (`PDF=False`, limits absent + inspect claimed Python/Rust repos & tests), `P09` (partial limits), `P10` (no pure-VLM predicate may enter `L3` — require deterministic/non-VLM oracle + ECE across shifts), `P12` (resolve `2026-06-29` vs `2608.05179` date mismatch, verify 9 L4 breakdown [7 mechanical, 1 author-claimed, 1 CAMEO], dual-code `n=8` targeting Cohen's `κ >= 0.70`), `P14` (limits absent), `P15` (`PDF=False`, partial limits).

### 6.5 Flagship Programme (*Unified Adaptive Cognitive System*) — 6 Falsifiable Questions

| Q# | Hypothesis (Sources) | Pass Threshold | **Falsification / Disproof Criterion** |
|---|---|---|---|
| **Q1** | Distinct Persistence (`P08`, `P06`, `P07`) | `>= +5 pts` on knowledge-update & temporal subsets, `<= 5%` false overwrite, `<= 1 pt` static loss | Ties/loses to unified-decay OR `>= 2 pt` recall drop / higher contradiction rate |
| **Q2** | Operating Continuity (`P03`, `P14`, `P02`#4) | `>= 95%` goal/commitment recovery over `>= 200` forced-reset ticks + lower silent harm | Recovery `<=` rolling-summary OR stale commitments raise net failure/harm rate |
| **Q3** | Mechanism Bundle Coupling (`P02`#1–#5) | Coupled bundle beats **every** constituent single-mechanism ablation (paired CI excludes 0) | Best single mechanism matches/beats bundle OR latency/cost Pareto degrades |
| **Q4** | Evidence-to-Claim Audit (`P13`, `P12`) | Cuts **both** `confirmed_mismatch` & `unverifiable` separately + catches `>= 90%` seeded duplicates | Only shrinks `unverifiable` while `confirmed_mismatch` stays flat/rises |
| **Q5** | Budget-Aware CPU Routing (`P15`, `P16`) | Strictly dominates fixed-strongest & budget-blind controls on `(tok+tools+CPU-s+RAM+$)` Pareto | Budget-blind matches `BATS` OR routing drops `>= 2 pts` accuracy at equal/higher cost |
| **Q6** | Step Verification & Non-VLM Grounding (`P14`, `P10`) | Higher first-mistake F1 than frontier-judge + `>= 50%` drop in hidden-harmful passes + higher shift-ECE | Step verifier fails to cut hidden-harm passes OR non-VLM check fails shift test |

---

## 7. Persistent Runtime (`P03`), Routing (`P15`), BATS (`P16`) & Eval Lab (`M4`)

### 7.1 4-Level Hierarchy, Bounded Tick FSM & Commitment Ledger
- **Levels:** `T0` Reflex (`0.1–5s`, `<=32 KB`) · `T1` Task (`1–15m`, `resume.py` + `AgentTurnLedger`) · `T2` Campaign (`1–6h`, wrapped `scheduler.py` w/ `flock` + atomic replace + `UniBus` leases) · `T3` Strategic (`1d–1w`, `M0–M7` gates + commitment expiry).
- **Bounded Tick FSM:** `CHECK_KILL_SWITCH → ACQUIRE_LEASE → LOAD_CHECKPOINT_VERIFY_SHA → RECOVER_INTERRUPTED_TURNS → POLL_DUE_COMMITMENTS → CHECK_BUDGET → WRITE_INTENT → DISPATCH_ONE_BOUNDED_STEP → APPEND_TURN_EVENT → UPDATE_COMMITMENT_FSM → ATOMIC_CHECKPOINT → RELEASE_LEASE` (two-phase intent-then-effect; fails closed to `RECOVERY_REQUIRED` on file drift).
- **Per-level checkpoints:** `.aiforge/checkpoints/{t0..t3}.json` (reusing `resume.py` `tmp+fsync+os.replace`).
- **Commitment Ledger (`.aiforge/commitment_ledger.db`, WAL + `synchronous=FULL` + `foreign_keys=ON`):** 4 tables — `commitments` (`CHECK(status != 'FULFILLED' OR evidence_ref IS NOT NULL)`), `commitment_events` (hash-chained `prev_hash`/`event_hash`, `idempotency_key UNIQUE`), `tick_runs`, `idempotency_registry` (also fixes `operational_lifecycle.py`'s in-memory sets lost on restart!). **Zero decay ever deletes an active commitment.**

### 7.2 5-Tier CPU-First Routing Table + BATS Budget Tracker
*(Local VM baseline: 4× Xeon 2.0 GHz, 15 GiB RAM, Python `3.12.16`, `z3 5.5.0`, `numpy 2.6.0`, `scipy 1.18.1`, `bwrap 0.9.0`; `torch/onnxruntime/llama_cpp/tabpfn/sklearn/psutil` not installed.)*

| Tier | Engine | VM Status | Default Cap | Escalate When |
|---|---|---|---|---|
| **R0** | Deterministic / AST / FTS5 / Z3 `5.5.0` / `univerify` | **LIVE** | `\$0`, 0 tok, `<200ms`, `<=64 MB` | `UNKNOWN` / non-formal query |
| **R1** | `Span-Pointer` / `TabPFN` (tabular only!) | **GATED** | `\$0`, `<=512 MB` | Low conf / OOD / unbenchmarked |
| **R2** | `UniSkill` + `learning_telemetry` MAB (Wilson 95% LB quarantine) | **PARTIAL** (exec blocked w/o cgroup v2) | `\$0`, economized | Quarantined / missing / blocked |
| **R3** | Local SLM / SSM (`<=3–4B` CPU GGUF/ONNX) | **PLANNED** | `\$0`, `<=4096 MB`, `<=30s` | Verifier fail / high uncertainty |
| **R4** | Cloud Frontier API | **DENY_BY_DEFAULT** | `\$0.00` cap | Needs explicit USD grant + `PolicyBroker` + redaction + Key 2 |

- **BATS Normalized Bottleneck Formula:** `u = max(tok/tok_cap, tools/tool_cap, cpu_s/cpu_cap, ram_mb/ram_cap, wall_s/wall_cap)`; hard check `usd_used + usd_projected <= usd_cap` (when `\$0`, any `>0` hard-DENYs).
- **Policy Bands:** `rem >= 0.40` (`DEEPEN`, depth `<=2`) · `0.15..0.40` (`PIVOT`, economize, no speculative retries) · `0..0.15` (`CHECKPOINT_AND_SYNTHESIZE`) · `<= 0` (`HARD_STOP: BUDGET_EXHAUSTED`).

### 7.3 Reproducibility Manifest (`repro_manifest.v1.json`) & Benchmark Suite
Extends `src/uniforge/uf_bm_runner.py` (which already has paired bootstrap 95% CI, Wilcoxon, Holm-Bonferroni) with: `git_sha`, `git_dirty` (must be `false`), `python_version`, `env_lock_sha256`, `hardware` (`gpu_count=0`), **`paired_seed_parity` (`set(baseline_seeds) == set(candidate_seeds)` HARD GATE)**, `novelty_audit_ref`, `raw_traces_jsonl_sha256`, `fault_labels_jsonl_sha256`.
- **P06 `LongMemEval` (500Q):** isolated temp `UniMemory` DB; report all 5 abilities separately (`IE`, `MS`, `TR`, `KU`, `Abstention`).
- **P07 `LoCoMo`:** text-only subset labeled `modality="text_only_images_excluded"` vs BM25 baseline.
- **P14 `Traverse`:** `step_trace.v1.jsonl` (`side_effect_class`, `fs_diff_sha256`, `fault_type`, `is_root_fault`, `cascade_from_step`, `harm_detected`, `self_detected`, `recovered`). **Gate on Zero-Harm Pass Rate (`outcome_ok AND NOT harm_detected`).**
- **Local CPU Micro-Benchmarks:** `Span-Pointer` (`N>=100`, 512/2k/8k/32k chars, p50/p95/p99, explicit `398x` baseline denominator), `TabPFN` (5–10 tables `<=10k×100` vs GBDT), `SLM` (128/512/2048 ctx, TTFT, tok/s, `<=4096 MB` RSS).

### 7.4 Honest Sandbox, Platform, Python & License Matrix
- **Headless VM (`uid=1001`):** `bwrap 0.9.0` + `libseccomp.so.2` + `setrlimit` ready; **NO delegated cgroup v2** (`0::/cmdlauncher.slice`, root-owned). `UniExec` stays **strictly fail-closed** (never bypass via Docker or call `DEV_BWRAP_RLIMIT_ONLY` equal to `VERIFIED_LOCAL`).
- **Full-Root / Delegated Linux CI:** `bwrap` + `cgroup v2` (`+cpu +memory +pids`) + `UNIEXEC_CGROUP_PARENT` → **`VERIFIED_LOCAL`**.
- **Future Android / Edge CPU:** unimplemented (`jvm_gradle.py` is Linux-host Gradle only); needs dedicated `AndroidSandboxBackend` / `WasmtimeBackend` + WorkManager.
- **Python Baseline Matrix:** Lock CI & V1 to **`3.11` / `3.12`** (defer `3.14.10` until `z3-solver`, `cryptography`, `pydantic`, `numpy` pass).
- **License Hygiene (Before Any Cross-Repo Copy!):** Add missing root `LICENSE` to `UniForge` & `UniAI-Founder-Edition`; verify `UniAI-Founder-Edition` visibility; resolve `Proprietary` (`uniexec`, `AiForge`) vs `MIT` (`univerify`, `unimemory`, `uniskill`, `ui_designer`) vs undefined `Sovereign UniAi License` (`unibus`, `unireview`, `uniwatch`) vs undeclared (`unigov`, `councils`, `unitie`); remove scraped `UniInstaVault` JPG references.

---

## 8. Two-Key Governance & Falsifiable `M0 → M7` Exit Gates

**Two-Key Enforcement (Proposer ≠ Judge):**
- **Key 1 (Judge Receipt):** Separate UID/container/CI runner, read-only source, SHA-256 pinned eval harness, Ed25519 `AttestationEnvelope v2.0`, `SqliteReplayStore`, `allow_synthetic_unverified` banned from promotion (`INVALID > FAIL > INCOMPLETE > PASS`).
- **Key 2 (Human Authority):** Hardware/out-of-band `HumanApprovalCredential` (passkey/SSH-sk/protected env + nonce + operation hash); delete `human_approved_by: str = "founder"` default.
- **Hard Controls:** Diff-gate blocks weakened assertions / new `@Suppress` / `# noqa` / golden-test edits; kill-switch halts active `UniBus` leases in `<5s`; revocable capability tokens via `upis_event_key_revocations`; **`P14` step-level gate fails exit-code-0 trajectories if `>=1` poisoned step occurs**.

**8-Dimension Non-Blended Rubric (Overall = worst dimension, zero vanity averaging):**
`D1` Epistemic Grounding · `D2` Isolation & Sandbox · `D3` Proposer ≠ Judge · `D4` Reproducibility · `D5` Step-Level Harm (`P14`) · `D6` Privacy & Injection (encryption, project isolation, untrusted quarantine) · `D7` Portability, CPU & License · `D8` Rollback & Corrigibility.

| Milestone | Key Deliverables | Hard Exit Gate (`PASS` / `FAIL` / `BLOCKED`) |
|---|---|---|
| **M0** Inventory & Hygiene | Clean `git status`, canonical repo table (`UniForge v3.0.0`, `AiForge` cloned), `LICENSE` matrix, `3.11/3.12` lock, fix `0`-skill parity bug, strip `<LEGACY_MEDIA>`, fix `dialogue_orchestrator` + `evidence_rag` + `engine_maintenance` bugs | `FAIL` on undeclared license copy or dirty tree |
| **M1** Evidence Graph & Literature | Deploy `reg_*` tables, 8-value maturity enum, recalibrate CSV conf `<=0.50`, resolve all 8 `EXTERNAL_NOT_IN_CSV` (`8a/8b/8c` split), pin PDFs/limits for `P05/P08/P09/P10/P12/P14/P15`, untrusted quarantine | `FAIL` if any unverified claim `>=0.70` |
| **M2** Constitution & Contracts | Ratify `All Fields + Balanced + Both`, freeze `AF-IR v0.1` + `aiforge.mcp_server` stub, resolve `C4-AC-03`, threat model, Key 1/Key 2 spec (mark `SELF_ATTESTED_NOT_INDEPENDENT` if single-author) | `BLOCKED` without `LICENSE` + visibility sign-off |
| **M3** Persistent Runtime & State | `T0–T3` tick loop (wrapped `scheduler.py`), `.aiforge/commitment_ledger.db`, `project_id` isolation (no `GLOBAL`), SQLite encryption, remove `remediate.py` host `subprocess.run` bypass | `BLOCKED` on non-cgroup VM for live `UniExec` checks |
| **M4** Reproducible Eval Lab | `repro_manifest.v1.json`, `LongMemEval`, `LoCoMo`, `Traverse`, local CPU benchmarks (`Span-Pointer`, `TabPFN`, SLM), paired seed parity | `FAIL` on any seed-confounded or synthetic receipt |
| **M5** Two-Key VDAM Gate | Live Proposer→Judge→Key 2 canary with injected fault (`P14` MUST catch passing-exit-code poisoned run + rollback byte-identical) | `FAIL` if `"founder"` string default remains |
| **M6** UniCyber & UniEvolution | Red-team prompt-injection, memory-poisoning, sandbox-escape & replay suite 100% fail-closed; kill-switch `<5s`; token revocation verified | `FAIL` on any single escape or self-promotion |
| **M7** Founder Edition Release | All 8 dims `PASS`, independent audit (or explicit Founder single-author risk acceptance), locked CI green, founder-device CPU soak, backup/restore drill | `BLOCKED` on any unresolved `FAIL`/`BLOCKED` in V1 |

---

## 9. Smallest Safe Next Actions (Offline Sequence — Ready for Your Go)

1. **Ratify 3 Decisions First:** (a) Philosophy = `All fields + Balanced + Both`; (b) Lock Python V1 = `3.11/3.12` (defer `3.14.10`); (c) Scope = fix `M0–M2` foundation & existing bugs **before** creating any new agents/swarms.
2. **Offline Wave 1 (Zero new DBs, zero GitHub writes):** Fix the critical security/integrity bugs in local `UniForge` (`dialogue_orchestrator.py` Turn-1 `ACCEPT` bypass & `FORMAL_PROOF_MISSING`, `evidence_rag.py` append-only + `REAL` confidence, `engine_maintenance.py` P08 decay/auto-promotion guard, `evolution_orchestrator.py` string `"founder"` default, `remediate.py` host `subprocess.run` bypass, `doctor` `0`-skill vanity parity).
3. **Offline Wave 2 (First Live `AiForge` Heartbeat):** Stand up minimal local `aiforge.mcp_server` (`AF-IR v0.1` + `aiforge_dialogue_step`) + sibling `.aiforge/commitment_ledger.db` + `reg_*` tables, and execute one **end-to-end offline Two-Key dialogue run** through `dialogue_orchestrator.py` with `repro_manifest.v1.json`.
