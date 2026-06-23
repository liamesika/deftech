# GDB Schema Overview

This document tracks the File Geodatabase feature dataset and feature class structure for the MVP.

## Feature Datasets

- `Buildings`
- `Roads`
- `Lighting`
- `Vegetation`
- `Water`
- `WaterChannels`
- `Vehicles`

## MVP focus

The MVP demonstrates three categories with full geometry variety:

- `Buildings_Polygon` — polygon footprints
- `Roads_Polyline` — centerline roads
- `Lighting_Point` — lamp posts / street lights

Other datasets are planned as empty shape placeholders for schema completeness.

## Feature Class conventions

Each category uses three feature classes:

- `<Category>_Polygon`
- `<Category>_Polyline`
- `<Category>_Point`

If a category does not use a geometry type, the feature class remains present but empty. This preserves a consistent schema across projects.

## Shared attribute schema

All feature classes include the following base fields:

- `OBJECTID` — auto-generated
- `SHAPE` — geometry
- `STATUS` — text (`valid` / `needs_review` / `invalid`)
- `CONFIDENCE` — float (`0.0..1.0`)
- `SOURCE_DATE` — date
- `DETECTION_MODEL` — text
- `LIA_RULES_VERSION` — text
- `CLASSIFICATION_LEVEL` — text (`public` / `internal` / `restricted`)

## MVP feature-class-specific attributes

### Buildings_Polygon

- `building_type` — `residential` / `commercial` / `industrial` / `public`
- `height_m` — estimated building height in meters
- `floors_est` — estimated floor count

### Roads_Polyline

- `road_class` — `primary` / `secondary` / `tertiary` / `local`
- `surface_type` — `asphalt` / `concrete` / `gravel` / `dirt`

### Lighting_Point

- `fixture_type` — `lamp_post` / `street_light` / `flood_light`
- `wattage_est` — estimated wattage

## Coordinate Reference System

- All persisted geometries use EPSG:4326 (WGS84).
- The backend uses GeoAlchemy2/PostGIS with SRID 4326 for feature storage.
- Tile rendering or preview layers may use Web Mercator later, but the canonical schema stays in 4326.

## Implementation status

- `packages/schema` contains TypeScript mirror types for the shared schema.
- `apps/api/app/models/features.py` contains GeoAlchemy2 ORM models for the three MVP feature classes.
- `apps/api/app/schemas/features.py` contains Pydantic GeoJSON contract shapes for the API.
- Feature CRUD endpoints are live: `POST /features/buildings`, `GET /features/buildings`, `POST /features/roads`, `GET /features/roads`, `POST /features/lighting`, `GET /features/lighting`.
