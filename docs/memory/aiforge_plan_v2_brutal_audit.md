> **Archived Session Artifact (Sanitized for Public Repo)** — original `aiforge_plan_v2_brutal_audit.md`.
> VM paths, private issue references, and placeholder IDs redacted. For current live truth, read `docs/HANDOFF_MEMORY.md` and `docs/ADR-001.md` first.

# Harsh Line-by-Line Audit — `AiForge Master Plan v2.0`

**Overall Verdict:** **`STRONG REJECT` (Better than v1.0, still fundamentally broken in hardware, math, citations, and timeline.)**  
**Auditors:** 4 independent read-only critics (`citation-line-auditor`, `systems-cpu-engineer`, `frontier-ai-critic`, `solo-founder-critic`).  
**Discipline:** Zero edits to `AiForge`, `UniForge`, DB contents, or GitHub.

---

## 1. Honest Scorecard (`v1.0` → `v2.0`)

| Axis | v1.0 | **v2.0** | Auditor | Key Verdict |
|---|---:|---:|---|---|
| **Factual Integrity & Traceability** | `4.2` | **`4.8 / 10`** | `citation-line-auditor` | Zero fake arXiv IDs, but `model2vec` model conflation, `ESBMC`→`Z3` error, Bachelor's thesis listed as "breakthrough paper", dropped scopes & blog laundering |
| **Hardware & Stack Realism** | — | **`3.2 / 10`** | `systems-cpu-engineer` | `sqlite-vec` **cannot load** in pyenv Python `3.12.16`; `python3 -I` leak test broken; Skylake-SP lacks VNNI/BF16 |
| **Operational / Backup / Security** | — | **`2.5 / 10`** | `systems-cpu-engineer` | Same-VM backup is fake; `backup_database()` widens `0600→0644`; `mcp_bridge.py` leaks `GITHUB_TOKEN_FILE`; raw `os.fork()` on `NOPASSWD` sudo VM |
| **Scientific Depth** | `2.0` | **`3.8 / 10`** | `frontier-ai-critic` | Better framing, but `300 LOC` for 7 algorithms = shrunk Potemkin stubs; `Z3`/`PC`/`MDL` assumptions violated |
| **True Discovery Power** | `1.0` | **`2.1 / 10`** | `frontier-ai-critic` | `arXiv:2602.16805` own-goal: *domain experts* (not 1.7B–4B LLMs) invented the winning formulation |
| **Eval & Benchmark Rigor** | `2.5` | **`3.2 / 10`** | `frontier-ai-critic` | `split-conformal` violates exchangeability; `Beta-VOI` fails on correlated hypotheses; `n=20–30` queries is noise |
| **Timeline & Scope Honesty** | — | **`2.0 / 10`** | `solo-founder-critic` | Claims **`38h`** vs **`96–172h` realistic** (**2.5×–4.5× lie**); W3 implodes (`8h` vs `28–50h`) |
| **Solo-Founder-on-Phone Executability** | `2.0` | **`2.5 / 10`** | `solo-founder-critic` | Missing mobile ChatGPT export pipeline, OOM/disk cleanup, and mobile approval UX |
| **Real-World ROI / Value** | `1.5` | **`1.8 / 10`** | `solo-founder-critic` | 10–24 calendar weeks of mini-lab plumbing before **1** user-visible `UniAi` result |

---

## 2. Top 10 Kill-Shots Caught (Live-Verified on Disk & VM)

