# Telegram Management Bot 2.0.0 — Architecture

## Product scope

A multi-community Telegram management platform with moderation, engagement, virtual economy, games, analytics, and an optional web control panel.

## Design principles

- Preserve existing user/group data through explicit, reversible database migrations.
- Keep Telegram handlers thin; business rules live in services.
- Isolate features as modules with explicit dependencies and lifecycle hooks.
- Enforce authorization in services, not only in command handlers.
- Make external infrastructure optional for local development and first-run setup.
- Prefer safe defaults, bounded resource use, structured logs, and observable failures.

## Target stack

- Python 3.11+
- python-telegram-bot for Telegram integration
- PostgreSQL for production persistence; SQLite adapter for local/small deployments
- SQLAlchemy 2.x + Alembic for persistence and migrations
- Redis for distributed rate limits, cache, and short-lived state; in-memory/local fallback for single-process development
- FastAPI for the optional web control panel and API
- pytest, Ruff, mypy, and GitHub Actions for quality gates
- Docker Compose for reproducible deployment

Exact dependency versions will be pinned after compatibility tests in the implementation phase.

## Logical layers

1. **Presentation** — Telegram commands/callbacks and web API routes.
2. **Application** — use cases, orchestration, permission checks, transactions.
3. **Domain** — moderation policies, XP/levels, economy ledger, achievements, game rules.
4. **Infrastructure** — Telegram API, SQL repositories, Redis, scheduler, logging.

Presentation layers must not issue raw SQL or contain domain policy.

## Feature modules

- core: lifecycle, dependency container, configuration, errors
- identity: users, groups, memberships, roles and permissions
- moderation: warnings, restrictions, anti-spam, link policy, audit events
- engagement: XP, levels, profiles, leaderboards, quests, achievements
- economy: wallets, append-only ledger, shop, inventory, transfers
- games: quiz, word guessing, polls, competitions
- analytics: activity aggregation and reports
- scheduler: scheduled moderation and recurring tasks
- dashboard: authentication, group-scoped administration, API
- plugins: allowlisted extension registry and lifecycle contract
- i18n: Persian and English localization

## Security baseline

- Secrets only through environment or secret manager; never commit .env files.
- Validate configuration at startup and fail clearly on missing production secrets.
- Least-privilege role-based access control, scoped by Telegram chat.
- Re-check authorization inside every privileged application service.
- Rate-limit commands and callbacks; use atomic Redis operations where distributed.
- Parameterized SQL through SQLAlchemy.
- HTML-escape user-controlled Telegram output and validate callback payloads.
- Economy operations use database transactions and an immutable ledger; no direct balance edits.
- Audit sensitive actions with actor, target, chat, action, timestamp, and outcome.
- Do not log bot tokens, passwords, authorization headers, or full sensitive payloads.
- Dashboard authentication uses secure sessions, CSRF protection, password hashing, and secure cookie settings.
- Plugin loading is explicit/allowlisted; no arbitrary runtime code download or eval.
- Backups, migration checks, dependency scanning, and security tests are release gates.

## Data migration

The existing SQLite schema is the legacy source. A migration inventory must map:
- warnings
- messages_log
- group_settings
- user_xp

Migration must be tested against a copy of a real legacy database. The original database is never overwritten during dry-run or migration validation. Production migration requires a backup and an explicit operator action.

## Deployment profiles

- **Lite:** SQLite, in-process scheduler/cache, Telegram bot only.
- **Standard:** PostgreSQL + Redis + Telegram bot.
- **Full:** PostgreSQL + Redis + Telegram bot + FastAPI dashboard, optionally split into worker processes.

Docker Compose is the recommended production deployment path. Windows local development remains supported without Docker.

## Delivery phases

See [ROADMAP.md](ROADMAP.md). A feature is not considered complete until it has tests, documentation, authorization checks, and migration coverage where applicable.


## Current implementation status

The target architecture above describes the intended 2.0 direction. The current branch implements the Telegram runtime against the legacy SQLite query layer. SQLAlchemy/Alembic own the dashboard service tables; the migration utility can copy legacy data to an SQLAlchemy/PostgreSQL target, but the Telegram handlers have not been migrated to dialect-aware repositories. This distinction is a release blocker, not merely a configuration choice.

The operations dashboard is read-only and uses one shared Bearer token. It does not yet implement per-user identity, per-group authorization, or moderation/configuration mutations. Redis is currently a cache backend with an in-process fallback; action quotas remain process-local. Plugin registration is allowlist-based, but no third-party plugin bundle is shipped. Game round state is in memory; only rewards and economy state survive a restart.
