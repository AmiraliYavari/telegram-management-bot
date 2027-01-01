"""SQLAlchemy persistence adapter for dashboard and v2 services.

Legacy Telegram handlers still use the SQLite compatibility layer in
utils.database. DATABASE_URL selects the SQLAlchemy service database; it does
not silently redirect legacy sqlite3 queries.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import MetaData, Table, Column, BigInteger, Integer, String, DateTime, Text, create_engine, text, func, Index
from sqlalchemy.engine import Engine

load_dotenv()
metadata = MetaData()

group_settings = Table(
    "group_settings", metadata,
    Column("chat_id", BigInteger, primary_key=True),
    Column("is_open", Integer, nullable=False, server_default="1"),
    Column("filter_links", Integer, nullable=False, server_default="1"),
    Column("filter_spam", Integer, nullable=False, server_default="1"),
    Column("language", String(8), nullable=False, server_default="fa"),
    Column("welcome_message", Text, nullable=True),
)
audit_events = Table(
    "audit_events", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("chat_id", BigInteger, nullable=False, index=True),
    Column("actor_id", BigInteger, nullable=False),
    Column("action", String(80), nullable=False),
    Column("outcome", String(20), nullable=False),
    Column("created_at", DateTime, nullable=True),
)
user_xp = Table(
    "user_xp", metadata,
    Column("chat_id", BigInteger, primary_key=True),
    Column("user_id", BigInteger, primary_key=True),
    Column("xp", Integer, nullable=False, server_default="0"),
    Column("level", Integer, nullable=False, server_default="0"),
    Column("last_xp_at", DateTime, nullable=True),
)
wallets = Table(
    "wallets", metadata,
    Column("chat_id", BigInteger, primary_key=True),
    Column("user_id", BigInteger, primary_key=True),
    Column("balance", BigInteger, nullable=False, server_default="0"),
)



dashboard_groups = Table(
    "dashboard_groups", metadata,
    Column("chat_id", BigInteger, primary_key=True),
    Column("title", String(255), nullable=False, server_default=""),
    Column("language", String(8), nullable=False, server_default="fa"),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
)
dashboard_api_sessions = Table(
    "dashboard_api_sessions", metadata,
    Column("id", String(64), primary_key=True),
    Column("subject", String(128), nullable=False),
    Column("expires_at", DateTime(timezone=True), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
)
Index("ix_dashboard_sessions_expiry", dashboard_api_sessions.c.expires_at)

def build_database_url() -> str:
    explicit = os.getenv("DATABASE_URL", "").strip()
    if explicit:
        return explicit
    db_path = os.getenv("DB_PATH", "data/bot.db").strip() or "data/bot.db"
    if db_path == ":memory:":
        return "sqlite://"
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{Path(db_path).resolve().as_posix()}"


def make_engine(url: str | None = None) -> Engine:
    database_url = url or build_database_url()
    kwargs: dict = {"pool_pre_ping": True}
    if database_url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    return create_engine(database_url, **kwargs)


engine = make_engine()


def ensure_schema(target: Engine = engine) -> None:
    """Create missing service tables. Schema evolution belongs in Alembic."""
    metadata.create_all(target)


def ping(target: Engine = engine) -> bool:
    with target.connect() as connection:
        connection.execute(text("SELECT 1"))
    return True
