> **Archived Session Artifact (Sanitized for Public Repo)** — original `aiforge_external_brief.md`.
> VM paths, private issue references, and placeholder IDs redacted. For current live truth, read `docs/HANDOFF_MEMORY.md` and `docs/ADR-001.md` first.

# AiForge — External AI & Collaborator Briefing Pack

> **Purpose:** Use this file when explaining **AiForge** to **ChatGPT, Meta AI, Claude, or any technical reviewer** so they understand *exact reality* — what is already built, what is only planned, our hard constraints, and how to give useful, honest feedback (without hallucinating or drifting off-topic).
>
> **Safety:** This file contains **zero secrets, zero tokens, zero local machine paths, and zero private repository data**. It is safe to paste directly into external AI tools.

---

## 1. How to Share This (3 Quick Modes)

- **Mode A — Short Intro (30 seconds):** Paste only **Section 2 (Quick Pitch)** when you just want a fast explanation or high-level discussion.
- **Mode B — Deep Technical Context (Best for real review):** Paste **Sections 2 through 9**, followed by one prompt from **Section 10**.
- **Mode C — Phone-Friendly Tip:** Upload this `.md` file directly (if the app supports file attachments) and send just **one prompt** from Section 10.

---

## 2. Quick Pitch (Copy-Paste Ready)

### English
> I am building **AiForge** (`https://github.com/UniAiOwner/AiForge`), a standalone, CPU-first, pure-Python-stdlib **AI Research, Intelligence Architecture & Engineering System**. It is NOT a generic chatbot or LLM wrapper. Its job is to help research, test, falsify, architect, and verify AI systems rigorously — using tamper-evident hash-chained logs, hard claim-evidence maturity gates, deterministic multi-seed experiments, prompt-injection-aware excerpt fencing, and strict MCP tool contracts — while keeping human approval final.
>
> Right now our active focus is **100% on AiForge itself** (separate from any downstream AI products or ecosystem tools). A minimal working core (`v2.1`, zero external dependencies) is already built and pushed to branch `feat/v2.1-thin-slice`. Our next audited plan (`v2.5`, pre-execution score `8.7/10`) unifies architecture validation (`AF-IR v1`), strict 5-tool MCP contracts, phone-usable out-of-band human approval, fast CI, and a non-tautological CPU benchmark comparing heuristics vs deterministic verifiers vs optional `z3`.

### Hinglish (Simple Version)
> Main **AiForge** bana raha hoon — ek standalone, CPU-first, zero-dependency **AI Research, Architecture & Engineering System** (ye koi normal chatbot ya LLM wrapper nahi hai). Iska kaam hai AI ideas/architectures ko **scientifically test, falsify, verify, aur design** karna — tamper-proof logs, strict claim-evidence rules, reproducible experiments, aur human-in-the-loop approvals ke saath. Abhi poora focus **sirf AiForge** par hai. Basic working core (`v2.1`) ready aur tested hai (`feat/v2.1-thin-slice`), aur next verified plan (`v2.5`) mein architecture validator, safe 5-tool MCP interface, phone-friendly approval, CI, aur real CPU benchmark add hoga.

---

## 3. Core Vision, Scope & Boundaries

- **What AiForge IS:** A disciplined software workbench/foundry for investigating intelligence mechanisms, recording evidence vs counter-evidence, running reproducible CPU-first experiments, validating system architectures (`AF-IR v1`), and preserving full provenance so claims are earned rather than guessed.
- **What AiForge IS NOT:**
  - Not a monolithic LLM wrapper or "autonomous AGI agent."
  - Not a competing general-purpose coding agent (the host environment executes workspace tasks; **AiForge engineers, evaluates, and keeps records; the human decides**).
  - Not a heavy GPU training framework or multi-service enterprise platform.
- **Boundary Context (keep crisp):** AiForge is kept **strictly independent** from sibling project-ecosystem tools (e.g., `UniForge`) and downstream AI product repos. It has zero imports from them and zero required coupling. **Current active work is 100% on AiForge.**

---

## 4. Non-Negotiable Engineering & Scientific Principles

