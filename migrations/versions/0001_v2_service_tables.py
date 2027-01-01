"""Create v2 service and dashboard tables.

Revision ID: 0001_v2_service_tables
Revises:
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_v2_service_tables"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "group_settings",
        sa.Column("chat_id", sa.BigInteger(), primary_key=True),
        sa.Column("is_open", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("filter_links", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("filter_spam", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("language", sa.String(8), nullable=False, server_default="fa"),
        sa.Column("welcome_message", sa.Text(), nullable=True),
    )
    op.create_table(
        "audit_events",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("chat_id", sa.BigInteger(), nullable=False),
        sa.Column("actor_id", sa.BigInteger(), nullable=False),
        sa.Column("action", sa.String(80), nullable=False),
        sa.Column("outcome", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_audit_events_chat_id", "audit_events", ["chat_id"])
    op.create_table(
        "user_xp",
        sa.Column("chat_id", sa.BigInteger(), primary_key=True),
        sa.Column("user_id", sa.BigInteger(), primary_key=True),
        sa.Column("xp", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("level", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_xp_at", sa.DateTime(), nullable=True),
    )
    op.create_table(
        "wallets",
        sa.Column("chat_id", sa.BigInteger(), primary_key=True),
        sa.Column("user_id", sa.BigInteger(), primary_key=True),
        sa.Column("balance", sa.BigInteger(), nullable=False, server_default="0"),
    )
    op.create_table(
        "dashboard_groups",
        sa.Column("chat_id", sa.BigInteger(), primary_key=True),
        sa.Column("title", sa.String(255), nullable=False, server_default=""),
        sa.Column("language", sa.String(8), nullable=False, server_default="fa"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "dashboard_api_sessions",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("subject", sa.String(128), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_dashboard_sessions_expiry", "dashboard_api_sessions", ["expires_at"])


def downgrade() -> None:
    op.drop_index("ix_dashboard_sessions_expiry", table_name="dashboard_api_sessions")
    op.drop_table("dashboard_api_sessions")
    op.drop_table("dashboard_groups")
    op.drop_table("wallets")
    op.drop_table("user_xp")
    op.drop_index("ix_audit_events_chat_id", table_name="audit_events")
    op.drop_table("audit_events")
    op.drop_table("group_settings")
