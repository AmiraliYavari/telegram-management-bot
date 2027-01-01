"""Dry-run-first, transactional copy of legacy SQLite tables to SQLAlchemy targets."""
from __future__ import annotations

import argparse
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import BigInteger, Integer, MetaData, create_engine, func, select, text
from sqlalchemy.engine import make_url

load_dotenv()

_ID_COLUMNS = {"chat_id", "user_id", "actor_id", "target_user_id", "granted_by"}
_LARGE_VALUE_COLUMNS = {"balance", "amount", "total_price", "reward", "xp", "price"}


def widen_postgresql_integer_columns(metadata: MetaData) -> None:
    """Promote Telegram IDs and accumulated values to PostgreSQL BIGINT."""
    for table in metadata.tables.values():
        for column in table.columns:
            should_widen = column.name in _ID_COLUMNS | _LARGE_VALUE_COLUMNS
            if should_widen and isinstance(column.type, Integer) and not isinstance(column.type, BigInteger):
                column.type = BigInteger()


def _backup_sqlite(source_path: Path) -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup_path = source_path.with_name(f"{source_path.stem}.backup-{stamp}{source_path.suffix}")
    with sqlite3.connect(source_path) as source, sqlite3.connect(backup_path) as backup:
        source.backup(backup)
        result = backup.execute("PRAGMA integrity_check").fetchone()[0]
        if result != "ok":
            backup_path.unlink(missing_ok=True)
            raise RuntimeError(f"SQLite backup integrity check failed: {result}")
    return backup_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=os.getenv("DB_PATH", "data/bot.db"))
    parser.add_argument("--target", default=os.getenv("DATABASE_URL", ""))
    parser.add_argument("--apply", action="store_true", help="Perform the copy; default is dry-run.")
    parser.add_argument("--yes", action="store_true", help="Required together with --apply.")
    args = parser.parse_args()

    source_path = Path(args.source).expanduser().resolve()
    if not source_path.is_file():
        parser.error(f"Source database does not exist: {source_path}")
    if not args.target:
        parser.error("Set DATABASE_URL or provide --target.")
    if args.apply and not args.yes:
        parser.error("--apply requires --yes after reviewing the dry-run.")

    target_url = make_url(args.target)
    if target_url.get_backend_name() == "sqlite":
        target_path = Path(target_url.database or "").expanduser().resolve()
        if target_path == source_path:
            parser.error("Source and target must be different databases.")

    source = create_engine(f"sqlite:///{source_path.as_posix()}")
    target = create_engine(args.target, pool_pre_ping=True)
    source_metadata = MetaData()
    source_metadata.reflect(bind=source)
    source_tables = source_metadata.sorted_tables

    try:
        with source.connect() as connection:
            counts = {
                table.name: int(connection.execute(
                    select(func.count()).select_from(table)
                ).scalar_one())
                for table in source_tables
            }

        print("Legacy tables discovered:")
        for name, count in counts.items():
            print(f"  {name}: {count} rows")
        if not args.apply:
            print("DRY RUN ONLY. No target tables or rows were changed.")
            return 0

        backup = _backup_sqlite(source_path)
        print(f"Consistent SQLite backup created: {backup}")

        target_metadata = MetaData()
        target_metadata.reflect(bind=target)
        existing_names = set(target_metadata.tables)
        for source_table in source_tables:
            if source_table.name not in existing_names:
                source_table.to_metadata(target_metadata)
        if target.dialect.name == "postgresql":
            widen_postgresql_integer_columns(target_metadata)

        with target.begin() as target_connection, source.connect() as source_connection:
            target_metadata.create_all(target_connection)

            for source_table in source_tables:
                target_table = target_metadata.tables[source_table.name]
                source_columns = set(source_table.c.keys())
                target_columns = set(target_table.c.keys())
                missing = sorted(source_columns - target_columns)
                if missing:
                    raise RuntimeError(
                        f"Target table {source_table.name} is missing columns: {', '.join(missing)}"
                    )

                target_count = int(target_connection.execute(
                    select(func.count()).select_from(target_table)
                ).scalar_one())
                if target_count:
                    raise RuntimeError(
                        f"Target table {source_table.name} is not empty; refusing to mix datasets."
                    )

                result = source_connection.execute(select(source_table))
                while rows := result.mappings().fetchmany(500):
                    payload = [
                        {column: row[column] for column in source_columns}
                        for row in rows
                    ]
                    target_connection.execute(target_table.insert(), payload)

            if target.dialect.name == "postgresql":
                for table in source_tables:
                    target_table = target_metadata.tables[table.name]
                    for column in target_table.primary_key.columns:
                        sequence = target_connection.execute(
                            text("SELECT pg_get_serial_sequence(:table_name, :column_name)"),
                            {"table_name": table.name, "column_name": column.name},
                        ).scalar_one_or_none()
                        if sequence:
                            maximum = target_connection.execute(
                                select(func.max(target_table.c[column.name]))
                            ).scalar_one_or_none()
                            if maximum is not None:
                                target_connection.execute(
                                    text("SELECT setval(CAST(:sequence AS regclass), :value, true)"),
                                    {"sequence": sequence, "value": maximum},
                                )

        print("Copy completed. Compare table row counts and run application acceptance tests before cutover.")
        return 0
    finally:
        source.dispose()
        target.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
