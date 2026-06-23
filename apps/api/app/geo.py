"""Geospatial helpers for feature ingest and delivery."""

from __future__ import annotations

import json
from typing import Any

from geoalchemy2.shape import from_shape, to_shape
from shapely.geometry import mapping, shape
from sqlalchemy import func

SRID = 4326


def geojson_to_geom(geojson: dict[str, Any]) -> Any:
    """Convert a GeoJSON geometry object into a PostGIS geometry element."""
    return from_shape(shape(geojson), srid=SRID)


def feature_row_to_response(row: Any) -> dict[str, Any]:
    """Convert a SQLAlchemy feature row into an API-friendly GeoJSON response."""
    payload: dict[str, Any] = {}
    for column in row.__table__.columns:
        if column.name == "geom":
            continue
        payload[column.name] = getattr(row, column.name)
    # Convert shapely mapping (with tuples) to proper GeoJSON (with lists)
    payload["geometry"] = json.loads(json.dumps(mapping(to_shape(row.geom))))
    return payload


def parse_bbox(bbox: str) -> tuple[float, float, float, float]:
    """Parse a bbox string of the form minx,miny,maxx,maxy."""
    parts = [part.strip() for part in bbox.split(",")]
    if len(parts) != 4:
        raise ValueError("bbox must be minx,miny,maxx,maxy")
    minx, miny, maxx, maxy = (float(part) for part in parts)
    if minx >= maxx or miny >= maxy:
        raise ValueError("bbox coordinates must satisfy minx < maxx and miny < maxy")
    return minx, miny, maxx, maxy


def bbox_filter(model: Any, bbox: tuple[float, float, float, float]) -> Any:
    minx, miny, maxx, maxy = bbox
    envelope = func.ST_MakeEnvelope(minx, miny, maxx, maxy, SRID)
    return func.ST_Intersects(model.geom, envelope)


def parse_bbox(bbox: str) -> tuple[float, float, float, float]:
    """Parse a bbox string of the form minx,miny,maxx,maxy."""
    parts = [part.strip() for part in bbox.split(",")]
    if len(parts) != 4:
        raise ValueError("bbox must be minx,miny,maxx,maxy")
    minx, miny, maxx, maxy = (float(part) for part in parts)
    if minx >= maxx or miny >= maxy:
        raise ValueError("bbox coordinates must satisfy minx < maxx and miny < maxy")
    return minx, miny, maxx, maxy


def bbox_filter(model: Any, bbox: tuple[float, float, float, float]) -> Any:
    minx, miny, maxx, maxy = bbox
    envelope = func.ST_MakeEnvelope(minx, miny, maxx, maxy, SRID)
    return func.ST_Intersects(model.geom, envelope)
