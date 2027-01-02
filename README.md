# AiForge (v2.5 Core)

Standalone offline AI research, evidence, AF-IR validation, search, and MCP workspace — kept **strictly separate** from `UniForge`.

- **Runtime:** Pure Python `>=3.11` stdlib only in `src/aiforge/` (`dependencies = []`, zero external core deps, CPU-first).
- **Data directory:** `AIFORGE_DATA_DIR` -> `PLUGIN_DATA/aiforge` -> `XDG_DATA_HOME/aiforge` -> `~/.local/share/aiforge` (`0o700` dirs / `0o600` files, `O_NOFOLLOW`).
- **Provenance:** 75 upstream `UniForge` reference files are archived locally in gitignored `_archive/uniforge_ref/` (never imported or pushed). See [PROVENANCE.md](PROVENANCE.md), `LICENSES/unigov-LICENSE`, and [docs/ADR-001.md](docs/ADR-001.md).
- **Public-repo hygiene:** Corpora, ledgers, JSONL logs, SQLite DBs, keys, and `.venv-verify/` are gitignored and blocked by CI.

## Core Modules (`src/aiforge/`)
- `config.py` — Data-dir resolution, path confinement, `O_NOFOLLOW`, `0o600`/`0o700`, atomic temp + `fsync` + `os.replace` writes.
- `contracts.py`, `canonical.py`, `evidence.py` — `aiforge-mcp/1.0` error/ok envelopes, secret/path redaction, NFC canonical hashing, trust/conclusion enums.
- `afir_schema.py`, `validator.py` — Pure-stdlib AF-IR v1 schema and structural/semantic/cycle validation (`VALIDATOR_VERSION = "2.5.0"`).
- `experiments.py`, `ledger.py`, `afir_store.py`, `harness.py` — Hash-chained JSONL spine (`aiforge-run/0.2`, `aiforge-ledger/0.2`, `aiforge-afir-event/0.1`), orthogonal `review_state`, CAS + `AF-03` idempotency, mandatory `runs_path` verification.
- `fencing.py` — Per-call 64-bit nonce `<untrusted_source_{nonce}>` escaping with ANSI/bidi stripping, length caps, and `raw_sha256` (does NOT prevent semantic prompt injection).
- `approvals.py` — **CLI-only** out-of-band `aiforge-human-decision/1` receipt verifier reading `origin/main` (never imported by `mcp_server.py`).
- `ingestor.py`, `search.py` — Hardened JSONL ingestor and read-only (`?mode=ro`) SQLite FTS5 search with Hinglish normalization and scope enforcement.
- `mcp_server.py` — Strict JSON-RPC 2.0 stdio server (`256 KiB` frames, `5.0 s` timeout, `additionalProperties: false`, 0 subprocesses).

## Canonical 5 MCP Tools (`mcp_config.json`)
1. `aiforge_search` — Scoped read-only FTS5 search (`project_scope` required, `limit` `1..10`) returning `fenced_snippet`.
2. `aiforge_claim_record` — `register_claim` / `add_evidence` (`AF-03` idempotent; `PRIMARY_EXPERIMENT` requires verified `runs.jsonl` SHA-256).
3. `aiforge_afir_validate` — Read-only AF-IR v1 validation (`<=200 KiB`).
4. `aiforge_afir_publish` — CAS (`expected_rev`) AF-IR publish forcing `review_state="PENDING_HUMAN_REVIEW"`.
5. `aiforge_afir_get` — Revision read with `content_hash` verification (`hash_verified: true`).

Aliases and dotted tool names are prohibited; `aiforge_dialogue_step` is deferred (see [docs/ADR-001.md](docs/ADR-001.md)).

## Usage
```bash
# Fresh-clone MCP server (zero uv/.venv/PLUGIN_DATA needed)
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -u -m aiforge.mcp_server

# Core CLI & tests
PYTHONPATH=src python3 -m aiforge.harness --builtin-smoke
PYTHONPATH=src python3 -m aiforge.ingestor --papers-csv path/to/papers.csv --comments-json path/to/comments.json
PYTHONPATH=src python3 -m aiforge.search "<query>" --scope <scope> --limit 5
PYTHONPATH=src python3 -m aiforge.approvals verify --decision-id <id> --ledger <ledger> --claim-id <claim_id> --allowlist <login>
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

## Optional Verification Extra (`[verify]`)
Solver benchmarks live outside `src/aiforge/` in `benchmarks/` and use an isolated optional venv:
```bash
python3 -m venv .venv-verify
.venv-verify/bin/pip install -e ".[verify]"   # z3-solver==5.5.0.0
```
Without `z3`, core and Arms A+B report `SKIP` (exit `0`); explicit `--require-z3` reports `BLOCKED` (exit `2`).

## Honest Limits
- Single-account GitHub receipts are classified as `github_receipt_single_account` and do not stop a compromised VM holding a push token / `sudo`.
- `agy plugin validate --strict .` is `BLOCKED` on headless Linux/CI runners where `agy` is absent.
- JSONL verify-on-append is `O(N)` (~5k events ceiling; no multi-host/NFS locking).
- `fencing.py` prevents parser/delimiter/display breakouts, not semantic prompt injection.