1. **Evidence before claims:** Distinguish verified facts, primary experiments, preprints, secondary summaries, speculation, and unknowns.
2. **Falsification first:** Every claim and experiment requires a non-empty falsification criterion before execution.
3. **Provenance & tamper resistance:** Append-only SHA-256 hash-chained JSONL logs (`prev_hash` + `flock` + `fsync` + `allow_nan=False`).
4. **Separate proposal from approval:** An agent's own JSON flag or self-chosen reviewer string is **never** human approval.
5. **Deterministic gates over prose rules:** Maturity checks, schema validation, path confinement, and payload caps are enforced in code.
6. **Radical simplicity:** Smallest coherent pure-stdlib architecture first; heavy dependencies (`torch`, embeddings, vector DBs) are **only** considered if a measured benchmark proves a real gap.
7. **Honest reporting:** Report `PASS`, `FAIL`, `SKIP`, and `BLOCKED` accurately. Never claim guaranteed AGI, zero hallucinations, perfect security, or `100%` correctness.
8. **No fake novelty / no fake citations:** Never fabricate paper IDs, benchmarks, or test metrics.

---

## 5. What Is ALREADY Built & Verified (`v2.1` — Real Code)

- **Repository:** `https://github.com/UniAiOwner/AiForge` (public)
- **Live pushed branch:** `feat/v2.1-thin-slice` (`4c04b33`) — `main` (`2c72111`) remains untouched with the original 4-file plugin skeleton (`.gitignore`, `plugin.json`, `rules/AGENTS.md`, `skills/aiforge-foundation/SKILL.md`).
- **Runtime:** Pure Python `>=3.11` stdlib (`dependencies = []`), zero required third-party packages.

| Module | Status | What It Actually Does |
|---|---|---|
| `src/aiforge/experiments.py` | **Built & tested** | Append-only SHA-256 `prev_hash`-chained JSONL run logger (`flock`, `fsync`, `allow_nan=False`, `git_sha`, full tamper/delete/reorder detection). |
| `src/aiforge/ledger.py` | **Built & tested** | Event-sourced Claim-Evidence Ledger with deterministic maturity states (`UNKNOWN` → `PROPOSED` → `EXPERIMENTAL` → `VALIDATED` → `REPRODUCED` → `ESTABLISHED` / `REJECTED`), counter-evidence blocking, `runs.jsonl` SHA linkage, and phone-friendly CLI (`list`/`show`/`verify`). |
| `src/aiforge/harness.py` | **Built & tested** | Multi-seed deterministic experiment runner with real CPU/RAM/Python env capture, mechanical threshold evaluation (`SUPPORTED_LOCAL` / `FALSIFIED` / `ERROR`), and automatic `PRIMARY_EXPERIMENT` linkage into `ledger.py`. |
| `src/aiforge/ingestor.py` | **Built & tested** | Soft-quarantine ingestor separating `IDEA_EVIDENCE` from `QUARANTINED_STATUS_NOISE` — never hard-deletes; rescues tacit failure/risk signals (`DRIFT`, `FAIL`, `OOM`, `bug`, `retract`, `mismatch`, etc.). |
| `src/aiforge/search.py` | **Built & tested** | Pure-stdlib SQLite FTS5 search (`0600`, WAL mode) with Romanized Hinglish normalization (`samjh`/`samajh`/`smjh`, `nhi`/`nahi`, vowel collapse), intact Devanagari, exact DOI/arXiv tokens, char `3–5`-grams, explicit `project_scope`, correct ascending `bm25()` sign (no `abs()` bug), no temporal decay on stable facts, `<=10`-line CLI. |
| `src/aiforge/mcp_server.py` | **Built & tested** | Hardened stdlib stdio JSON-RPC 2.0 MCP server (currently exposes `aiforge_dialogue_step` with strict bool-free typing, malformed payload handling, `content_sha256` excluding `turn`, fail-closed `formal_proven: False`). |

**Verified Checks (on `feat/v2.1-thin-slice`):**
- Clean-clone tests (no local `data/`, no `_archive/`): `19` discovered → **`16 PASS, 3 skipped, 0 fail`** (`1.076s`, `unittest`).
- Local tests (with local fixtures): **`19/19 OK`** (`1.388s`).
- Built-in synthetic retrieval smoke (`harness --builtin-smoke`): `SUPPORTED_LOCAL`, `mean=1.0`, `std=0.0`, `3/3` seeds, `162.126 ms` *(explicitly labeled as a plumbing smoke test, NOT scientific validation)*.
- `ruff` critical checks (`E9,F63,F7,F82`): `All checks passed!`
- Secret & forbidden-path scan: Clean (`data/`, `_archive/`, `.venv/`, `*.db*`, `*.jsonl` excluded from GitHub).

