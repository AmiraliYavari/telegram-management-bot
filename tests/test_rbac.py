import os

import pytest

os.environ.setdefault("BOT_TOKEN", "123456:abcdefghijklmnopqrstuvwxyzABCDE")

import utils.database as database


@pytest.fixture
def isolated_db(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "test.sqlite3"))
    database.init_db()


def test_roles_are_scoped_to_chat(isolated_db):
    role_id = database.create_access_role(-1001, "moderator")
    database.set_role_permissions(role_id, ["moderation.warn"])
    database.assign_access_role(-1001, 42, role_id, granted_by=7)

    assert database.user_has_permission(-1001, 42, "moderation.warn") is True
    assert database.user_has_permission(-1002, 42, "moderation.warn") is False


def test_unknown_permissions_are_rejected(isolated_db):
    role_id = database.create_access_role(-1001, "custom")
    with pytest.raises(ValueError):
        database.set_role_permissions(role_id, ["system.root"])


def test_audit_event_records_outcome(isolated_db):
    database.write_audit_event(-1001, 7, "moderation.ban", "denied")
    rows = database.get_recent_audit_events(-1001)
    assert len(rows) == 1
    assert rows[0]["actor_id"] == 7
    assert rows[0]["outcome"] == "denied"


def test_audit_limit_is_bounded(isolated_db):
    for index in range(3):
        database.write_audit_event(-1001, index, "test.event", "success")
    assert len(database.get_recent_audit_events(-1001, limit=9999)) == 3


def test_audit_log_is_append_only(isolated_db):
    database.write_audit_event(-1001, 8, "test.action", "success")
    with pytest.raises(database.sqlite3.IntegrityError):
        with database._conn() as con:
            con.execute("DELETE FROM audit_events WHERE chat_id=?", (-1001,))
