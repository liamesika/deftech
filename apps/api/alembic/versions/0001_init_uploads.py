"""Enable PostGIS and create the uploads table.

Revision ID: 0001_init_uploads
Revises:
Create Date: 2026-05-15

"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID


revision: str = "0001_init_uploads"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # PostGIS lives in the postgis/postgis image, but the extension still has
    # to be CREATEd inside our database. Idempotent thanks to IF NOT EXISTS.
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")

    op.create_table(
        "uploads",
        sa.Column(
            "id",
            UUID(as_uuid=True),
            primary_key=True,
            nullable=False,
        ),
        sa.Column("filename", sa.String(length=512), nullable=False),
        sa.Column("content_type", sa.String(length=128), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("storage_path", sa.String(length=1024), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "received",
                "validating",
                "ready",
                "failed",
                name="upload_status",
            ),
            nullable=False,
            server_default="received",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index("ix_uploads_created_at", "uploads", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_uploads_created_at", table_name="uploads")
    op.drop_table("uploads")
    op.execute("DROP TYPE IF EXISTS upload_status")
    # Leave the PostGIS extension in place on downgrade — other tables likely
    # depend on it and dropping it is destructive.
