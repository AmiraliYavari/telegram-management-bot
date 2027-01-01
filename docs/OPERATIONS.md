# Operations Runbook

## Secrets

- Keep `.env` out of Git. Rotate any Telegram token that has ever been pasted into logs, issues, or public messages.
- Generate `DASHBOARD_API_TOKEN` with `python -c "import secrets; print(secrets.token_urlsafe(48))"`.
- Put the dashboard behind HTTPS before exposing it outside localhost.
- The dashboard API is read-only; its Bearer token is still a privileged secret.

## Lite deployment

1. Copy `.env.example` to `.env`.
2. Configure `BOT_TOKEN` and a long random `DASHBOARD_API_TOKEN`.
3. The dashboard container runs `alembic upgrade head` before starting the ASGI app.
4. Run `docker compose up -d --build`.
5. The dashboard listens on `127.0.0.1:8000`. Use an HTTPS reverse proxy for remote access.
6. Check `GET /health` and inspect container logs.

## SQLite backup and restore

Create a consistent online backup:

```bash
python -m scripts.backup_db --source data/bot.db
```

Stop the bot before restoring. Restore requires explicit destructive flags and creates a pre-restore backup when the target exists:

```bash
python -m scripts.restore_db --source data/backups/bot-YYYYMMDDTHHMMSSZ.db --target data/bot.db --apply --yes
```

Verify the bot with the restored copy before returning it to service.

## PostgreSQL migration tooling

The legacy Telegram handlers currently execute SQLite-specific SQL through `utils.database`. SQLAlchemy/Alembic and the dashboard's service schema are available, and the migration utility can copy the legacy SQLite schema and rows to an empty SQLAlchemy target. This is not an automatic bot backend cutover.

1. Provision an empty PostgreSQL database and set `DATABASE_URL`.
2. Run `alembic upgrade head`.
3. Run the legacy migration in dry-run mode and inspect every table count.
4. Stop the bot, create an independent backup, then run the migration with `--apply --yes`.
5. Compare source and target row counts, test constraints/permissions/economy transactions, and only then plan a separately reviewed handler-backend cutover.

Do not point the legacy bot at PostgreSQL: it is still SQLite-only. Keep `DB_PATH` as the active bot database until a complete dialect-aware repository implementation is merged and validated.

## Game behavior

Quiz and word-game rounds are process-local and expire. A bot restart clears active rounds; wallet rewards are persisted and idempotent. The daily quest is based on 20 logged messages in the previous 24 hours and can be claimed once per UTC date.
