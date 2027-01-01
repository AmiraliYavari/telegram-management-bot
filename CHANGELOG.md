# Changelog

## Unreleased — 2.0.0 development

### Added
- Validated configuration, best-effort secret redaction, and centralized chat-scoped RBAC.
- Role administration commands and append-only SQLite audit history.
- Telegram API throttling and process-local action quotas.
- Wallet, daily reward, peer transfer, cosmetic shop, inventory, daily activity quest, and achievements.
- Quiz and word-guessing mini-games with expiring in-memory rounds and idempotent persisted rewards.
- FastAPI read-only operations dashboard with Bearer-token authentication, security headers, and Redis/memory summary cache.
- SQLAlchemy service metadata, Alembic migrations, dry-run-first legacy SQLite migration tooling, backup and guarded restore commands.
- Allowlist-based plugin registry and Docker deployment files.
- Python 3.11/3.12 CI checks.

### Known limitations before a production 2.0.0 release
- Legacy Telegram command handlers still use SQLite-specific queries. PostgreSQL migration is a controlled data-copy tool, not a completed production backend cutover.
- Dashboard access is a single shared Bearer token and the dashboard is read-only; per-user Telegram OAuth, group-scoped dashboard RBAC, and write actions are not implemented.
- Redis is used by the dashboard cache when configured; command rate limits remain process-local.
- Active mini-game state is in memory and is cleared on process restart.
- Game types are limited to quiz and word guessing; polls, tournaments, weekly quest editor, and cosmetic item effects remain future work.
- Live Telegram acceptance testing, production backup/restore rehearsal, and release approval are still required.