1. **`sqlite-vec` CRASHES on this VM:** pyenv Python `3.12.16` (`sqlite 3.45.1`) has `enable_load_extension = False` / `load_extension = False` (`AttributeError`). *(And `which sqlite3` hits Android SDK `3.50.6` — version skew!)*
2. **`python3 -I` leak test is BROKEN:** `python3 -I -c "import uniforge"` **succeeds** because `-I` still processes all 12 editable `.pth` files in pyenv's `site-packages`. Only a clean `venv` isolates `AiForge`.
3. **`model2vec` Two-Model Conflation (L23, L100):** `blink-multilingual-64M` is **`64M` params (`256 MB` + `7.42 MB` tokenizer; `64 MB` int8 ONNX)** — NOT `~30 MB` (`7.7M` params = English-only `blink-8M`!), and `shimmer-multilingual` is **`3.0M` params** (not `76k`/`<1 MB`). Static bag-of-token-vectors collapses word order/negation (`"A causes B" ≈ "B causes A"`), shatters unnormalized Romanized Hinglish (`samjh/samajh/smjh`), and **double-votes** with `shimmer` inside RRF (both distilled from `blink`)!
4. **Skylake-SP CPU Reality (`lscpu`):** Family 6 model 85 has `avx512{f,dq,cd,bw,vl}` **only** — **NO `avx512_vnni`, NO `avx512_bf16`, NO `avx512_fp16`, NO `amx_*`**. Measured DRAM BW: **`22.6–29.5 GB/s`** (`>38.5 MiB` L3). Realistic `llama.cpp` Q4_K_M decode:
   - `Qwen3-1.7B` (`~1.22–1.4 GB`): `~7–15 tok/s`, 2k-ctx TTFT `~50–100s`
   - `Qwen3-4B` (`~2.5 GB`): **`~3.5–6.5 tok/s`**, 2k-ctx TTFT **`~2–4 min`**, `<think>` trace **`3.5–7 min/query`**!
5. **Line-by-Line Citation Defects:**
   - **L40:** `arXiv:2606.16886` (`VerIbmc`) uses **`ESBMC`**, **NOT `Z3`**. **`arXiv:2508.00013` is an undergraduate Bachelor's thesis**, not a "breakthrough paper".
   - **L39 vs L101:** `arXiv:2608.27472` (PGM 2026 poster) covers *observational* BNSL + 3 cloud LLMs (no interventions!), and shows non-LLM BNSL got only `77%` vs `96%` with LLM priors — contradicting W3's *"NO LLM priors needed!"*.
   - **L35:** `arXiv:2602.16805` is *"Competitive with"* (not *"Beat"*); **domain experts**, not a small LLM, created the `0.3523 → 0.3482` formulation (`$20` budget; `SCS` `6/9`, `IID RS` `4/9`).
   - **L36:** `arXiv:2605.08956` (NeurIPS 2026 Position Paper) cites Hao et al. (2026) secondarily — wording shifted & `4.84× citations` dropped.
   - **L24:** `Logies` (`logies.de`) is a **personal blog**, not primary research; `sqlite-vec` is pre-v1.
   - **L28:** `CodeEvolve` (`2510.14150`) is **`EMNLP 2026 Findings`**, not main conf; `TabPFN-3.5` (`2609.17895`) already exists.
   - **L41:** `SKILL.nb` (`91.7%` / `4.2%`) applies only to `WebArena-Verified` (`53.7%` single-round SR); `FlashScript` omits `120 WorkBench` scope.
   - **L120:** Plan mandates `PRIMARY_VERIFIED | SECONDARY_UNVERIFIED | HYPOTHESIS` tags — **`0` rows in §1 actually carry them.**
6. **Exact Disk & Code Errors:**
   - **L88–89:** Leaky static imports = **`50/75`** (`51/75` w/ `importlib` `cedar_policy.py`), **not `55/75`**.
   - **L99/L132/L141:** **`12` `.db` files** exist (`10` WAL app DBs + `2` NSS PKI `cert9.db`/`key4.db`), not 10; `backup_database()` widens `0600→0644`; `<VM_HOME>/backups/` sits on the **same ephemeral VM disk** (fake backup!). *(Note: read-only probe opened 7 DBs with `?mode=ro` w/o `immutable=1`, materializing 0B `-wal` / 32 KiB `-shm` sidecars — DB contents untouched.)*
   - **L84–85:** `mcp_server.py` is already **`168` LOC** (`> ~160`); `_handle_rpc([])` crashes (`AttributeError`), `last_afir_draft='str'` / `turn='abc'` crash (`ValueError`), `seen_hashes='abc'` → `['a','b','c']`, `tests_passed='false'` → `True`.
   - **L67–84:** LOC sum = **`970`** vs `<1,500` claim; `experiments.py` lacks `flock`, `fsync`, `allow_nan=False`, `prev_hash`, `git_sha`.
   - **L142:** Exactly **`3` MIT packages** lack `LICENSE` files (`unimemory`, `univerify`, `uniskill`); `6` `core_utils/` files remain `UNIFORGE_ROOT_UNDECLARED`.
