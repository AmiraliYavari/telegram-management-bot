import sqlite3

from scripts.backup_db import create_backup
from scripts.restore_db import restore_database


def _make_db(path, value):
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE data (value TEXT NOT NULL)")
        connection.execute("INSERT INTO data (value) VALUES (?)", (value,))


def _read_db(path):
    with sqlite3.connect(path) as connection:
        return connection.execute("SELECT value FROM data").fetchone()[0]


def test_online_backup_is_consistent(tmp_path):
    source, backup = tmp_path / "source.db", tmp_path / "backup.db"
    _make_db(source, "before")
    assert create_backup(source, backup) == backup.resolve()
    assert _read_db(backup) == "before"


def test_restore_backs_up_existing_target_before_replace(tmp_path):
    source, target = tmp_path / "source.db", tmp_path / "target.db"
    _make_db(source, "new")
    _make_db(target, "old")
    previous = restore_database(source, target)
    assert previous is not None and previous.is_file()
    assert _read_db(previous) == "old"
    assert _read_db(target) == "new"
