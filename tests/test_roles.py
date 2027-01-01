import os

os.environ.setdefault("BOT_TOKEN", "123456:abcdefghijklmnopqrstuvwxyzABCDE")

import pytest
import utils.database as database


@pytest.fixture
def isolated_db(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "roles.sqlite3"))
    database.init_db()


def test_role_grant_cannot_cross_chat_boundary(isolated_db):
    role_id = database.create_access_role(-1001, "helper")
    database.assign_access_role(-1002, 77, role_id, granted_by=1)
    assert database.user_has_permission(-1001, 77, "moderation.warn") is False
    assert database.user_has_permission(-1002, 77, "moderation.warn") is False


def test_role_permissions_are_scoped_and_readable(isolated_db):
    role_id = database.create_access_role(-1001, "moderator")
    database.set_role_permissions(role_id, ["moderation.warn", "group.stats"])
    assert database.get_role_permissions(-1001, "moderator") == ["group.stats", "moderation.warn"]
    assert database.get_role_permissions(-1002, "moderator") == []


def test_role_list_is_chat_scoped(isolated_db):
    database.create_access_role(-1001, "one")
    database.create_access_role(-1002, "two")
    assert [r["name"] for r in database.list_access_roles(-1001)] == ["one"]


def test_role_assignment_and_revoke(isolated_db):
    role_id = database.create_access_role(-1001, "helper")
    database.set_role_permissions(role_id, ["moderation.warn"])
    database.assign_access_role(-1001, 77, role_id, granted_by=1)
    assert database.user_has_permission(-1001, 77, "moderation.warn")
    database.revoke_access_role(-1001, 77, role_id)
    assert not database.user_has_permission(-1001, 77, "moderation.warn")
