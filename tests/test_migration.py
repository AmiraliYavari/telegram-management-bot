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


def test_postgresql_migration_widens_telegram_ids_and_large_balances():
    from sqlalchemy import BigInteger, Column, Integer, MetaData, Table
    from scripts.migrate_legacy import widen_postgresql_integer_columns

    metadata = MetaData()
    table = Table(
        "sample",
        metadata,
        Column("chat_id", Integer),
        Column("user_id", Integer),
        Column("balance", Integer),
        Column("id", Integer, primary_key=True),
    )
    widen_postgresql_integer_columns(metadata)
    assert isinstance(table.c.chat_id.type, BigInteger)
    assert isinstance(table.c.user_id.type, BigInteger)
    assert isinstance(table.c.balance.type, BigInteger)
    assert isinstance(table.c.id.type, Integer)
    assert not isinstance(table.c.id.type, BigInteger)
