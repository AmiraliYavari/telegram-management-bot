import sqlite3
import sys

from scripts import migrate_legacy


def test_legacy_migration_copies_rows_and_creates_backup(tmp_path, monkeypatch):
    source = tmp_path / "legacy.sqlite3"
    target = tmp_path / "target.sqlite3"
    with sqlite3.connect(source) as connection:
        connection.execute("CREATE TABLE sample (id INTEGER PRIMARY KEY AUTOINCREMENT, value TEXT NOT NULL)")
        connection.execute("INSERT INTO sample (value) VALUES ('kept')")
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "migrate_legacy",
            "--source", str(source),
            "--target", f"sqlite:///{target.as_posix()}",
            "--apply",
            "--yes",
        ],
    )
    assert migrate_legacy.main() == 0
    with sqlite3.connect(target) as connection:
        assert connection.execute("SELECT value FROM sample").fetchone()[0] == "kept"
    assert list(tmp_path.glob("legacy.backup-*.sqlite3"))
