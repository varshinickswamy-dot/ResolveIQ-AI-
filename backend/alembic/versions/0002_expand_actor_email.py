"""Expand persisted actor identity fields.

Revision ID: 0002_actor_email
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_actor_email"
down_revision = "0001_baseline_auth"
branch_labels = None
depends_on = None

def upgrade():
    with op.batch_alter_table("audit_events") as batch_op:
        batch_op.alter_column("actor", existing_type=sa.String(length=100),
                              type_=sa.String(length=255), existing_nullable=False)
    with op.batch_alter_table("workflows") as batch_op:
        batch_op.alter_column("approved_by", existing_type=sa.String(length=100),
                              type_=sa.String(length=255), existing_nullable=True)

def downgrade():
    with op.batch_alter_table("workflows") as batch_op:
        batch_op.alter_column("approved_by", existing_type=sa.String(length=255),
                              type_=sa.String(length=100), existing_nullable=True)
    with op.batch_alter_table("audit_events") as batch_op:
        batch_op.alter_column("actor", existing_type=sa.String(length=255),
                              type_=sa.String(length=100), existing_nullable=False)
