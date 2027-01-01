# Version 2.0.0 Roadmap

## Release objective

Deliver a secure, modular, multi-group Telegram community platform with a Telegram interface, optional web dashboard, and pluggable infrastructure profiles.

## Phase 0 — Foundation

- [x] Create an isolated v2 development branch.
- [x] Document architecture, security baseline, and release plan.
- [x] Add a GitHub Actions CI workflow for Python 3.11/3.12, Ruff, and pytest (execution still pending).
- [x] Establish validated environment configuration and best-effort secret redaction in logs.
- [ ] Add application lifecycle and dependency wiring.

## Phase 1 — Reliability and security

- [ ] Integrate the pending Telegram timeout/admin-cache fixes.
- [x] Centralize authorization and permission scopes (Telegram-admin checks fail closed).
- [x] Add process-local action quotas and Telegram API rate limiting (distributed Redis limits and callback-specific policies remain pending).
- [x] Add SQLite-backed audit events and safe permission-denial handling (action-result auditing remains to do).
- [ ] Add health checks and graceful shutdown.
- [ ] Add security tests for privilege escalation and malformed input.

## Phase 2 — Data and module architecture

- [ ] Introduce repositories and service boundaries.
- [ ] Add SQLAlchemy models and Alembic migrations.
- [ ] Support PostgreSQL production and SQLite Lite mode.
- [ ] Add Redis cache/rate-limit adapters with local fallback.
- [ ] Migrate legacy SQLite data with dry-run and backup support.

## Phase 3 — Community management

- [ ] Moderation policies: warnings, mute, ban, unban, anti-spam, anti-flood, link/domain rules.
- [ ] Configurable welcome/goodbye messages and group settings.
- [ ] Scheduled open/close and moderation actions.
- [x] Add group-scoped custom roles, permission assignment, role commands, and audit history (SQLite implementation).
- [ ] Multi-language Persian/English interface.

## Phase 4 — Engagement and fun

- [x] Preserve and integrate XP, levels, ranks, and leaderboards (profiles remain pending).
- [ ] Daily/weekly quests and achievements.
- [x] Add SQLite wallets, UTC daily reward claims, atomic peer transfers, bounded amounts, and append-only ledger triggers (shop/inventory remain pending).
- [ ] Shop, inventory, rewards, and safe peer transfers.
- [ ] Mini-games: quiz, word guessing, trivia, polls, competitions.
- [ ] Anti-farming rules and configurable reward limits.

## Phase 5 — Web control panel

- [ ] FastAPI backend and secure authentication.
- [ ] Group-scoped dashboard access and role enforcement.
- [ ] Moderation, configuration, analytics, and economy views.
- [ ] CSRF protection, secure cookies, session expiry, and audit events.

## Phase 6 — Plugin system and operations

- [ ] Explicit plugin registry and lifecycle contract.
- [ ] Plugin permission declarations and configuration validation.
- [ ] Dockerfiles and Docker Compose profiles.
- [ ] Backup/restore and operational runbooks.
- [ ] Metrics, health endpoints, and log redaction.

## Phase 7 — Release candidate and 2.0.0

- [ ] Full automated test suite and migration tests.
- [ ] Dependency and static security checks.
- [ ] Manual Telegram group acceptance tests.
- [ ] Documentation, installation guide, and upgrade guide.
- [ ] Changelog, version tag, and GitHub release.

## Release policy

A roadmap item is not marked complete merely because code exists. It must be tested, documented, permission-checked, and reviewed. No production migration or release tag is created until the release gates pass.
