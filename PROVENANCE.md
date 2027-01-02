# AiForge Copied-Module Provenance Manifest

- **Source repo:** local `UniAiOwner/UniForge` (HEAD `648f4e2ad6c87a5815a28d6686cd339a8b2f7133`, offline — GitHub untouched)
- **Archived files:** `75` Python files (`17,575` LOC) — moved reversibly from `src/aiforge/modules/` to `_archive/uniforge_ref/` (gitignored local reference snapshot, NOT deleted, NOT imported by `aiforge`)
- **License audit on disk (verified):** Only `packages/unigov/LICENSE` (MIT License, copied to `LICENSES/unigov-LICENSE`) exists on disk in `UniForge`. `packages/unimemory`, `packages/univerify`, and `packages/uniskill` declare `license = { text = "MIT" }` in their respective `pyproject.toml` **without** standalone `LICENSE` files. The 6 `core_utils/` files remain `UNIFORGE_ROOT_UNDECLARED` (no `license` field in root `UniForge/pyproject.toml`, no root `LICENSE` file; same owner).
- **Skipped / missing:** None
- **Explicitly EXCLUDED (Potemkin stubs / wrong ecosystem / Proprietary):** `invention_engine.py`, `unitie/` (undeclared license + stubs), `councils/deliberation/mcts_planner.py`, `unireview/remediate.py`, `ui_designer/`, `android_engine*`, `uniexec/` (Proprietary), `unibus/` (Proprietary/undefined), `uniwatch/`.
- **Deferred Bucket B (fix bugs before copying):** `dialogue_orchestrator.py`, `evidence_rag.py`, `evolution_orchestrator.py`, `scheduler.py`, `uniacf_bridge.py`, `engine_maintenance.py`, `event_key_providers.py`.

