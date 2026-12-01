"""Add user display name and short-lived email OTP challenges.

Revision ID: 0005_email_otp
"""
from alembic import op
import sqlalchemy as sa

revision = "0005_email_otp"
down_revision = "0004_login_attempts"
branch_labels = None
depends_on = None

def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "full_name" not in {c["name"] for c in inspector.get_columns("users")}:
        op.add_column("users", sa.Column("full_name", sa.String(length=120), nullable=True))
    if not inspector.has_table("email_verification_challenges"):
        op.create_table(
            "email_verification_challenges",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=True),
            sa.Column("email", sa.String(length=255), nullable=False),
            sa.Column("purpose", sa.String(length=20), nullable=False),
            sa.Column("code_hash", sa.String(length=64), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
    indexes = {item["name"] for item in sa.inspect(bind).get_indexes("email_verification_challenges")}
    for name, columns in (
        ("ix_email_verification_challenges_user_id", ["user_id"]),
        ("ix_email_verification_challenges_email", ["email"]),
    ):
        if name not in indexes:
            op.create_index(name, "email_verification_challenges", columns)

def downgrade():
    bind = op.get_bind()
    if sa.inspect(bind).has_table("email_verification_challenges"):
        op.drop_table("email_verification_challenges")
    if "full_name" in {c["name"] for c in sa.inspect(bind).get_columns("users")}:
        op.drop_column("users", "full_name")
