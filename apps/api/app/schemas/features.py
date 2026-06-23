"""Pydantic schemas for feature classes.

These are the over-the-wire shapes — geometry is exchanged as GeoJSON, not
WKT/WKB, to keep the frontend simple. The ORM layer translates to PostGIS
geometry via GeoAlchemy2.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.features import (
    BuildingType,
    ClassificationLevel,
    FeatureStatus,
    FixtureType,
    RoadClass,
    SurfaceType,
)


# ---------------------------------------------------------------------------
# GeoJSON geometry types (minimal — enough for our 3 classes)
# ---------------------------------------------------------------------------


class PointGeometry(BaseModel):
    type: Literal["Point"] = "Point"
    coordinates: list[float] = Field(..., min_length=2, max_length=3)


class LineStringGeometry(BaseModel):
    type: Literal["LineString"] = "LineString"
    coordinates: list[list[float]] = Field(..., min_length=2)


class PolygonGeometry(BaseModel):
    type: Literal["Polygon"] = "Polygon"
    # Outer ring + optional holes
    coordinates: list[list[list[float]]] = Field(..., min_length=1)


# ---------------------------------------------------------------------------
# Shared base
# ---------------------------------------------------------------------------


Confidence = Annotated[float, Field(ge=0.0, le=1.0)]


class FeatureBaseCreate(BaseModel):
    """Fields required when ingesting a new feature (no server-side IDs)."""

    upload_id: uuid.UUID | None = None
    status: FeatureStatus = FeatureStatus.needs_review
    confidence: Confidence = 0.0
    source_date: date
    detection_model: str
    lia_rules_version: str
    classification_level: ClassificationLevel = ClassificationLevel.internal


class FeatureBase(FeatureBaseCreate):
    """Server-populated fields appended for responses."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime


# ---------------------------------------------------------------------------
# Buildings
# ---------------------------------------------------------------------------


class BuildingFeatureCreate(FeatureBaseCreate):
    geometry: PolygonGeometry
    building_type: BuildingType | None = None
    height_m: float | None = Field(default=None, ge=0)
    floors_est: int | None = Field(default=None, ge=0)


class BuildingFeature(FeatureBase):
    geometry: PolygonGeometry
    building_type: BuildingType | None = None
    height_m: float | None = None
    floors_est: int | None = None


# ---------------------------------------------------------------------------
# Roads
# ---------------------------------------------------------------------------


class RoadFeatureCreate(FeatureBaseCreate):
    geometry: LineStringGeometry
    road_class: RoadClass | None = None
    surface_type: SurfaceType | None = None


class RoadFeature(FeatureBase):
    geometry: LineStringGeometry
    road_class: RoadClass | None = None
    surface_type: SurfaceType | None = None


# ---------------------------------------------------------------------------
# Lighting
# ---------------------------------------------------------------------------


class LightingFeatureCreate(FeatureBaseCreate):
    geometry: PointGeometry
    fixture_type: FixtureType | None = None
    wattage_est: int | None = Field(default=None, ge=0)


class LightingFeature(FeatureBase):
    geometry: PointGeometry
    fixture_type: FixtureType | None = None
    wattage_est: int | None = None


AnyFeature = BuildingFeature | RoadFeature | LightingFeature
AnyFeatureCreate = BuildingFeatureCreate | RoadFeatureCreate | LightingFeatureCreate


__all__ = [
    "PointGeometry",
    "LineStringGeometry",
    "PolygonGeometry",
    "FeatureBaseCreate",
    "FeatureBase",
    "BuildingFeatureCreate",
    "BuildingFeature",
    "RoadFeatureCreate",
    "RoadFeature",
    "LightingFeatureCreate",
    "LightingFeature",
    "AnyFeature",
    "AnyFeatureCreate",
]