*Note on older stacked branches:* Earlier Dec 2026 branches (`docs/vision-and-plan`, `m0/host-feasibility`, `feat/phase1-afir-core`, `feat/phase2-evidence-bridge`, `feat/phase3-invention-proof`) exist on GitHub with 18 foundation docs, `AF-IR v1` Pydantic schema/validator, SQLite storage, and prototypes. They also contain things we intentionally dropped (e.g., a placeholder arXiv ID, hard `pydantic`/`mcp` SDK dependencies, committed `dev_logs.txt`, and tight sibling-repo coupling).

---

## 6. Next Audited Plan: `AiForge v2.5` (Designed, NOT Yet Built)

**Honest pre-execution rating:** **`8.7 / 10`** *(Architecture `8.8`, Security/Gov `8.5`, Scientific Rigor `8.7`, Scope/Simplicity `8.9`, Implementation Readiness `8.6`)*. Real `9.5+` is only earned *after* execution, green CI, benchmark run, and human merge.

### A. Single Persistence Spine (`$AIFORGE_DATA_DIR`, `0o700` dirs / `0o600` files)
- **Source of Truth (append-only hash-chained JSONL, Unicode NFC + `sort_keys=True` + `allow_nan=False`):**
  - `runs.jsonl` (`aiforge-run/0.2`), `ledger/claims.jsonl` (`aiforge-ledger/0.2`), `afir/events.jsonl` (`aiforge-afir-event/0.1`), `corpus.jsonl`, `quarantine.jsonl`.
- **Derived index only:** `search.db` (SQLite FTS5, rebuildable; MCP opens `?mode=ro`).
- **CAS & idempotency (`AF-03`):** Single-file atomic event append with `expected_rev` (rejects `bool`) and `(operation, project_id, idempotency_key)` + full-payload NFC fingerprint, separated from trace `request_id`/`correlation_id`.
- **Known scale ceiling:** `O(N)` verify-on-append fits ~5k events (~10 MB); >10k events or multi-host triggers swapping behind the store interface to `0o600` SQLite WAL.
- **Orthogonal governance state:** Epistemic `status` (`UNKNOWN`..`ESTABLISHED`/`REJECTED`) stays separate from **`review_state`** (`DRAFT`, `PENDING_HUMAN_REVIEW`, `HUMAN_APPROVED`, `HUMAN_REJECTED`).

### B. Canonical 5-Tool MCP Surface (`aiforge-mcp/1.0`, `"aliases": prohibited`)
1. `aiforge_search` (READ — mandatory non-empty `project_scope`, no `null`/`""`/`"*"`)
2. `aiforge_claim_record` (WRITE — `register_claim` / `add_evidence`; forbids self-promoting `REPRODUCTION` / `PEER_REVIEWED_PAPER`)
3. `aiforge_afir_validate` (READ — pure-stdlib `AF-IR v1` structural + semantic + 3-color DFS cycle checks)
4. `aiforge_afir_publish` (WRITE — CAS `expected_rev`, forces `review_state = "PENDING_HUMAN_REVIEW"`)
5. `aiforge_afir_get` (READ — returns revision + verified `content_hash`)

- **Hard safety contract:** `256 KiB` inbound/outbound caps, `document <= 200 KiB`, nesting depth `<= 16`, `5.0s` timeout, runtime `additionalProperties: false`, **0 subprocesses in MCP handlers**, **0 arbitrary code-exec tools**, **0 writes outside `$AIFORGE_DATA_DIR`**, secret/host-path redaction.
- **Fresh-clone `mcp_config.json`:** `python3 -u -m aiforge.mcp_server` (`PYTHONPATH=src`, zero `uv`/`.venv`/`PLUGIN_DATA` crash). Data dir resolves `AIFORGE_DATA_DIR` → `PLUGIN_DATA/aiforge` → `XDG_DATA_HOME/aiforge`.

### C. Security, Fencing & Phone-Usable Human Approval
- **`approvals.py` (CLI-only, never imported by MCP):** Free-form `reviewer != created_by` is downgraded to non-authoritative `agent_review_note`. Promoting out of `PENDING_HUMAN_REVIEW` requires an out-of-band `.aiforge/approvals/<decision_id>.json` receipt (`subject_sha256`, pinned allowlist login, expiry, unused `nonce`, exact `acknowledge_counter_event_ids`) merged onto protected `origin/main` via **GitHub Mobile or web PR**.
- **`fencing.py` (honest threat model):** 64-bit random nonce `<untrusted_source_{nonce}>`, HTML/XML escaping, ANSI/control/bidi/zero-width stripping, `4,000`-char cap, `raw_sha256` before truncation.
  - **DOES prevent:** delimiter/attribute breakout, ANSI/bidi spoofing, unbounded stuffing.
  - **DOES NOT prevent:** semantic prompt injection inside LLM weights (mitigated via typed schemas, read-only tool split, `PENDING_HUMAN_REVIEW` gate, and `UNVERIFIED` provenance tags).

