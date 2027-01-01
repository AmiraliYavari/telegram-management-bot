import os
os.environ.setdefault("BOT_TOKEN", "123456:abcdefghijklmnopqrstuvwxyzABCDE")

import pytest
from utils import database


@pytest.fixture
def isolated_db(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "community.sqlite3"))
    database.init_db()


def test_shop_purchase_is_atomic_and_inventory_updates(isolated_db):
    database.claim_daily_reward(-1001, 77, 500)
    success, status = database.buy_shop_item(-1001, 77, "badge_bronze", 2)
    assert success and status == "purchased"
    assert database.get_wallet_balance(-1001, 77) == 300
    inventory = database.get_inventory(-1001, 77)
    assert inventory[0]["quantity"] == 2


def test_shop_rejects_unknown_item_and_insufficient_balance(isolated_db):
    assert database.buy_shop_item(-1001, 77, "missing", 1) == (False, "not_found")
    assert database.buy_shop_item(-1001, 77, "badge_gold", 1) == (False, "insufficient_funds")


def test_daily_quest_requires_activity_and_is_once_per_day(isolated_db):
    assert database.claim_activity_quest(-1001, 77) == "incomplete"
    for _ in range(20):
        database.log_message(-1001, 77, "member", "member")
    assert database.claim_activity_quest(-1001, 77) == "claimed"
    assert database.claim_activity_quest(-1001, 77) == "already_claimed"
    assert database.get_wallet_balance(-1001, 77) == 50


def test_game_reward_is_idempotent(isolated_db):
    assert database.award_game_reward("round-1", -1001, 77, 30)
    assert not database.award_game_reward("round-1", -1001, 77, 30)
    assert database.get_wallet_balance(-1001, 77) == 30


def test_achievements_unlock_only_once(isolated_db):
    database.log_message(-1001, 77, "member", "member")
    unlocked = database.refresh_user_achievements(-1001, 77)
    assert [row["code"] for row in unlocked] == ["first_message"]
    assert database.refresh_user_achievements(-1001, 77) == []
