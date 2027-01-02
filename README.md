# AiForge (v2.1 Core)

Standalone AI research, evidence, and intelligence-engineering core — kept **strictly separate** from `UniForge`.

- **Runtime:** Pure Python stdlib (`>=3.11`), zero required external deps, CPU-first.
- **Isolation:** Run via `.venv/bin/python` (`include-system-site-packages = false`; `import uniforge` fails with `ModuleNotFoundError`).
- **Provenance:** 75 upstream `UniForge` reference files (`17,575` LOC) are archived locally in gitignored `_archive/uniforge_ref/` (not imported or pushed). See [PROVENANCE.md](PROVENANCE.md) and `LICENSES/unigov-LICENSE`.
- **Data hygiene:** Local corpora, raw exports, and SQLite DBs stay out of git (`data/` ignored).

## Layout
- `src/aiforge/experiments.py` — Append-only hash-chained (`prev_hash` + `flock` + `fsync` + `allow_nan=False`) JSONL run logger.
- `src/aiforge/ledger.py` — Append-only hash-chained Claim-Evidence Ledger with deterministic maturity gates (`UNKNOWN` → `PROPOSED` → `VALIDATED` → `REPRODUCED` → `ESTABLISHED` / `REJECTED`) and independent-reviewer enforcement.
- `src/aiforge/harness.py` — Multi-seed deterministic experiment harness linking `runs.jsonl` records to `PRIMARY_EXPERIMENT` ledger evidence.
- `src/aiforge/mcp_server.py` — Stdlib stdio JSON-RPC 2.0 MCP server (`aiforge_dialogue_step`, strict input validation, fail-closed `formal_proven: False`).
- `src/aiforge/ingestor.py` — Pure-stdlib ingestor separating `IDEA_EVIDENCE` vs `QUARANTINED_STATUS_NOISE` (no hard deletes; rescues tacit failure signals).
- `src/aiforge/search.py` — Pure-stdlib SQLite FTS5 search (Hinglish normalization, char 3–5-grams, exact IDs, scope filter, ascending `bm25()`).
- `tests/` — Stdlib `unittest` (and `pytest`-compatible) suite; tests requiring local `data/` skip cleanly on fresh clones.

## Usage
```bash
PYTHONPATH=src .venv/bin/python -m aiforge.harness --builtin-smoke
PYTHONPATH=src .venv/bin/python -m aiforge.ledger verify --ledger ledger/claims.jsonl
PYTHONPATH=src .venv/bin/python -m aiforge.search "<query>" --scope <scope> --limit 5
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
```