7. **Security Traps:** `mcp_bridge.py:67` copies `os.environ` (**leaks `GITHUB_TOKEN_FILE` & `GDRIVE_TOKEN_FILE`** to MCP children!); `mutation_worker.py:35` calls raw `os.fork()` with no netns/seccomp — unsafe for LLM-mutated `CodeEvolve`/`ShinkaEvolve` code on a `NOPASSWD: ALL` sudo VM!
8. **Statistical & Math Flaws:** `Beta-VOI` assumes independent `0/1` outcomes; `split-conformal` breaks under non-exchangeable adaptive/evolutionary search (`n<19` at `α=0.05` = `[-∞, +∞]`); `n=20–30` queries gives `±15–20 pt` CI noise (and `sqlite-vec` is absurd for 20 docs when `numpy` does it in `<0.05 ms`!). W5 synthetic bitemporal benchmark commits inverse-crime circularity.
9. **Internal Contradictions:** `OFFLINE ONLY` (L3) vs `pip install`/HF downloads (L100/L102); `UniForge frozen` (L4/L117) vs W6 fixing `dialogue_orchestrator` (L104); `W3` vs `W4` (`llama.cpp`, L26/L102/L146); `W1` "`~10 mins`" (L140) vs "`~4 hrs`" (L99); `W1` wires Z3 receipts 2 weeks before `W3` builds Z3; `W5` tests bitemporal+compression never scoped in W2/W3; `₹0` vs `$0`.
10. **Timeline Fantasy (`38h` claimed vs `96–172h` realistic):**
    - `W1`: `4h` → **`8–14h`** · `W2`: `6h` → **`14–24h`** · **`W3`: `8h` → `28–50h` (PRIMARY IMPLOSION!)** · `W4`: `6h` → **`10–18h`** · **`W5`: `8h` → `22–40h` (SECONDARY IMPLOSION!)** · `W6`: `6h` → **`14–26h`**.
    - That is **10–24 calendar weeks** at solo phone pace (`~1–2 hrs/day`) with zero ChatGPT mobile export spec and zero mobile approval UX.

---

## 3. The Honest Ruthless Slim-Down (`v2.1` — STOP Writing v3.0 Plans!)

> **Consensus of all 4 critics:** Stop designing miniature research frameworks. **1 week · `6–10h` · `<300 LOC` · `0` new deps · `UniForge` truly frozen.**

1. **`~1h` — Real Safety & Cleanup:** Proper SQLite `.backup()` of the **10** named app DBs (preserving `0600` mode!) + SHA-256 manifest (export off-VM when ready); **DELETE** `src/aiforge/modules/` (those 75 files already live safely in `UniForge` git!) + add `.gitignore` + pick **1** root `LICENSE` + **Commit 1** + clean Python `venv` (never trust `python3 -I`).
2. **`~2h` — Real Data In:** Save **1** real ChatGPT export or `gh issue view 48` dump into `data/` + write a **40-line** idea extractor (soft-demote status noise to a quarantine file — **never hard-delete tacit failure notes!**).
3. **`~4–6h` — 1 Real Working `UniAi` Capability (`<200 LOC`):** Pick **one** concrete script on real data (e.g. `rg`/FTS5 search with Romanized Hinglish char-ngram normalization over your real corpus, OR 1 real `Z3` invariant script) — **0** `sqlite-vec`, **0** `llama.cpp`, **0** `CodeEvolve`, **0** `PC`/conformal/`VOI` until `n>=50–100` real cases justify them!
4. **`~1h` — Phone Reality Check:** Output a **≤10-line** phone-readable result. **Hard Kill Criteria:**
   - **Day 3:** If `>=1` new planning `.md` doc was written OR `0` real-data Python scripts ran → **stop planning immediately.**
   - **Day 14:** If `>50%` commits are plumbing OR `0` real tasks beat plain chat/FTS5 → **keep `AiForge` as a simple `scripts/` folder.**

*(Only adopt later, individually gated: `model2vec` in a clean venv if corpus `>=500` docs; `Qwen3-1.7B` ONLY with A/B `AVX2` vs `AVX-512` benchmark; `FCI` / `EIG/cpu_s` / anytime-valid e-values when real data exists.)*
