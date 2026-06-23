"""Create rule_findings table.

Revision ID: 0003_rule_findings
Revises: 0002_feature_classes
Create Date: 2026-05-15

"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID


revision: str = "0003_rule_findings"
down_revision: Union[str, None] = "0002_feature_classes"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


FINDING_SEVERITY = sa.Enum("info", "warning", "error", name="finding_severity")
FEATURE_CLASS_NAME = sa.Enum(
    "buildings_polygon",
    "roads_polyline",
    "lighting_point",
    name="feature_class_name",
)


def upgrade() -> None:
    FINDING_SEVERITY.create(op.get_bind(), checkfirst=True)
    FEATURE_CLASS_NAME.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "rule_findings",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("rule_id", sa.String(length=128), nullable=False),
        sa.Column("rule_version", sa.Integer(), nullable=False),
        sa.Column("feature_class", FEATURE_CLASS_NAME, nullable=False),
        sa.Column("feature_id", UUID(as_uuid=True), nullable=False),
        sa.Column("severity", FINDING_SEVERITY, nullable=False),
        sa.Column(
            "message", sa.String(length=2048), nullable=False, server_default=""
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index("ix_rule_findings_rule_id", "rule_findings", ["rule_id"])
    op.create_index(
        "ix_rule_findings_feature",
        "rule_findings",
        ["feature_class", "feature_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_rule_findings_feature", table_name="rule_findings")
    op.drop_index("ix_rule_findings_rule_id", table_name="rule_findings")
    op.drop_table("rule_findings")
    FEATURE_CLASS_NAME.drop(op.get_bind(), checkfirst=True)
    FINDING_SEVERITY.drop(op.get_bind(), checkfirst=True)
