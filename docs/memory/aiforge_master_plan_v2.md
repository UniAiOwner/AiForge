> **Archived Session Artifact (Sanitized for Public Repo)** — original `aiforge_master_plan_v2.md`.
> VM paths, private issue references, and placeholder IDs redacted. For current live truth, read `docs/HANDOFF_MEMORY.md` and `docs/ADR-001.md` first.

# AiForge Master Plan v2.0 — Real AI Research & Discovery Engine

**Status:** `PLAN v2.0 — SUPERSEDES v1.0 & COPY LIST (OFFLINE ONLY, ZERO GITHUB WRITES)`  
**Scope:** **100% `AiForge`** ([<VM_HOME>/UniAiOwner/AiForge](file://<VM_HOME>/UniAiOwner/AiForge)) · `UniForge` frozen/untouched · ChatGPT left running on `UniAi` (future noise-filtered corpus!).  
**Hardware Reality:** Solo founder on **phone** · Remote Linux VM (`4× Xeon @ 2.00GHz AVX-512`, `15 GiB RAM`, `8 GiB swap`, `85 GiB free disk`, `0 GPU`, Python `3.12.16`, `₹0` default spend).  
**Honest Security Mode:** **`SINGLE_AUTHOR_LOCAL`** *(VM user has `NOPASSWD: ALL` sudo + `docker` group; intra-VM "Two-Key" / `bwrap` isolation is **NOT** claimed as adversarial multi-tenant security).*

> [!IMPORTANT]
> **Why v2.0 Exists (Lessons From Harsh Red-Team `1.0–4.2/10` + Victory Audit):**
> - Plan v1.0 was **90% plumbing, 0% thinking brain**, proposed 2 extra DBs + 14 tables + impossible hardware gates, and relied on `UniForge` Potemkin stubs.
> - **Plan v2.0 flips the ratio:** **1** clean repo · **0** extra DBs on Day 1 (`runs.jsonl` → optional `aiforge.db` only in Phase 2) · **real 2025–2026 discovery algorithms** · **CPU-native `model2vec` + `llama.cpp` AVX-512** · **honest 6-week timeline** · **15-line phone digests**.

---

## 1. Latest Verified Tech & 2025–2026 Primary Research (Live-Checked)

Every item below was **verified via live search on `2027-01-02`** — zero unverified hearsay, zero hype inflation.

### A. Real Open-Source CPU-First Tech Stack (What We Actually Install)

| Layer | Exact Tech (Verified) | Size / CPU Fit | Why It Beats Legacy / `UniForge` | Install Wave |
|---|---|---|---|---|
| **Static Multilingual Embeddings + Sparse** | **`model2vec` (`v0.13.0`, Dec 12, 2026)** — Rust backend, **NO `torch`!** (`blink-multilingual-64M`, `shimmer-multilingual` sparse) ([PyPI](https://pypi.org/project/model2vec/)) | `~30 MB` dense (`7.7M` params), **`<1 MB`** sparse (`76k` params); `numpy` + `tokenizers` only | Orders-of-magnitude faster than Transformer encoders on CPU; multilingual retrieval (great for **English + Hinglish!**); drop-in BM25 upgrade | **Week 2** |
| **Hybrid Vector + Lexical DB** | **SQLite FTS5 (BM25) + `sqlite-vec` + RRF** (Reciprocal Rank Fusion) | Embedded C extension, `<5 MB`, zero server | Combines exact-token precision (IDs/DOIs/symbols) + semantic recall; disables decay on *stable knowledge* (per Aug 2026 Logies & `P08` finding!) | **Week 2** |
| **Formal Verifier & Synthesis** | **`z3-solver 5.5.0`** + **`hypothesis 6.179.0`** + **`numpy 2.6.0`** + **`scipy 1.18.1`** *(already installed!)* | `0 MB` extra | Real CEGIS counterexample loops, mathematical bounds, property fuzzing & partial-correlation causal tests — **zero fake mocks** | **Week 1 (Live Now)** |
| **Local CPU Reasoning Brain (`ModelPort` B)** | **`ggml-org/llama.cpp`** compiled for **AVX-512** + **`Qwen3` GGUF (`1.7B–4B` Q4_K_M, `b5092+`)** ([docs](https://qwen.readthedocs.io/en/latest/run_locally/llama.cpp.html)) | `~1.1–2.8 GB` disk, fits easily in `15 GiB RAM` | True offline sovereign thinking/proposing engine on your 4-core AVX-512 Xeon — zero API bill | **Week 3 (Optional)** |
| **Cloud Opt-In Escalation (`ModelPort` C)** | **`google-genai`** *(already installed!)* — **explicit opt-in only, `$0` default** | `0 MB` extra | Frontier hypothesis/formulation help when local 1.7B–4B plateaus — strict redaction & explicit consent per call | **Opt-In Only** |
| **Evolutionary Program Discovery** | **Simple Parallel Baseline FIRST**, then **`CodeEvolve`** (EMNLP 2026, [arXiv:2510.14150](https://arxiv.org/abs/2510.14150)) or **`ShinkaEvolve`** (ICLR 2026, [GitHub](https://github.com/SakanaAI/shinkaevolve)) | Pure Python + isolated worker | Real island-based program evolution — **only** activated after formulation & simple random/sequential baseline plateau! | **Week 5** |
| **Optional Tabular Check** | **`scikit-learn` / `LightGBM`** baseline → benchmark vs **`TabICL`** ([2502.05564](https://arxiv.org/abs/2502.05564)) / **`TabPFN-2.5/3`** ([2511.08667](https://arxiv.org/abs/2511.08667), [2605.13986](https://arxiv.org/pdf/2605.13986)) | Separate venv | Benchmark strictly on tabular datasets — **never** treat as a SQL/Excel general brain | **Week 6+ (Gated)** |

### B. Verified 2025–2026 Primary Research Pillars Shaping `AiForge`'s Brain

| Breakthrough Paper (Verified arXiv) | Core Idea We Adopt | Critical Caveat / Anti-Hype Rule |
|---|---|---|
| **Simple Baselines Beat Complex Code Evolution** (`arXiv:2602.16805`, Feb 2026) | **Problem formulation + exact verifier beats fancy swarms!** Simple parallel sampling matched `ShinkaEvolve` on `6/9` & `AlphaEvolve` on `4/9` problems; reformulating the verifier beat *all* searchers (`0.3523 → 0.3482`)! | Build **exact verifier + simple parallel search** BEFORE any multi-island evolutionary framework! |
| **Agentic AI Scientists Are Not Built for Discovery** (`arXiv:2605.08956`, May–Nov 2026) | Cites 41.3M-paper study (Hao et al. 2026): AI scientists publish `3.02×` more, yet **shrink topic diversity by `4.63%`** & peer engagement by `22%` by hill-climbing easy quantified tasks. | `AiForge` must track **diversity & data-sparse hard questions**, not just optimize easy benchmark scores! |
| **ScientistOne: Chain-of-Evidence** (`arXiv:2605.26340`, May 2026) & **Xcientist** (`arXiv:2606.18874`) | Link every claim → primary passage → code commit → baseline → paired seed trace. Track *confirmed mismatch* & *unverifiable* separately. | Always pin primary PDFs/commits; avoid single-seed confounding. |
| **Kosmos** (`arXiv:2511.02824`), **AI Scientist-v2** (`2504.08066`), **MARS** (`2612.15488`), **Grow a Research World** (`2611.08478v2`) | Structured world-state + tree search + **benchmarking multi-agent research rigorously** rather than claiming vibes. | Preprints — treat as design precedents, not proven standards. |
| **LLM-Augmented Causal Discovery** (`arXiv:2608.27472`, Aug 2026) | Probabilistic fusion of statistical edge existence (`PC`/CI tests) + orientation priors + experimental interventions. | Never rely on LLM priors alone (corroborate via `scipy` CI tests & synthetic planted-truth DAGs!). |
| **Neuro-Symbolic Verification & Synthesis** (`arXiv:2606.16886`, `2508.00013`) | Inductive proposer ↔ deductive **SMT (`Z3`)** counterexample loop (**CEGIS**) — verified invariants beat free-form LLM answers. | Only claims expressible in formal specs get `PROVEN`; empirical hypotheses stay `EMPIRICAL`. |
| **SKILL.nb** (`arXiv:2606.08049`, [code](https://github.com/Am1n3e/skill-nb)) & **FlashScript** (`arXiv:2610.33876`) | Compile verified recurring workflows into gated executable cells (`91.7%` retention, `4.2%` regression vs `15–17%`) with auditable fallback. | **No silent fallback masking faults!** Log every fallback as a `Traverse`-style fault event. |
| **Bi-Temporal KG: Zep/Graphiti** (`2501.13956`), **TGMS** (`2607.10265`), **MemoTime** (`2510.13614v3`), **Missing Knowledge Layer** (`2604.11364`) | Separate *valid time* vs *ingestion time*; **never** apply exponential decay to stable facts/rules — decay only ephemeral observations! | Zero separate KG server — implement directly in clean SQLite! |
| **Traverse: Hidden Failures** (`arXiv:2609.17930`) & **BATS** (`2511.17006`) | Step-level fault/harm logging even on `exit=0` passing runs + continuous remaining-budget tracking. | Test with real fault injection (deleted files, bad edits, stale overwrites). |

### C. Explicitly Deferred — **Horizon 3 (NOT in V1!)**
- **`Titans`** (`arXiv:2501.00663`) / `Mamba` training (needs GPU; use external governed memory instead)
- **`V-JEPA 2` / VLA / Robotics / Neuromorphic (`SpiNNaker2`, `BrainScaleS-2`)** (physical hardware required)
- **`UniCyber` / `UniForge` UI / `Android` builds** (belongs to `UniForge`, NOT `AiForge`)
- **Enterprise hardware Passkey / multi-UID / `sqlcipher` / dual-human Cohen's `κ`** (inapplicable to solo founder on a `NOPASSWD` sudo VM)

---

## 2. Clean Minimal Architecture (Real Brain, Zero Bloat)

```mermaid
flowchart TD
    F["Founder (Phone · 15-Line Digest)"] --> K["AiForge Loop (src/aiforge/)"]
    K --> M["ModelPort (A: Z3/Math | B: llama.cpp Qwen3 | C: Gemini Opt-In)"]
    K --> R["Hybrid RAG (model2vec + FTS5 BM25 + sqlite-vec + RRF)"]
    C["Future: ChatGPT UniAi Corpus"] --> NF["Noise Filter (Drops Status Spam)"] --> R
    K --> D["Discovery Core (Formulation → CEGIS/Z3 + PC-Causal + VOI)"]
    D --> E["Evaluator (Planted-Truth Oracles + Paired Bootstrap + Step Harm Log)"]
    E --> L["experiments/runs.jsonl (Single SHA-256 Hash-Chained Log)"]
    E -.->|"Future MCP Handshake Only"| UF["UniForge (Ecosystem Builder · Frozen)"]
```

### The **Only 6 Small Modules** in `src/aiforge/` (Target: `< 1,500` LOC total!)
1. **`model_port.py`** (~40 LOC) — Clean swappable interface: `LocalFormal` (`A`), `LlamaCppAVX512` (`B`), `GeminiOptIn` (`C`). *Zero hidden cloud calls; `$0` default.*
2. **`experiments.py`** (~120 LOC — *harden existing!*) — Append-only `experiments/runs.jsonl` with `git_sha`, `prev_hash` chain, `allow_nan=False`, `flock` lock, paired seeds, and **3-axis scoped verdict**:
   - `epistemic_basis`: `FORMAL_PROOF | SIM_SYNTHETIC | EMPIRICAL_DATA | LITERATURE_ONLY`
   - `replication`: `SINGLE_RUN | PAIRED_INTERNAL | CLEAN_ENV_REPRODUCED`
   - `verdict`: `SUPPORTED_IN_SCOPE | NULL | REFUTED_IN_SCOPE | UNKNOWN` *(with explicit `scope_predicate` — refuted ideas can be revived when assumptions change!)*
3. **`rag.py`** (~250 LOC) — **True offline multilingual RAG** (`model2vec` Rust static dense + `shimmer-multilingual` sparse + SQLite FTS5 BM25 + `sqlite-vec` + RRF) with **strict `project_scope` filtering** (fixes `UniForge`'s `GLOBAL` leak & BM25 sign bug!) + **ChatGPT `UniAi` Noise-Filter Ingestor** (scores & drops repetitive status/reconciliation comments, keeps novel ideas/DOIs/mechanisms only!).
4. **`discovery.py`** (~300 LOC) — **The Real Brain (NO Potemkin stubs!):**
   - **Formulation-first Problem Spec** (problem + exact executable verifier + search space)
   - **CEGIS Loop (`Z3 5.5.0`)**: propose candidate rule/invariant/AST → Z3 checks → returns concrete counterexample → refine until `PROVEN` or budget exhausted
   - **Real Causal Discovery (`scipy`)**: PC-style partial-correlation conditional-independence skeleton + d-separation + A/B intervention designer (replaces `unitie`'s 1-`if` stub!)
   - **MDL + OOD Scorer**: penalizes complexity, scores held-out generalization (blocks template memorization!)
   - **Simple Parallel Search → Evolutionary Hook**: fast baseline across 4 CPU cores first; pluggable `CodeEvolve`/`ShinkaEvolve` adapter later!
5. **`voi_budget.py`** (~100 LOC) — **Decision-Theoretic Budget & Calibration:**
   - Proper scoring rules (**Brier score / log-loss**) + empirical split-conformal intervals
   - Beta-posterior **Expected Value of Information (`VOI / marginal_cost`)** choosing *which experiment to run next*
   - Hard caps on `cpu_s`, `ram_mb`, `wall_s`, `tool_calls`, `usd=0.0`
6. **`mcp_server.py`** (~160 LOC — *harden existing!*) — Clean stdio JSON-RPC bridge to `UniForge`:
   - Fixes `[]` crash (`AttributeError`), excludes `turn` from `content_sha256` (stable draft hash!), wires `formal_proven` directly to real Z3 receipts (never hardcoded!), zero fake self-`ACCEPT`.

> [!NOTE]
> **What happens to the 75 copied `UniForge` files (`55/75` leaky)?**
> Move them cleanly to `<VM_HOME>/UniAiOwner/AiForge/_archive/uniforge_ref/` (reversible, NOT deleted!). Zero accidental `UniForge` imports (`python -I` leak test!). Pull individual functions out *only* when a real module needs them and passes standalone tests — e.g. `z3_prover` helpers, `mutation_worker` (fixed), or `uf_bm_runner`'s bootstrap/Holm-Bonferroni math (NOT its 10 toy tasks!).

---

## 3. Realistic 6-Week Solo-Founder-on-Phone Roadmap

*(Realistic pacing: ~1–2 focused hours/day via phone chat + autonomous agent runs; **zero** fake 9-month enterprise gates!)*

| Week | Goal | Concrete Deliverable (Testable!) | Exit Gate (`KEEP / PIVOT`) |
|---|---|---|---|
| **W1** | **Hygiene, Backup & Clean Core** (~4 hrs) | Snapshot all `10` existing `.db` files + sha256 into `<VM_HOME>/backups/`; add `.gitignore` to `AiForge`; move 75 leaky files → `_archive/`; harden `experiments.py` + `mcp_server.py`; add `model_port.py`; **local Commit 1**; verify `0` `UniForge` imports | Clean `git status`, `0` import leaks, `pytest` green, backups checksum-verified |
| **W2** | **Real Multilingual Hybrid RAG + Noise Filter** (~6 hrs) | Install `model2vec` + `sqlite-vec` (`<40 MB`, no `torch`); build `rag.py` (BM25 + static dense + sparse + RRF + `project_scope`, NO decay on stable facts); **build ChatGPT `UniAi` Noise-Filter**; test on **20–30 real EN + Hinglish queries** over the 16 CSV papers + live `arXiv:2605.26340`, `2610.33876`, `2606.08049`, `2602.16805` | `Recall@5` & `MRR` statistically beat plain FTS5 BM25 (paired bootstrap `95% CI`) — **otherwise keep simpler BM25!** |
| **W3** | **Real Formal Discovery Engine (`discovery.py` + `voi_budget.py`)** (~8 hrs) | Implement **CEGIS + Z3** loop (e.g. synthesize optimal memory-retention/policy rules checked against Z3 invariants), **real PC causal discovery** (`scipy` partial-corr on planted-truth synthetic DAGs, **NO LLM priors needed!**), **MDL scorer**, and **Beta-VOI experiment selector** + Brier calibration | Recovers planted-truth causal edges (precision/recall > naive correlation); Z3 finds real counterexamples & `PROVEN` rules; `VOI` beats random selection on synthetic budget task |
| **W4** | **Optional Local LLM Brain (`ModelPort` B: `llama.cpp` AVX-512 + `Qwen3`)** (~6 hrs) | Compile `llama.cpp` with `-DGGML_AVX512=ON` (or prebuilt), download `Qwen3-1.7B/4B Q4_K_M`, measure real **TTFT, tok/s, peak RSS (`<=4 GB`), and quality** on 10 formulation/hypothesis tasks vs `ModelPort A` | Keep **only** if CPU speed & quality are usable on phone (`>=5 tok/s` or acceptable async batch); else keep `A` + opt-in `C` (`google-genai`) |
| **W5** | **First End-to-End Discovery Experiment + Step-Harm Audit** (~8 hrs) | Run **1 real scientific experiment** on **4 CPUs**: *Bitemporal Belief Revision + Info-Theoretic Compression vs Flat RAG vs Decay* on a contamination-free synthetic + held-out benchmark (paired seeds `n>=5`, Holm-Bonferroni, `Traverse`-style step-level harm log). Wire simple parallel baseline → test if `ShinkaEvolve`/`CodeEvolve` loop actually beats it (`arXiv:2602.16805` test!) | Reproducible from clean checkout via 1 command; full `runs.jsonl` hash chain + **15-line phone report** showing exact win, null, or refutation |
| **W6** | **Ingest ChatGPT `UniAi` Corpus + `AiForge ↔ UniForge` Contract** (~6 hrs) | Run `rag.py` noise filter on exported `UniAI-Founder-Edition` / Issue `#48` / PR `#29` ideas (stripping status spam!); extract candidate `UniAi` research questions with primary DOI checks; test clean **MCP handoff** of 1 verified `AiForge` spec to frozen `UniForge` (`dialogue_orchestrator` fixed!) | Zero status-spam pollution in RAG; 1 verified **idea → Z3/experiment → `runs.jsonl` → `UniForge` MCP** closed loop + **Decision: Scale / Iterate / Pivot** |

---

## 4. Phone-Friendly Operating Protocol (How You Drive This From Your Phone)

Every task/milestone ends with a **≤ 15-line Phone Digest**:
1. **What ran:** exact command + exit code (`PASS / FAIL / BLOCKED`)
2. **Real numbers:** metric vs baseline (no vanity `100%` on `0` items!)
3. **What broke / honest unknown:** exact file + failure
4. **Next 1 decision:** `YES / NO / A / B`

**Safety Guardrails (Honest `SINGLE_AUTHOR_LOCAL`):**
- Never edit `UniForge` locked kernels or push to GitHub without explicit command.
- Keep `$0.00` spend cap default (no paid API call without explicit yes).
- Snapshot SQLite DBs before any schema change; never delete failed `runs.jsonl` rows.
- Every external paper/tool claim marked `PRIMARY_VERIFIED` (with arXiv/repo link) vs `SECONDARY_UNVERIFIED` vs `HYPOTHESIS`.

---

## 5. Self-Audit: Did Plan v2.0 Actually Fix Plan v1.0's Failures?

| Plan v1.0 Fatal Flaw (Red-Team / Victory Audit) | Fixed in Plan v2.0? |
|---|---|
| 2 new DBs, 14 tables, 8 Protocols, 12-step FSM, 16 enums | **FIXED:** 1 repo, `<1,500` LOC, 6 modules, `runs.jsonl` (+ optional single `aiforge.db` W2) |
| Empty brain (zero math/discovery/ML decision) | **FIXED:** `CEGIS+Z3`, `PC` causal discovery, `MDL`, `Beta-VOI`, `model2vec`+`sqlite-vec`, `llama.cpp` AVX-512 `Qwen3`, `CodeEvolve`/`ShinkaEvolve` |
| Potemkin stubs (`invention_engine`, `unitie`, `mcts_planner`, `five_councils`) | **FIXED:** Zero stubs copied; 75 leaky files moved to `_archive/` |
| Impossible gates (hardware Key 2, separate UID on `NOPASSWD` sudo, solo Cohen's `κ`, cgroup v2 cascade) | **FIXED:** Honest `SINGLE_AUTHOR_LOCAL` mode + pure-CPU runnable W1–W6 exit gates |
| Zero timeline / zero backups / zero phone UX | **FIXED:** W1–W6 hour estimates, **Day-1 10-DB backup**, 15-line phone digests |
| Unverified CSV/external refs (`ScientistOne`, `FlashScript`, `SKILL.nb`, `Zep`, `Titans`, `TabPFN`) | **FIXED:** All verified live on arXiv (`2605.26340`, `2610.33876`, `2606.08049`, `2501.13956`, `2501.00663`, `2511.08667`, `2605.13986`) + `2602.16805` & `2605.08956` added! |
| `UniForge` mixing / ChatGPT clash | **FIXED:** 100% standalone `AiForge`; `UniForge` frozen; ChatGPT left on `UniAi` + **W6 Noise-Filter Ingestor**! |

---

## 6. One Single Go/No-Go Question to Start **Week 1** Right Now

Approve **Week 1** (offline, ~10 mins of execution, zero GitHub writes, zero spend):
1. Backup all **10 existing `.db` files** (+ SHA-256 manifest) to `<VM_HOME>/backups/`
2. Move the 75 leaky copied files in `AiForge` → `_archive/uniforge_ref/` + add `.gitignore` + complete missing MIT license notices
3. Harden `experiments.py` (`git_sha`, `prev_hash`, `allow_nan=False`, `flock`) & `mcp_server.py` (fix `[]` crash, stable `content_sha256`, real Z3 hook) + add `model_port.py`
4. Verify **0 `UniForge` imports** + `pytest` green + **local Commit 1** in `AiForge`!

Reply **`Start Week 1`** (and optionally note whether you want **Week 3/4** local LLM `llama.cpp` `Qwen3` included later: `B` yes / `A` skip for now).
