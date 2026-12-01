"""Persist failed login attempts for throttling.

Revision ID: 0004_login_attempts
"""
from alembic import op
import sqlalchemy as sa

revision = "0004_login_attempts"
down_revision = "0003_refresh_sessions"
branch_labels = None
depends_on = None

def upgrade():
    bind = op.get_bind()
    if not sa.inspect(bind).has_table("login_attempts"):
        op.create_table(
            "login_attempts",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("email", sa.String(length=255), nullable=False),
            sa.Column("client_ip", sa.String(length=64), nullable=False),
            sa.Column("succeeded", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("attempted_at", sa.DateTime(timezone=True), nullable=False),
        )
    inspector = sa.inspect(bind)
    existing_indexes = {item["name"] for item in inspector.get_indexes("login_attempts")}
    for name, columns in (
        ("ix_login_attempts_email", ["email"]),
        ("ix_login_attempts_client_ip", ["client_ip"]),
        ("ix_login_attempts_attempted_at", ["attempted_at"]),
    ):
        if name not in existing_indexes:
            op.create_index(name, "login_attempts", columns)

def downgrade():
    if sa.inspect(op.get_bind()).has_table("login_attempts"):
        op.drop_table("login_attempts")
