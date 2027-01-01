"""Dry-run-first copy of legacy SQLite tables into a SQLAlchemy target database."""
from __future__ import annotations

import argparse
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import MetaData, create_engine, inspect, select

load_dotenv()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=os.getenv("DB_PATH", "data/bot.db"))
    parser.add_argument("--target", default=os.getenv("DATABASE_URL", ""))
    parser.add_argument("--apply", action="store_true", help="Perform the copy; default is dry-run.")
    parser.add_argument("--yes", action="store_true", help="Required together with --apply.")
    args = parser.parse_args()

    source_path = Path(args.source)
    if not source_path.is_file():
        parser.error(f"Source database does not exist: {source_path}")
    if not args.target:
        parser.error("Set DATABASE_URL or provide --target.")
    if args.apply and not args.yes:
        parser.error("--apply requires --yes after reviewing the dry-run.")
    if args.target.startswith("sqlite") and Path(args.target.removeprefix("sqlite:///")).resolve() == source_path.resolve():
        parser.error("Source and target must be different databases.")

    source = create_engine(f"sqlite:///{source_path.resolve().as_posix()}")
    target = create_engine(args.target, pool_pre_ping=True)
    metadata = MetaData()
    metadata.reflect(bind=source)
    tables = metadata.sorted_tables

    with source.connect() as source_conn:
        counts = {table.name: len(source_conn.execute(select(table)).fetchall()) for table in tables}

    print("Legacy tables discovered:")
    for name, count in counts.items():
        print(f"  {name}: {count} rows")
    if not args.apply:
        source.dispose()
        target.dispose()
        print("DRY RUN ONLY. No target tables or rows were changed.")
        return 0

    existing = set(inspect(target).get_table_names())
    conflicts = sorted(existing.intersection(table.name for table in tables))
    if conflicts:
        parser.error("Target already contains tables: " + ", ".join(conflicts))

    backup = source_path.with_name(
        source_path.stem + ".backup-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + source_path.suffix
    )
    shutil.copy2(source_path, backup)
    print(f"SQLite backup created: {backup}")

    try:
        with target.begin() as connection:
            metadata.create_all(connection)
            with source.connect() as source_conn:
                for table in tables:
                    rows = source_conn.execute(select(table)).mappings().all()
                    if rows:
                        connection.execute(table.insert(), [dict(row) for row in rows])
    except Exception:
        print("Migration failed. Target transaction was rolled back where supported.")
        raise
    finally:
        source.dispose()
        target.dispose()

    print("Copy completed. Validate row counts and application behavior before cutover.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
