# Packaging, CI/CD and Release Strategy

**Status:** Proposed delivery architecture  
**Scope:** Source repository, native Antigravity plugin package, runtime dependencies, validation, releases, and data compatibility.

## 1. Purpose

This document defines how AiForge changes move from source to a validated plugin release. It separates repository CI, plugin package validation, runtime dependency installation, host compatibility testing, and persistent-data migration. A green unit-test workflow alone does not prove the plugin installs or operates in Antigravity.

## 2. Release principles

- Reproducible builds and traceable source revisions.
- Validate the actual plugin package, not only source modules.
- Keep secrets out of source and build artifacts.
- Test supported host/runtime combinations.
- Preserve persistent user data across plugin updates.
- Publish honest compatibility and known-limitations notes.
- Use staged releases and rollback plans.
- No automatic merge or release without authorized human decision.

## 3. Repository organization

The repository should keep a clear separation among:
- Native plugin manifest and host-facing assets.
- Rules and skills.
- Application source.
- MCP adapter and domain services.
- Tests and fixtures.
- Documentation and architecture decisions.
- Build, validation, and release scripts.

Avoid duplicating canonical documentation across multiple locations. Generated artifacts should be marked as generated and reproducible from source.

## 4. Versioning

Use semantic versioning where practical:
- MAJOR: breaking plugin, tool contract, or persistent schema behavior.
- MINOR: backward-compatible capability additions.
- PATCH: compatible fixes and documentation corrections.

Track independently:
- Plugin release version.
- Application/MCP contract version.
- Database schema version.
- AF-IR schema version.
- Skill versions where independently versioned.

A plugin version does not imply a database schema version. Compatibility matrix and migration notes must identify supported combinations.

## 5. Build and dependency reproducibility

Pin direct and transitive dependencies through the selected ecosystem's lockfile. Record runtime minimum versions and platform requirements. A lockfile reproduces dependency resolution but does not install or provision the language runtime or package manager.

M0 must choose between Node/TypeScript and Python as the primary local MCP runtime based on real host prototypes. If Node is selected, define supported Node version and package installation/bundling strategy. If Python is selected, define interpreter provisioning, virtual environment creation, dependency install, and offline/restricted-network behavior. Do not leave runtime setup as an undocumented user assumption.

Avoid shipping unnecessary build tools or development dependencies in the production plugin package.

## 6. CI pipeline

Proposed pull-request pipeline:
1. Checkout exact commit.
2. Validate repository structure and required files.
3. Validate plugin manifest against documented schema/tooling.
4. Validate skill frontmatter and package paths.
5. Install pinned development dependencies.
6. Format/lint/type checks.
7. Unit and contract tests.
8. Integration tests with isolated temporary data.
9. Security/dependency checks.
10. Build/package plugin artifact.
11. Inspect package contents for secrets, local databases, caches, and excluded files.
12. Generate checksums and provenance metadata.
13. Upload CI artifacts and publish test summaries.

CI jobs should be deterministic and fail on missing required checks. External-network-dependent tests should be separated and explicitly labeled.

## 7. Host compatibility pipeline

A dedicated host smoke-test matrix must cover supported operating systems and Antigravity versions where practical:
- Plugin validation.
- Install and discovery.
- MCP process startup.
- Tool discovery and invocation.
- Skill loading.
- Persistent data path behavior.
- Restart and migration.
- Error reporting and shutdown.

Some host tests may require a controlled manual or self-hosted environment. Mark them as not run or manual when unavailable; never represent an unexecuted host test as passing.

## 8. Package contents and exclusions

Include only required runtime assets, manifest, rules, skills, documentation needed by users, and license/notice files. Exclude:
- Secrets and credentials.
- Local databases and user data.
- Logs and diagnostic bundles.
- Cache and temporary files.
- Development virtual environments and node_modules unless intentionally bundled.
- Test fixtures containing sensitive material.
- Unreviewed helper executables.

Verify `${PLUGIN_ROOT}` remains immutable at runtime and persistent state uses `${PLUGIN_DATA}`.

## 9. Supply-chain security

- Pin dependencies and review lockfile changes.
- Prefer trusted registries and verify package provenance where available.
- Scan dependencies and generated artifacts.
- Review scripts and install hooks.
- Avoid opaque install-time downloads.
- Sign release artifacts where infrastructure supports it.
- Publish checksums and source commit references.
- Protect release credentials with CI secret storage.
- Require human review for permission, dependency, or packaging changes.

A clean vulnerability scan is not proof of supply-chain security; record tool/version, scope, date, and exclusions.

## 10. Database and AF-IR migrations

Plugin updates must not silently overwrite `${PLUGIN_DATA}`. Database migrations:
- Have ordered versions and explicit preconditions.
- Run transactionally where possible.
- Preserve backups before risky migrations.
- Are tested against representative prior schemas.
- Are idempotent or safely resumable.
- Record success/failure and resulting schema version.
- Fail safely on unsupported downgrade.

AF-IR schema migrations are separate and preserve immutable historical revisions. Migration may create a new representation or derived view; it must not rewrite historical canonical bytes without an explicit archival policy.

## 11. Release channels

Suggested channels:
- **Development:** frequent internal builds, unstable.
- **Preview:** limited testing and explicit known issues.
- **Stable:** validated package with compatibility statement and rollback guidance.

Channel names and publishing infrastructure are implementation decisions. Do not advertise a channel before the process exists.

## 12. Release checklist

Before release:
- Scope and change summary approved.
- Required CI checks pass on the exact release commit.
- Plugin package validates.
- Host smoke tests completed or clearly marked unavailable.
- Security/dependency review complete.
- Data migration and backup/restore tested.
- Known defects and residual risks documented.
- Changelog, version, compatibility, and installation instructions updated.
- Artifact checksums and provenance recorded.
- Rollback or recovery procedure documented.
- Authorized human release decision recorded.

## 13. Rollback and incident response

Rollback may mean reinstalling a prior plugin package, but persistent data may already have been migrated. Therefore:
- Do not assume binary rollback reverses schema migration.
- Preserve pre-upgrade backups.
- Provide forward-fix or restore strategy.
- Record failed migration state.
- Avoid destructive automatic downgrade.
- If release integrity is questioned, stop distribution, preserve evidence, and follow incident procedure.

## 14. Documentation requirements

Each release includes:
- Installation and dependency setup.
- Supported host/runtime/platform matrix.
- Configuration and data directory behavior.
- Tool/skill inventory.
- Permissions and trust limitations.
- Upgrade/migration instructions.
- Known limitations.
- Changelog and security contact/process.
- Recovery and support guidance.

## 15. Acceptance criteria

- CI validates code and plugin package.
- Runtime setup is explicit and reproducible.
- Host compatibility is tested rather than assumed.
- Artifacts exclude secrets and user data.
- Migrations preserve data and have recovery paths.
- Release artifacts are traceable to source commits.
- Release checklist and human authorization are enforced operationally.
- No automatic merge/release occurs without explicit authority.

## 16. Current status

This is the proposed delivery strategy. CI workflows, packaging scripts, runtime provisioning, host matrix, artifact signing, and release automation must be implemented and tested before claiming release readiness.
