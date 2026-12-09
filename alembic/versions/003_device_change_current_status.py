"""Add device_status_requests.current_status

Revision ID: 003_device_change_current_status
Revises: 002_esign_compliance
Create Date: 2026-12-09

Records the device's status *before* a status-change request was submitted,
so the full change trail is auditable (GMP / 21 CFR Part 11).  The column is
nullable to stay compatible with rows created before this migration.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "003_device_change_current_status"
down_revision: Union[str, None] = "002_esign_compliance"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "device_status_requests",
        sa.Column("current_status", sa.String(length=32), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("device_status_requests", "current_status")
