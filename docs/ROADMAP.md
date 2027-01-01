# Version 2.0.0 Roadmap

## Release objective

Deliver a secure, modular, multi-group Telegram community platform with a Telegram interface, optional web dashboard, and pluggable infrastructure profiles.

## Phase 0 — Foundation

- [x] Create an isolated v2 development branch.
- [x] Document architecture, security baseline, and release plan.
- [x] Add and run GitHub Actions CI for Python 3.11/3.12, Ruff, compileall, Alembic SQLite migration, and pytest.
- [x] Establish validated environment configuration and best-effort secret redaction in logs.
- [ ] Add application lifecycle and dependency wiring.

## Phase 1 — Reliability and security

- [x] Integrate Telegram timeout/admin-cache fixes from the base reliability branch.
- [x] Centralize authorization and permission scopes (Telegram-admin checks fail closed).
- [x] Add process-local action quotas and Telegram API rate limiting (distributed Redis limits and callback-specific policies remain pending).
- [x] Add SQLite-backed audit events and safe permission-denial handling (action-result auditing remains to do).
- [x] Add dashboard database health endpoint and rely on PTB polling lifecycle for signal-driven shutdown (a separate bot liveness endpoint remains pending).
- [x] Add tests for chat-scope privilege boundaries, unknown permissions, rate limits, logging, wallet abuse cases, and migration safety.

## Phase 2 — Data and module architecture

- [ ] Introduce repositories and service boundaries.
- [x] Add SQLAlchemy table metadata and Alembic migrations for dashboard/service-owned tables.
- [ ] Support PostgreSQL production and SQLite Lite mode.
- [x] Add Redis cache adapter with bounded memory fallback; action limits remain process-local.
- [x] Add dry-run-first SQLite-to-SQLAlchemy migration CLI with online backup, transactional copy, empty-target checks, and PostgreSQL sequence repair.

## Phase 3 — Community management

- [ ] Moderation policies: warnings, mute, ban, unban, anti-spam, anti-flood, link/domain rules.
- [ ] Configurable welcome/goodbye messages and group settings.
- [ ] Scheduled open/close and moderation actions.
- [x] Add group-scoped custom roles, permission assignment, role commands, and audit history (SQLite implementation).
- [ ] Multi-language Persian/English interface.

## Phase 4 — Engagement and fun

- [x] Preserve and integrate XP, levels, ranks, and leaderboards (profiles remain pending).
- [x] Add a daily 20-message quest and four persistent activity/level achievements (weekly quest editor remains pending).
- [x] Add SQLite wallets, UTC daily reward claims, atomic peer transfers, bounded amounts, and append-only ledger triggers.
- [x] Add a small cosmetic shop, persistent inventory, atomic purchases, and idempotent game/quest rewards.
- [x] Add quiz and word-guessing rounds (polls and tournaments remain pending).
- [ ] Anti-farming rules and configurable reward limits.

## Phase 5 — Web control panel

- [x] Add FastAPI read-only operations dashboard, Bearer token authentication, health endpoint, and response security headers.
- [ ] Group-scoped dashboard access and role enforcement.
- [ ] Moderation, configuration, analytics, and economy views.
- [ ] CSRF protection, secure cookies, session expiry, and audit events.

## Phase 6 — Plugin system and operations

- [x] Add explicit allowlist-based plugin registry and setup/shutdown lifecycle.
- [x] Validate plugin permission declarations and reject non-allowlisted plugins.
- [x] Add a non-root runtime Dockerfile and Docker Compose bot/dashboard profile.
- [x] Add SQLite online backup/guarded restore scripts; operator runbook is documented.
- [x] Add basic dashboard metrics, database health endpoint, and best-effort secret redaction (production telemetry/alerts remain pending).

## Phase 7 — Release candidate and 2.0.0

- [x] Add automated SQLite, dashboard, migration, backup/restore, RBAC, rate-limit, and economy tests; live PostgreSQL and Telegram acceptance coverage remains pending.
- [ ] Dependency and static security checks.
- [ ] Manual Telegram group acceptance tests.
- [ ] Documentation, installation guide, and upgrade guide.
- [ ] Changelog, version tag, and GitHub release.

## Release policy

A roadmap item is not marked complete merely because code exists. It must be tested, documented, permission-checked, and reviewed. No production migration or release tag is created until the release gates pass.


## Explicit production blockers

The branch is a tested development build, not a production 2.0.0 release. The remaining work that requires a larger integration or live environment is:

- Replace the SQLite-specific legacy query layer with dialect-aware repositories/services before operating the bot on PostgreSQL.
- Add distributed Redis-backed action quotas and persist active game sessions for multi-worker deployments.
- Add per-user dashboard authentication, group-scoped dashboard permissions, and controlled write operations.
- Finish bilingual coverage for the newer commands, more game modes, weekly quests, anti-farming policy, and metrics/alerts.
- Run real Telegram group acceptance tests, a PostgreSQL migration rehearsal, and a restore drill using a copy of production data.
- Complete dependency vulnerability scanning and a reviewed release/tag process.

Do not enable PostgreSQL for the legacy Telegram handlers by setting DATABASE_URL alone. The current data-copy tool is not a runtime backend switch.
