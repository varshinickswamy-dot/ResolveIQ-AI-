"""Ensure workflow incident references are enforced.

Revision ID: 0003_workflow_fk
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_workflow_fk"
down_revision = "0002_actor_email"
branch_labels = None
depends_on = None

CONSTRAINT_NAME = "fk_workflows_incident_id_incidents"

def upgrade():
    inspector = sa.inspect(op.get_bind())
    existing = inspector.get_foreign_keys("workflows")
    has_incident_fk = any(
        item.get("constrained_columns") == ["incident_id"]
        and item.get("referred_table") == "incidents"
        for item in existing
    )
    if not has_incident_fk:
        with op.batch_alter_table("workflows") as batch_op:
            batch_op.create_foreign_key(
                CONSTRAINT_NAME, "incidents", ["incident_id"], ["id"]
            )

def downgrade():
    inspector = sa.inspect(op.get_bind())
    existing = inspector.get_foreign_keys("workflows")
    if any(item.get("name") == CONSTRAINT_NAME for item in existing):
        with op.batch_alter_table("workflows") as batch_op:
            batch_op.drop_constraint(CONSTRAINT_NAME, type_="foreignkey")
