"""Restore a SQLite backup. The bot must be stopped before applying a restore."""
from __future__ import annotations

import argparse
import os
import sqlite3
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from scripts.backup_db import create_backup


def _validate_database(path: Path) -> None:
    with sqlite3.connect(path) as connection:
        result = connection.execute("PRAGMA integrity_check").fetchone()[0]
    if result != "ok":
        raise RuntimeError(f"SQLite integrity check failed: {result}")


def restore_database(source: Path, target: Path) -> Path | None:
    source, target = source.expanduser().resolve(), target.expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    if source == target:
        raise ValueError("Restore source and target must differ.")
    target.parent.mkdir(parents=True, exist_ok=True)
    _validate_database(source)

    backup = None
    if target.is_file():
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup = target.with_name(f"{target.stem}.pre-restore-{stamp}{target.suffix}")
        create_backup(target, backup)

    fd, temp_name = tempfile.mkstemp(prefix=f".{target.name}.restore-", suffix=".tmp", dir=target.parent)
    os.close(fd)
    temporary = Path(temp_name)
    try:
        with sqlite3.connect(source) as source_connection, sqlite3.connect(temporary) as temp_connection:
            source_connection.backup(temp_connection)
            result = temp_connection.execute("PRAGMA integrity_check").fetchone()[0]
            if result != "ok":
                raise RuntimeError(f"Restored temporary database failed integrity check: {result}")
        # Stale WAL files must not be replayed against the replacement database.
        Path(str(target) + "-wal").unlink(missing_ok=True)
        Path(str(target) + "-shm").unlink(missing_ok=True)
        os.replace(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)
    return backup


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, help="SQLite backup to restore.")
    parser.add_argument("--target", default=os.getenv("DB_PATH", "data/bot.db"))
    parser.add_argument("--apply", action="store_true", help="Perform the restore.")
    parser.add_argument("--yes", action="store_true", help="Required with --apply.")
    args = parser.parse_args()
    if not args.apply or not args.yes:
        parser.error("Restore is destructive: pass both --apply and --yes after stopping the bot.")
    backup = restore_database(Path(args.source), Path(args.target))
    print(f"Restore completed. Previous database backup: {backup or 'not present'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
