"""Add e-signature compliance tables

Revision ID: 002_esign_compliance
Revises: 001_initial
Create Date: 2026-12-09

Adds:
- esign_lockouts: failed-attempt tracking / 5-minute lockout for signature
  password verification (21 CFR Part 11).
- document_versions: immutable version history for documents.
- adds document.current_version_id pointer column to documents.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "002_esign_compliance"
down_revision: Union[str, None] = "001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "esign_lockouts",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("username", sa.String(128), nullable=False, unique=True),
        sa.Column("failed_attempts", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("locked_until", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.current_timestamp(), nullable=True),
    )
    op.create_index("ix_esign_lockouts_id", "esign_lockouts", ["id"])
    op.create_index("ix_esign_lockouts_username", "esign_lockouts", ["username"], unique=True)

    op.create_table(
        "document_versions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("document_id", sa.Integer(), nullable=False),
        sa.Column("version", sa.String(50), nullable=False),
        sa.Column("file_path", sa.String(500), nullable=False),
        sa.Column("doc_name", sa.String(255), nullable=False),
        sa.Column("remarks", sa.Text(), nullable=True),
        sa.Column("uploaded_by", sa.String(128), nullable=False),
        sa.Column("upload_time", sa.DateTime(), server_default=sa.func.current_timestamp(), nullable=True),
        sa.Column("change_reason", sa.String(1000), nullable=True),
        sa.Column("is_current", sa.Boolean(), server_default=sa.text("1"), nullable=True),
    )
    op.create_index("ix_document_versions_id", "document_versions", ["id"])
    op.create_index("ix_document_versions_doc", "document_versions", ["document_id"])

    op.add_column("documents", sa.Column("current_version_id", sa.Integer(), nullable=True))
    op.add_column("documents", sa.Column("change_reason", sa.String(1000), nullable=True))


def downgrade() -> None:
    op.drop_column("documents", "change_reason")
    op.drop_column("documents", "current_version_id")
    op.drop_index("ix_document_versions_doc", table_name="document_versions")
    op.drop_index("ix_document_versions_id", table_name="document_versions")
    op.drop_table("document_versions")
    op.drop_index("ix_esign_lockouts_username", table_name="esign_lockouts")
    op.drop_index("ix_esign_lockouts_id", table_name="esign_lockouts")
    op.drop_table("esign_lockouts")
