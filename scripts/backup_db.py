"""Create a consistent SQLite online backup."""
from __future__ import annotations

import argparse
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


def create_backup(source_path: Path, destination: Path) -> Path:
    source_path = source_path.expanduser().resolve()
    destination = destination.expanduser().resolve()
    if not source_path.is_file():
        raise FileNotFoundError(source_path)
    if source_path == destination:
        raise ValueError("Backup destination must differ from source.")
    if destination.exists():
        raise FileExistsError(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    try:
        with sqlite3.connect(source_path) as source, sqlite3.connect(destination) as target:
            source.backup(target)
            result = target.execute("PRAGMA integrity_check").fetchone()[0]
            if result != "ok":
                raise RuntimeError(f"Backup integrity check failed: {result}")
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=os.getenv("DB_PATH", "data/bot.db"))
    parser.add_argument("--destination", default="")
    args = parser.parse_args()
    source = Path(args.source)
    if args.destination:
        destination = Path(args.destination)
    else:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        destination = source.parent / "backups" / f"{source.stem}-{stamp}{source.suffix}"
    result = create_backup(source, destination)
    print(f"Backup created: {result}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