### D. Dual-Env Optional `z3` & Non-Tautological Benchmark
- **Core `.venv/`** stays 0-dep. Optional `[verify]` = `z3-solver==5.5.0.0` lives in separate gitignored `.venv-verify/`. Missing `z3` → clean `SKIP` (core/Arms A+B) or `BLOCKED` (explicit Arm C).
- **3 constraint/planning families** × `N = {10, 25, 50, 100, 200}` (`15` cells; disjoint `dev=30` / `test=120` + `150` adversarial mutated candidates; frozen `benchmarks/manifest_v1.json`; `<60s` CPU target):
  - **F1:** Disjunctive scheduling
  - **F2:** Graph 3-coloring near phase transition
  - **F3:** Correlated 3D 0-1 multi-dimensional knapsack (`z3.Bool`)
- **3 arms:** (A) pure-stdlib heuristic/local search, (B) heuristic + independent pure-stdlib verifier gate (tested on adversarial mutated candidates!), (C) `z3-solver 5.5.0.0` with strict `50/250/1000ms` timeouts.
- **Pre-registered kill rules** (Wilson 95% CIs, stratified paired bootstrap `B=10k`, exact McNemar):
  - **H1 (verifier):** `0/150` false-accept (UB `<=2.5%`), `0/120` false-reject, `p95 <= 5.0ms`.
  - **H2a (pooled verified sat/unsat, `@250ms`):** C − A `>= +20 pts` (`p<0.01`, boot LB `>= +10 pts`), TO@250 `<= 35%`, TO@1000 `<= 20%`, RSS `<= 256 MB`, wall `p95 <= 450ms`.
  - **H2b (known-SAT only):** McNemar `p<0.05` & boot LB `>0` (prevents conflating UNSAT certification with feasible search!).
  - **H3 (hybrid rationale):** At `N=200`, `median(C_wall / A_wall) >= 5.0×` (LB `>= 3.0×`), Arm A gap `<= 5%`.
  - **H4 (encoding soundness):** `0/n_sat` Arm C models rejected by Arm B; any violation = hard stop `FALSIFIED`.

### E. Scope, Budget & Delivery Phases
- **Measured target LOC:** `src/aiforge/` `~2,905 L` (`0` non-stdlib imports), `tests/` `~2,179 L`, `benchmarks/` `~1,140 L`, `docs/` `~241 L` (`docs/ADR-001.md <= 95 L`, ~96% smaller than earlier `6,316 L` doc set!), config/CI `~248 L`.
- **Phases:**
  - **Phase 0:** Clean integration branch `feat/v2.5-unified-core` from `origin/main` (zero private/local `data/` history).
  - **Phase 1:** Port `AF-IR v1` schema/validator/NFC canonicalizer, `experiments 0.2`, `ledger 0.2` (`review_state`), `afir_store`, ported edge-case tests.
  - **Phase 2:** `fencing.py`, CLI-only `approvals.py`, 5-tool `mcp_server.py`, `mcp_config.json`, `ADR-001.md`, `<10s` GitHub Actions CI (`unittest` + `ruff` + AST stdlib check + secret/path gate), 12 negative security tests (`T1..T12`).
  - **Phase 3:** Optional `[verify]` env + frozen F1/F2/F3 benchmark + H1–H4 run linked into `runs.jsonl` → `ledger` → `PENDING_HUMAN_REVIEW`.
  - **Phase 4:** Draft PR into `main`, branch protection, archive-tag older branches/PRs `#1`–`#2` before closing unmerged, human merges PR.

---

## 7. Real Constraints & Honest Limitations

- **Hardware / Ops:** CPU-first, no GPU (4-core x86_64 server CPU, 15 GiB RAM, no VNNI/AMX). Solo founder primarily reviewing/approving from a **phone**.
- **Unverified host integration:** Host plugin validation CLI (`agy plugin validate --strict .`) is unavailable on headless Linux build VMs (`BLOCKED` until run on a host with the CLI).
- **Single-account trust limit:** If the dev environment holds both `sudo` and a single GitHub owner push token, a GitHub receipt stops accidental bugs, flags, and prompt injections — **not** a compromised VM. Stronger separation requires a second human GitHub account + branch protection, offline signing keys, or passkey/2FA environment gates.
- **Scale & stats limits:** JSONL `O(N)` verify-on-append caps cleanly around ~5k events; per-family benchmark cells (`n=40`, `±14.8 pts`) and planted-SAT F2 (`n=20`, `±20.1 pts`) are descriptive rather than tightly powered.
- **Research corpus today:** Local notes/secondary summaries only — primary PDF/DOI verification pipeline is a post-Phase-3 stage.

