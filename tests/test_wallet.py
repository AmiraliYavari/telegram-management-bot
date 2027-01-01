import os
os.environ.setdefault("BOT_TOKEN", "123456:abcdefghijklmnopqrstuvwxyzABCDE")

import pytest
import utils.database as database


@pytest.fixture
def isolated_db(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "wallet.sqlite3"))
    database.init_db()


def test_daily_reward_can_only_be_claimed_once_per_day(isolated_db):
    first = database.claim_daily_reward(-1001, 10, 100)
    second = database.claim_daily_reward(-1001, 10, 100)
    assert first is True
    assert second is False
    assert database.get_wallet_balance(-1001, 10) == 100


def test_wallet_transfer_is_atomic_and_prevents_overdraft(isolated_db):
    assert database.claim_daily_reward(-1001, 10, 100)
    assert database.transfer_coins(-1001, 10, 20, 30) is True
    assert database.get_wallet_balance(-1001, 10) == 70
    assert database.get_wallet_balance(-1001, 20) == 30
    assert database.transfer_coins(-1001, 10, 20, 1000) is False
    assert database.get_wallet_balance(-1001, 10) == 70


def test_wallet_transfer_rejects_invalid_targets_and_amounts(isolated_db):
    with pytest.raises(ValueError):
        database.transfer_coins(-1001, 10, 10, 1)
    with pytest.raises(ValueError):
        database.transfer_coins(-1001, 10, 20, 0)


def test_wallets_are_isolated_per_chat(isolated_db):
    database.claim_daily_reward(-1001, 10, 100)
    assert database.get_wallet_balance(-1002, 10) == 0


def test_wallet_amount_is_bounded(isolated_db):
    with pytest.raises(ValueError):
        database.transfer_coins(-1001, 10, 20, 1_000_000_001)
