"""Persist one-time refresh token sessions.

Revision ID: 0003_refresh_sessions
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_refresh_sessions"
down_revision = "0003_workflow_fk"
branch_labels = None
depends_on = None

def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("refresh_sessions"):
        op.create_table(
            "refresh_sessions",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("token_hash", sa.String(length=64), nullable=False, unique=True),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("replaced_by_hash", sa.String(length=64), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
    inspector = sa.inspect(bind)
    existing_indexes = {item["name"] for item in inspector.get_indexes("refresh_sessions")}
    if "ix_refresh_sessions_user_id" not in existing_indexes:
        op.create_index("ix_refresh_sessions_user_id", "refresh_sessions", ["user_id"])
    if "ix_refresh_sessions_token_hash" not in existing_indexes:
        op.create_index("ix_refresh_sessions_token_hash", "refresh_sessions", ["token_hash"], unique=True)

def downgrade():
    if sa.inspect(op.get_bind()).has_table("refresh_sessions"):
        op.drop_table("refresh_sessions")
