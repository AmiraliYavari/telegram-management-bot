# Testing Guide

## Local checks

Create and activate a virtual environment, then install the runtime and development requirements:

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
```

Configure a dummy token for unit tests; never use a production token in automated tests:

```bash
# Windows PowerShell
$env:BOT_TOKEN = "123456:abcdefghijklmnopqrstuvwxyzABCDE"
# Linux/macOS
export BOT_TOKEN="123456:abcdefghijklmnopqrstuvwxyzABCDE"
```

Run the same checks as CI:

```bash
ruff check --isolated --select E4,E7,E9,F .
python -m compileall -q .
$env:DATABASE_URL = "sqlite:///./.ci-migrations.db"  # PowerShell
alembic upgrade head
python -m pytest -q
```

CI runs Python 3.11 and 3.12. It exercises SQLite schema creation, RBAC chat scoping, rate limiting, economy ledger behavior, shop/quest/game reward persistence, dashboard auth, SQLite migration/backup/restore, and PostgreSQL identifier-width mapping.

## Not covered by automated CI

- Live Telegram API permissions and group behavior.
- A real PostgreSQL server, transaction isolation, and production-size migration rehearsal.
- Redis failover across multiple bot workers.
- Docker deployment and restore rehearsal on the operator's host.
- Security review of a deployed reverse proxy and secrets management.
