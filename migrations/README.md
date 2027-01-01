# Database migrations

Set DATABASE_URL to the target SQLAlchemy URL before running Alembic.

    alembic upgrade head
    alembic current
    alembic downgrade -1

The initial migration creates v2 service-owned tables. It intentionally does not
rewrite legacy bot tables. Use scripts/migrate_legacy.py to inspect/copy the
legacy SQLite schema to a separate target first; take an independent backup
and validate the migrated database before switching any production process.
