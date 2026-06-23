"""Create Buildings_Polygon, Roads_Polyline, Lighting_Point feature classes.

Revision ID: 0002_feature_classes
Revises: 0001_init_uploads
Create Date: 2026-05-15

"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from geoalchemy2 import Geometry
from sqlalchemy.dialects.postgresql import UUID


revision: str = "0002_feature_classes"
down_revision: Union[str, None] = "0001_init_uploads"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


SRID = 4326


# Shared enums --------------------------------------------------------------

FEATURE_STATUS = sa.Enum("valid", "needs_review", "invalid", name="feature_status")
CLASSIFICATION_LEVEL = sa.Enum(
    "public", "internal", "restricted", name="classification_level"
)
BUILDING_TYPE = sa.Enum(
    "residential", "commercial", "industrial", "public", name="building_type"
)
ROAD_CLASS = sa.Enum("primary", "secondary", "tertiary", "local", name="road_class")
SURFACE_TYPE = sa.Enum("asphalt", "concrete", "gravel", "dirt", name="surface_type")
FIXTURE_TYPE = sa.Enum(
    "lamp_post", "street_light", "flood_light", name="fixture_type"
)


def _base_columns() -> list[sa.Column]:
    """Columns shared by every feature class (per SCHEMA.md)."""
    return [
        sa.Column("id", UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "upload_id",
            UUID(as_uuid=True),
            sa.ForeignKey("uploads.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "status",
            FEATURE_STATUS,
            nullable=False,
            server_default="needs_review",
        ),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="0"),
        sa.Column("source_date", sa.Date(), nullable=False),
        sa.Column("detection_model", sa.String(length=128), nullable=False),
        sa.Column("lia_rules_version", sa.String(length=64), nullable=False),
        sa.Column(
            "classification_level",
            CLASSIFICATION_LEVEL,
            nullable=False,
            server_default="internal",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint(
            "confidence >= 0 AND confidence <= 1", name="confidence_range"
        ),
    ]


def upgrade() -> None:
    # Create shared enums once. Per-class enums are created inline with the
    # table that owns them.
    FEATURE_STATUS.create(op.get_bind(), checkfirst=True)
    CLASSIFICATION_LEVEL.create(op.get_bind(), checkfirst=True)
    BUILDING_TYPE.create(op.get_bind(), checkfirst=True)
    ROAD_CLASS.create(op.get_bind(), checkfirst=True)
    SURFACE_TYPE.create(op.get_bind(), checkfirst=True)
    FIXTURE_TYPE.create(op.get_bind(), checkfirst=True)

    # Buildings_Polygon -----------------------------------------------------
    op.create_table(
        "buildings_polygon",
        *_base_columns(),
        sa.Column(
            "geom",
            Geometry(geometry_type="POLYGON", srid=SRID, spatial_index=False),
            nullable=False,
        ),
        sa.Column("building_type", BUILDING_TYPE, nullable=True),
        sa.Column("height_m", sa.Float(), nullable=True),
        sa.Column("floors_est", sa.Integer(), nullable=True),
    )
    op.create_index(
        "idx_buildings_polygon_geom",
        "buildings_polygon",
        ["geom"],
        postgresql_using="gist",
    )

    # Roads_Polyline --------------------------------------------------------
    op.create_table(
        "roads_polyline",
        *_base_columns(),
        sa.Column(
            "geom",
            Geometry(geometry_type="LINESTRING", srid=SRID, spatial_index=False),
            nullable=False,
        ),
        sa.Column("road_class", ROAD_CLASS, nullable=True),
        sa.Column("surface_type", SURFACE_TYPE, nullable=True),
    )
    op.create_index(
        "idx_roads_polyline_geom",
        "roads_polyline",
        ["geom"],
        postgresql_using="gist",
    )

    # Lighting_Point --------------------------------------------------------
    op.create_table(
        "lighting_point",
        *_base_columns(),
        sa.Column(
            "geom",
            Geometry(geometry_type="POINT", srid=SRID, spatial_index=False),
            nullable=False,
        ),
        sa.Column("fixture_type", FIXTURE_TYPE, nullable=True),
        sa.Column("wattage_est", sa.Integer(), nullable=True),
    )
    op.create_index(
        "idx_lighting_point_geom",
        "lighting_point",
        ["geom"],
        postgresql_using="gist",
    )


def downgrade() -> None:
    op.drop_index("idx_lighting_point_geom", table_name="lighting_point")
    op.drop_table("lighting_point")

    op.drop_index("idx_roads_polyline_geom", table_name="roads_polyline")
    op.drop_table("roads_polyline")

    op.drop_index("idx_buildings_polygon_geom", table_name="buildings_polygon")
    op.drop_table("buildings_polygon")

    FIXTURE_TYPE.drop(op.get_bind(), checkfirst=True)
    SURFACE_TYPE.drop(op.get_bind(), checkfirst=True)
    ROAD_CLASS.drop(op.get_bind(), checkfirst=True)
    BUILDING_TYPE.drop(op.get_bind(), checkfirst=True)
    CLASSIFICATION_LEVEL.drop(op.get_bind(), checkfirst=True)
    FEATURE_STATUS.drop(op.get_bind(), checkfirst=True)
