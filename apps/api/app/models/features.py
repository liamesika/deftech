"""ORM models for detected geographic features.

The MVP demonstrates three feature classes — one per geometry type — all
linked back to the source `uploads` row that produced them. Per SCHEMA.md,
every feature class shares the base attribute set (status, confidence,
source_date, detection_model, lia_rules_version, classification_level).

Geometries are stored in EPSG:4326 (WGS84). Web Mercator (3857) is reserved
for tile rendering; source data and exports stay in 4326 to keep GDB exports
faithful to the original detections.
"""

from __future__ import annotations

import enum
import uuid
from datetime import date, datetime

from geoalchemy2 import Geometry
from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base

# Geometries are in WGS84. Keep this constant so migrations and ORM agree.
SRID = 4326


# ---------------------------------------------------------------------------
# Shared enums
# ---------------------------------------------------------------------------


class FeatureStatus(str, enum.Enum):
    valid = "valid"
    needs_review = "needs_review"
    invalid = "invalid"


class ClassificationLevel(str, enum.Enum):
    public = "public"
    internal = "internal"
    restricted = "restricted"


class BuildingType(str, enum.Enum):
    residential = "residential"
    commercial = "commercial"
    industrial = "industrial"
    public = "public"


class RoadClass(str, enum.Enum):
    primary = "primary"
    secondary = "secondary"
    tertiary = "tertiary"
    local = "local"


class SurfaceType(str, enum.Enum):
    asphalt = "asphalt"
    concrete = "concrete"
    gravel = "gravel"
    dirt = "dirt"


class FixtureType(str, enum.Enum):
    lamp_post = "lamp_post"
    street_light = "street_light"
    flood_light = "flood_light"


# ---------------------------------------------------------------------------
# Mixin: shared attributes per SCHEMA.md
# ---------------------------------------------------------------------------


class FeatureBaseMixin:
    """Columns shared by every feature class.

    Implemented as a mixin so each feature class is a real table (separate
    indexes, FKs, geometry types) rather than a polymorphic single table.
    """

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    # FK back to the source upload that produced this detection. SET NULL on
    # delete so manually-corrected features survive deletion of their source.
    upload_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("uploads.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    status: Mapped[FeatureStatus] = mapped_column(
        Enum(FeatureStatus, name="feature_status"),
        nullable=False,
        default=FeatureStatus.needs_review,
    )
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    source_date: Mapped[date] = mapped_column(Date, nullable=False)
    detection_model: Mapped[str] = mapped_column(String(128), nullable=False)
    lia_rules_version: Mapped[str] = mapped_column(String(64), nullable=False)
    classification_level: Mapped[ClassificationLevel] = mapped_column(
        Enum(ClassificationLevel, name="classification_level"),
        nullable=False,
        default=ClassificationLevel.internal,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    __table_args__ = (
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="confidence_range"),
    )


# ---------------------------------------------------------------------------
# Feature classes
# ---------------------------------------------------------------------------


class BuildingPolygon(FeatureBaseMixin, Base):
    """`Buildings_Polygon` — building footprints."""

    __tablename__ = "buildings_polygon"

    geom: Mapped[object] = mapped_column(
        Geometry(geometry_type="POLYGON", srid=SRID, spatial_index=True),
        nullable=False,
    )

    building_type: Mapped[BuildingType | None] = mapped_column(
        Enum(BuildingType, name="building_type"), nullable=True
    )
    height_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    floors_est: Mapped[int | None] = mapped_column(Integer, nullable=True)


class RoadPolyline(FeatureBaseMixin, Base):
    """`Roads_Polyline` — road centerlines."""

    __tablename__ = "roads_polyline"

    geom: Mapped[object] = mapped_column(
        Geometry(geometry_type="LINESTRING", srid=SRID, spatial_index=True),
        nullable=False,
    )

    road_class: Mapped[RoadClass | None] = mapped_column(
        Enum(RoadClass, name="road_class"), nullable=True
    )
    surface_type: Mapped[SurfaceType | None] = mapped_column(
        Enum(SurfaceType, name="surface_type"), nullable=True
    )


class LightingPoint(FeatureBaseMixin, Base):
    """`Lighting_Point` — street lights / lamp posts / flood lights."""

    __tablename__ = "lighting_point"

    geom: Mapped[object] = mapped_column(
        Geometry(geometry_type="POINT", srid=SRID, spatial_index=True),
        nullable=False,
    )

    fixture_type: Mapped[FixtureType | None] = mapped_column(
        Enum(FixtureType, name="fixture_type"), nullable=True
    )
    wattage_est: Mapped[int | None] = mapped_column(Integer, nullable=True)