| Source (`UniForge`) | Destination (`AiForge`) | License | LOC | SHA-256 (16) |
|---|---|---|---:|---|
| `packages/unimemory/src/unimemory/db.py` | `_archive/uniforge_ref/unimemory/db.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 1028 | `efd180e96554c447` |
| `packages/unimemory/src/unimemory/models.py` | `_archive/uniforge_ref/unimemory/models.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 452 | `7ba02e9f7356a55a` |
| `packages/unimemory/src/unimemory/exceptions.py` | `_archive/uniforge_ref/unimemory/exceptions.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 49 | `a928f62143e736c2` |
| `packages/unimemory/src/unimemory/config.py` | `_archive/uniforge_ref/unimemory/config.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 30 | `5bac4d14b6fd1c9c` |
| `packages/unimemory/src/unimemory/migrator.py` | `_archive/uniforge_ref/unimemory/migrator.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 226 | `379b9891c52b3efe` |
| `packages/unimemory/src/unimemory/semantic.py` | `_archive/uniforge_ref/unimemory/semantic.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 513 | `77fbaf0f69972014` |
| `packages/unimemory/src/unimemory/semantic_neighborhood.py` | `_archive/uniforge_ref/unimemory/semantic_neighborhood.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 304 | `664686991fdc7fb4` |
| `packages/unimemory/src/unimemory/episodic.py` | `_archive/uniforge_ref/unimemory/episodic.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 249 | `820369420c29583d` |
| `packages/unimemory/src/unimemory/working.py` | `_archive/uniforge_ref/unimemory/working.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 217 | `5e03e008acceb66e` |
| `packages/unimemory/src/unimemory/retriever.py` | `_archive/uniforge_ref/unimemory/retriever.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 555 | `c50ea5bb61d83cbc` |
| `packages/unimemory/src/unimemory/beacon.py` | `_archive/uniforge_ref/unimemory/beacon.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 308 | `0687caa2dc20ef21` |
| `packages/unimemory/src/unimemory/graph_intelligence/contracts.py` | `_archive/uniforge_ref/unimemory/graph_intelligence/contracts.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 219 | `7742976d505a630e` |
| `packages/unimemory/src/unimemory/graph_intelligence/fusion.py` | `_archive/uniforge_ref/unimemory/graph_intelligence/fusion.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 119 | `a138795507e48fd2` |
| `packages/unimemory/src/unimemory/graph_intelligence/promotion.py` | `_archive/uniforge_ref/unimemory/graph_intelligence/promotion.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 258 | `a85e2480c677b6af` |
| `packages/unimemory/src/unimemory/graph_intelligence/shadow.py` | `_archive/uniforge_ref/unimemory/graph_intelligence/shadow.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 337 | `2de250f2614d1e18` |
| `packages/unimemory/src/unimemory/graph_intelligence/temporal/__init__.py` | `_archive/uniforge_ref/unimemory/graph_intelligence/temporal/__init__.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 45 | `47b9bb848f74c19b` |
| `packages/unimemory/src/unimemory/graph_intelligence/temporal/adapters.py` | `_archive/uniforge_ref/unimemory/graph_intelligence/temporal/adapters.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 110 | `1770d4deeda77a7e` |
| `packages/unimemory/src/unimemory/graph_intelligence/temporal/comparison.py` | `_archive/uniforge_ref/unimemory/graph_intelligence/temporal/comparison.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 179 | `933a58e4ee6d5a3e` |
| `packages/unimemory/src/unimemory/graph_intelligence/temporal/dataset.py` | `_archive/uniforge_ref/unimemory/graph_intelligence/temporal/dataset.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 282 | `fbc7c7e587699d16` |
| `packages/unimemory/src/unimemory/graph_intelligence/temporal/rule_reasoner.py` | `_archive/uniforge_ref/unimemory/graph_intelligence/temporal/rule_reasoner.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 143 | `3ea81de389fb5e87` |
| `packages/unimemory/src/unimemory/project_intelligence/proposals.py` | `_archive/uniforge_ref/unimemory/project_intelligence/proposals.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 486 | `2bfe87790284ec4b` |
| `packages/unimemory/src/unimemory/project_intelligence/proposal_governance.py` | `_archive/uniforge_ref/unimemory/project_intelligence/proposal_governance.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 190 | `624b04e8a0735fd5` |
| `packages/unimemory/src/unimemory/project_intelligence/proposal_staging.py` | `_archive/uniforge_ref/unimemory/project_intelligence/proposal_staging.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 295 | `aad00225cab6b3db` |
| `packages/unimemory/src/unimemory/project_intelligence/reconciler.py` | `_archive/uniforge_ref/unimemory/project_intelligence/reconciler.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 382 | `d7e1d09b6a531bc9` |
| `packages/unimemory/src/unimemory/project_intelligence/resolution.py` | `_archive/uniforge_ref/unimemory/project_intelligence/resolution.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 210 | `c253c1bf89d4611d` |
| `packages/unimemory/src/unimemory/project_intelligence/event_signing.py` | `_archive/uniforge_ref/unimemory/project_intelligence/event_signing.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 142 | `4356f0da4e189130` |
| `packages/unimemory/src/unimemory/project_intelligence/event_verification.py` | `_archive/uniforge_ref/unimemory/project_intelligence/event_verification.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 487 | `c3d6274c050194b9` |
| `packages/unimemory/src/unimemory/project_intelligence/global_provenance.py` | `_archive/uniforge_ref/unimemory/project_intelligence/global_provenance.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 361 | `cfdef6d4432633da` |
| `packages/unimemory/src/unimemory/project_intelligence/global_sharing.py` | `_archive/uniforge_ref/unimemory/project_intelligence/global_sharing.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 424 | `669f10e9ccea88bd` |
| `packages/univerify/src/univerify/formal/__init__.py` | `_archive/uniforge_ref/univerify/formal/__init__.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 39 | `9c767333fcc229a0` |
| `packages/univerify/src/univerify/formal/models.py` | `_archive/uniforge_ref/univerify/formal/models.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 132 | `bd57c1227a670423` |
| `packages/univerify/src/univerify/formal/solver.py` | `_archive/uniforge_ref/univerify/formal/solver.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 276 | `6de5d614b9219580` |
| `packages/univerify/src/univerify/formal/termination.py` | `_archive/uniforge_ref/univerify/formal/termination.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 354 | `daacccabf86702ad` |
| `packages/univerify/src/univerify/z3_prover.py` | `_archive/uniforge_ref/univerify/z3_prover.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 541 | `1b9a9ba5abe78f50` |
| `packages/univerify/src/univerify/evidence/__init__.py` | `_archive/uniforge_ref/univerify/evidence/__init__.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 32 | `00697a89af25ce5f` |
| `packages/univerify/src/univerify/evidence/artifact_identity.py` | `_archive/uniforge_ref/univerify/evidence/artifact_identity.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 82 | `8f0bea7b65f6b361` |
| `packages/univerify/src/univerify/evidence/attestation.py` | `_archive/uniforge_ref/univerify/evidence/attestation.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 162 | `ee8efc6307591f0d` |
| `packages/univerify/src/univerify/evidence/canonicalization.py` | `_archive/uniforge_ref/univerify/evidence/canonicalization.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 26 | `b4cc5f7c884f4cc6` |
| `packages/univerify/src/univerify/evidence/independent_verifier.py` | `_archive/uniforge_ref/univerify/evidence/independent_verifier.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 218 | `d7d00f9af14fdebf` |
| `packages/univerify/src/univerify/evidence/key_provider.py` | `_archive/uniforge_ref/univerify/evidence/key_provider.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 177 | `fc99341e8cc3110b` |
| `packages/univerify/src/univerify/evidence/manifest.py` | `_archive/uniforge_ref/univerify/evidence/manifest.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 42 | `d076b4b6767e4069` |
| `packages/univerify/src/univerify/evidence/replay_store.py` | `_archive/uniforge_ref/univerify/evidence/replay_store.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 89 | `8beaf59dac7d67d3` |
| `packages/univerify/src/univerify/evidence/trust_registry.py` | `_archive/uniforge_ref/univerify/evidence/trust_registry.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 218 | `2b087f51b8494c3e` |
| `packages/univerify/src/univerify/evidence/verification.py` | `_archive/uniforge_ref/univerify/evidence/verification.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 111 | `f0e5b5c86f61c3da` |
| `packages/univerify/src/univerify/decision/__init__.py` | `_archive/uniforge_ref/univerify/decision/__init__.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 13 | `ea40afd2c9395e15` |
| `packages/univerify/src/univerify/decision/evaluator.py` | `_archive/uniforge_ref/univerify/decision/evaluator.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 121 | `c56a7114a677fa52` |
| `packages/univerify/src/univerify/decision/policy.py` | `_archive/uniforge_ref/univerify/decision/policy.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 25 | `4d7e49856656707b` |
| `packages/univerify/src/univerify/mutation_models.py` | `_archive/uniforge_ref/univerify/mutation_models.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 52 | `d1b951f83f0ed83b` |
| `packages/univerify/src/univerify/mutation_worker.py` | `_archive/uniforge_ref/univerify/mutation_worker.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 113 | `42eb2875eaecc956` |
| `packages/univerify/src/univerify/redaction.py` | `_archive/uniforge_ref/univerify/redaction.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 31 | `f1b4635716916141` |
| `packages/univerify/src/univerify/sbom.py` | `_archive/uniforge_ref/univerify/sbom.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 125 | `ea07a458d2c5cce5` |
| `packages/univerify/src/univerify/sbom_models.py` | `_archive/uniforge_ref/univerify/sbom_models.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 45 | `773f8e0f9439fbc0` |
| `packages/univerify/src/univerify/gatekeeper.py` | `_archive/uniforge_ref/univerify/gatekeeper.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 291 | `854c23d76dece5a8` |
| `packages/univerify/src/univerify/assurance_gate.py` | `_archive/uniforge_ref/univerify/assurance_gate.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 175 | `d13762532ff65d55` |
| `packages/univerify/src/univerify/invariants.py` | `_archive/uniforge_ref/univerify/invariants.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 128 | `0c939b88b9455627` |
| `packages/uniskill/src/uniskill/learning_telemetry.py` | `_archive/uniforge_ref/uniskill/learning_telemetry.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 320 | `30116f42c08a4456` |
| `packages/uniskill/src/uniskill/learning_models.py` | `_archive/uniforge_ref/uniskill/learning_models.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 352 | `83befa394f43997d` |
| `packages/uniskill/src/uniskill/learning_lifecycle.py` | `_archive/uniforge_ref/uniskill/learning_lifecycle.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 368 | `6134c81a1040bce5` |
| `packages/uniskill/src/uniskill/promotion_engine.py` | `_archive/uniforge_ref/uniskill/promotion_engine.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 228 | `0b13776415906c7e` |
| `packages/uniskill/src/uniskill/promotion_models.py` | `_archive/uniforge_ref/uniskill/promotion_models.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 260 | `534fe597f9e7df01` |
| `packages/uniskill/src/uniskill/economizer.py` | `_archive/uniforge_ref/uniskill/economizer.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 170 | `d8bc41eff5be6013` |
| `packages/uniskill/src/uniskill/evaluator.py` | `_archive/uniforge_ref/uniskill/evaluator.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 188 | `89daaabc6181253b` |
| `packages/uniskill/src/uniskill/invariants.py` | `_archive/uniforge_ref/uniskill/invariants.py` | MIT (`pyproject.toml`; no standalone LICENSE) | 185 | `cb70b87777cfea9f` |
| `packages/unigov/src/unigov/uf3_contracts.py` | `_archive/uniforge_ref/unigov_subset/uf3_contracts.py` | MIT (packages/unigov/LICENSE) | 467 | `d223b3907cc5e74b` |
| `packages/unigov/src/unigov/turn_ledger.py` | `_archive/uniforge_ref/unigov_subset/turn_ledger.py` | MIT (packages/unigov/LICENSE) | 507 | `df6543e631d95c4c` |
| `packages/unigov/src/unigov/auth_provider.py` | `_archive/uniforge_ref/unigov_subset/auth_provider.py` | MIT (packages/unigov/LICENSE) | 353 | `7aa4a4e3df6a1ea6` |
| `packages/unigov/src/unigov/credential_issuer.py` | `_archive/uniforge_ref/unigov_subset/credential_issuer.py` | MIT (packages/unigov/LICENSE) | 223 | `6012ef38f1deba31` |
| `packages/unigov/src/unigov/credential_verifier.py` | `_archive/uniforge_ref/unigov_subset/credential_verifier.py` | MIT (packages/unigov/LICENSE) | 249 | `5313d06dca3a5225` |
| `packages/unigov/src/unigov/cedar_policy.py` | `_archive/uniforge_ref/unigov_subset/cedar_policy.py` | MIT (packages/unigov/LICENSE) | 118 | `bf542d028f2504e1` |
| `src/uniforge/resume.py` | `_archive/uniforge_ref/core_utils/resume.py` | UNIFORGE_ROOT_UNDECLARED (same owner) | 381 | `966c7ba8ddc4ac1d` |
| `src/uniforge/sqlite_utils.py` | `_archive/uniforge_ref/core_utils/sqlite_utils.py` | UNIFORGE_ROOT_UNDECLARED (same owner) | 61 | `aa4e13722c250186` |
| `src/uniforge/memory_routing.py` | `_archive/uniforge_ref/core_utils/memory_routing.py` | UNIFORGE_ROOT_UNDECLARED (same owner) | 65 | `aae652f2f5403a40` |
| `src/uniforge/mcp_bridge.py` | `_archive/uniforge_ref/core_utils/mcp_bridge.py` | UNIFORGE_ROOT_UNDECLARED (same owner) | 229 | `cf8974b3026fcdf4` |
| `src/uniforge/soak_observer.py` | `_archive/uniforge_ref/core_utils/soak_observer.py` | UNIFORGE_ROOT_UNDECLARED (same owner) | 148 | `aa15eb3f39a386cb` |
| `src/uniforge/self_awareness.py` | `_archive/uniforge_ref/core_utils/self_awareness.py` | UNIFORGE_ROOT_UNDECLARED (same owner) | 485 | `bd896aac33f3a2cf` |
