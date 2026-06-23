"""Tests for geospatial helper utilities used by feature CRUD endpoints."""

from __future__ import annotations

from datetime import date
from dataclasses import dataclass

from geoalchemy2.shape import from_shape, to_shape
from shapely.geometry import LineString, Point

import uuid

from app.geo import feature_row_to_response, geojson_to_geom, parse_bbox
from app.models.features import (
    BuildingPolygon,
    BuildingType,
    ClassificationLevel,
    FeatureStatus,
)


def test_geojson_to_geom_roundtrips_point():
    geojson = {"type": "Point", "coordinates": [34.7800, 32.0850]}
    geom = geojson_to_geom(geojson)
    assert to_shape(geom).geom_type == "Point"
    assert to_shape(geom).x == 34.7800
    assert to_shape(geom).y == 32.0850


def test_parse_bbox_accepts_valid_string():
    bbox = parse_bbox("34.77,32.08,34.79,32.09")
    assert bbox == (34.77, 32.08, 34.79, 32.09)


def test_parse_bbox_rejects_invalid_count():
    try:
        parse_bbox("34.77,32.08,34.79")
    except ValueError as exc:
        assert "bbox must be minx,miny,maxx,maxy" in str(exc)
    else:
        raise AssertionError("Expected ValueError for invalid bbox count")


def test_feature_row_to_response_includes_geometry_and_attributes():
    row = BuildingPolygon(
        id=uuid.UUID("00000000-0000-0000-0000-000000000000"),
        upload_id=None,
        status=FeatureStatus.valid,
        confidence=0.95,
        source_date=date(2026, 5, 15),
        detection_model="test-model",
        lia_rules_version="v1",
        classification_level=ClassificationLevel.internal,
        geom=from_shape(Point(34.7800, 32.0850), srid=4326),
        building_type=BuildingType.residential,
        height_m=12.0,
        floors_est=3,
    )

    out = feature_row_to_response(row)
    assert out["geometry"]["type"] == "Point"
    assert out["geometry"]["coordinates"] == [34.7800, 32.0850]
    assert out["building_type"] == "residential"
    assert out["confidence"] == 0.95
    assert out["source_date"] == date(2026, 5, 15)