---

## 8. Why Our Process Is Rigorous (Audit Trail)

Before locking `v2.5`, we ran multiple harsh internal audits that **caught and fixed real flaws**:
- `v2.2` sketch (**`5.5/10`**): caught tool-name drift (`AF-02`), missing `</untrusted-source>` escape, spoofable free-form `reviewer`, circular search eval, and missing exit gates.
- `v2.3` revision (**`6.4/10`**): caught missing persistence layer after dropping `storage.py`, `z3` missing inside isolated `.venv`, tautological solver benchmark, undefined phone approval path, unrealistic LOC budget, and fresh-clone `mcp_config.json` breakage.
- `v2.5` audited plan (**`8.7/10`**): all 9 defects + 4 cross-domain contradictions resolved with concrete contracts, numeric kill rules, and explicit residual limits.

---

## 9. What We Want Feedback On (Specific Questions)

1. **Architecture:** Is the append-only hash-chained JSONL spine (`runs.jsonl`, `claims.jsonl`, `afir/events.jsonl`) the right call up to ~5k events, or is there a subtle race/corruption/CAS failure mode we missed?
2. **Security:** For a solo founder approving from a **phone**, is there a simpler or stronger low-friction alternative to merging `.aiforge/approvals/<decision_id>.json` onto protected `main`?
3. **Scientific rigor:** Are F1 (disjunctive scheduling), F2 (graph 3-coloring), and F3 (3D 0-1 MKP) the *best* non-tautological CPU benchmark for evaluating heuristic vs verifier vs bounded SMT — or is there a sharper problem family / statistical test we should swap in?
4. **Scope:** Is anything in Phases 0–4 unnecessary bloat that should be cut? Is any critical capability missing for an AI Research & Architecture System?
5. **Next horizon:** *After* Phase 4 passes, what is the single highest-leverage capability to build next (e.g., primary arXiv PDF/DOI ingestion & claim extraction, contradiction detection, or model-routing cost-vs-accuracy eval)?

---

## 10. Copy-Paste Prompt Templates for ChatGPT / Meta AI

### Prompt 1 — Harsh Principal-Engineer Red-Team Review
```text
Read the AiForge briefing above carefully. Do NOT praise it or agree politely.
Act as a harsh principal systems engineer, security reviewer, and research scientist.
Focus ONLY on AiForge (do not drift into other products or suggest heavy GPU/LLM stacks).

Give me:
1. Top 5 hidden P0/P1 flaws or blind spots in the v2.5 plan (cite exact sections/contracts).
2. Any place where we over-engineered OR under-specified a failure mode.
3. Concrete minimal fixes (pure Python stdlib, CPU-first, solo founder on a phone).
4. Your independent honest score out of 10 with deductions.
5. Clearly label anything you are uncertain about as [UNKNOWN].
```

### Prompt 2 — Benchmark & Statistics Critique
```text
Critique ONLY Section 6.D (the dual-env z3 vs heuristic vs deterministic-verifier CPU benchmark).
Assume 4-core CPU, 0 GPU, <60s total budget, and a solo researcher who wants genuine non-tautological evidence.
- Are F1/F2/F3 well-chosen, or where could encoding bias / generator bias / multiple-comparisons error hide?
- Are H1, H2a, H2b, H3, H4 statistically coherent given n=120 total (n=40/family)?
- What concrete improvement (without increasing runtime >2x) would make this benchmark publishable-grade honest?
```

### Prompt 3 — Primary Research & Next-Milestone Advisor
```text
Based on the AiForge v2.5 plan above, suppose Phases 0–4 are complete and passing.
Suggest ONLY the top 3 highest-leverage next research/engineering capabilities for AiForge
(strictly CPU-first, low-dependency, verifiable, useful for designing and auditing real AI systems).
For each: state the problem it solves, exact measurable metric, falsification rule, and 1 foundational peer-reviewed paper/standard.
Do NOT invent arXiv IDs or DOIs — write [VERIFY_ID] if you are not 100% certain.
```

---

## 11. Quick Checklist Before Pasting Elsewhere
- [x] Zero GitHub tokens, API keys, or `.env` values.
- [x] Zero private repository comments, issue dumps, or internal filesystem paths.
- [x] Clear separation between **already built (`v2.1`)**, **planned (`v2.5`)**, and **deferred / unknown**.
