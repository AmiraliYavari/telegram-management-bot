from sqlalchemy import inspect, text

from core.persistence import ensure_schema, make_engine, ping


def test_sqlalchemy_schema_can_be_created_in_sqlite(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path / 'v2.sqlite3'}")
    ensure_schema(engine)
    assert ping(engine)
    names = set(inspect(engine).get_table_names())
    assert {"group_settings", "audit_events", "user_xp", "wallets"} <= names
    engine.dispose()


def test_sqlalchemy_queries_are_parameterized(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path / 'query.sqlite3'}")
    ensure_schema(engine)
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO group_settings (chat_id, language) VALUES (:chat, :lang)"), {"chat": -1001, "lang": "fa"})
        row = conn.execute(text("SELECT language FROM group_settings WHERE chat_id=:chat"), {"chat": -1001}).scalar_one()
    assert row == "fa"
    engine.dispose()
