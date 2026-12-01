"""Bootstrap current ResolveIQ schema and add identity support.

Revision ID: 0001_baseline_auth
"""
from alembic import op
from app.database import Base
from app import models  # noqa: F401

revision = "0001_baseline_auth"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    # Idempotently adopts databases created by the original create_all startup.
    Base.metadata.create_all(bind=op.get_bind(), checkfirst=True)

def downgrade():
    Base.metadata.drop_all(bind=op.get_bind(), checkfirst=True)
