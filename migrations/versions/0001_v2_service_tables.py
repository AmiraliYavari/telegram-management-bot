"""Create dashboard-owned service tables only.

The legacy Telegram bot owns group_settings, audit_events, user_xp and
wallets through utils.database.init_db(). Do not duplicate those tables here.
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
