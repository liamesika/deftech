# Geo Platform MVP — Handoff Prompt (Milestone B → D)

> Paste this verbatim into the next agent session. It is self-contained:
> the agent does not see prior conversation history.

## 0. What this project is

A "Unified Geospatial Information Management System" MVP. The product is a
web app that ingests orthophotos, runs detection, classifies features into a
fixed File Geodatabase (GDB) schema, applies a YAML-defined rules engine to
flag/correct findings, and exports a GDB. Repo lives at
`/Users/liamesika/Desktop/defTech`.

## 1. Repo layout

- `apps/web` — Next.js 14 (App Router). Upload form + recent-uploads list
  already wired.
- `apps/api` — FastAPI + SQLAlchemy 2.x async + PostGIS via GeoAlchemy2 +
  Alembic. Migrations run on container boot.
- `packages/schema` — shared TypeScript types (hand-maintained mirror of
  the Python Pydantic shapes).
- `docker-compose.yml` — postgis/postgis:15-3.4, redis:7, minio, api.
- Top-level docs: `README.md`, `SCHEMA.md`, `DECISIONS.md`,
  `OPEN_QUESTIONS.md`.

## 2. What is ALREADY built (do not redo, but you may extend)

### Persistence (Alembic migrations are the source of truth)

- `0001_init_uploads` — enables `postgis` extension, creates `uploads`
  table (id uuid pk, filename, content_type, size_bytes, storage_path,
  status enum [received|validating|ready|failed], created_at).
- `0002_feature_classes` — creates the three MVP feature classes, all
  SRID 4326, GiST index on `geom`, CHECK `confidence BETWEEN 0 AND 1`,
  FK `upload_id → uploads.id ON DELETE SET NULL`. Shared base columns:
  `status`, `confidence`, `source_date`, `detection_model`,
  `lia_rules_version`, `classification_level`, `created_at`.
  - `buildings_polygon` (POLYGON) + `building_type`, `height_m`, `floors_est`
  - `roads_polyline` (LINESTRING) + `road_class`, `surface_type`
  - `lighting_point` (POINT) + `fixture_type`, `wattage_est`
- `0003_rule_findings` — `rule_findings` table with indexes on `rule_id`
  and `(feature_class, feature_id)`.

### API endpoints already live

- `GET /` — health
- `POST /uploads` — accepts tiff/geotiff/png/jpeg/octet-stream; writes to
  `UPLOAD_DIR` and inserts an `uploads` row; returns `UploadRead`.
- `GET /uploads` — lists most-recent uploads.
- `POST /rules/run` — loads YAML rules from a directory (default
  `apps/api/rules/examples/`), evaluates against PostGIS via the
  fetch-and-evaluate executor, persists findings, applies
  `set_status`/`set_attribute` row mutations, returns the findings list.
- `GET /rules/findings` — recent findings.
- **Feature CRUD endpoints (added but unverified — see §3):**
  `POST /features/buildings`, `GET /features/buildings`,
  `POST /features/roads`, `GET /features/roads`,
  `POST /features/lighting`, `GET /features/lighting`.

### Rules engine v1

- `apps/api/rules/schema.json` — JSON Schema 2020-12 for the DSL.
- `apps/api/rules/examples/` — three runnable example rules.
- `apps/api/app/rules/loader.py` — YAML loader with schema validation.
- `apps/api/app/rules/predicates.py` — pure-Python predicate matcher
  (no DB required).
- `apps/api/app/rules/executor.py` — DB-bound runner using shapely +
  pyproj. EPSG:3857 projection for meter distances. Per-rule reference
  cache keyed on `(feature_class, where-spec)`. Stamps
  `lia_rules_version` on mutated rows.
- `apps/api/tests/test_predicates.py` — 12 tests, no PostGIS needed,
  runs in ~0.4s.

### Decisions already locked in

- **SRID 4326 for canonical storage.** 3857 is for tiles only.
- **Async SQLAlchemy 2.x style** (`Mapped[...]`, `mapped_column`).
- **GeoJSON on the wire, WKB in the DB.**
- **Migrations are source of truth** (no `metadata.create_all`).
- **Rule versions are immutable** — bump `version` to change semantics.
- **Rule findings: first-class table AND row mutations.**
- **Rule executor: fetch-and-evaluate in Python.**
- **GDB export driver: OpenFileGDB** (open, GDAL 3.6+).
- **`packages/schema` is hand-written**, not generated.

## 3. What was started but NOT verified

The previous session added **Milestone B (Feature CRUD)** code:

- `apps/api/app/geo.py` — helpers: `geojson_to_geom`,
  `feature_row_to_response`, `parse_bbox`, `bbox_filter`.
- `apps/api/app/main.py` — six new endpoints (POST/GET per feature class).
- `apps/api/tests/test_geo_helpers.py` — unit tests for the helpers.

**Tests were NOT executed** (pytest was missing in the env that wrote
them). Your first job is to verify everything actually works.

## 4. YOUR TASKS

### Task 1 — Verify Milestone B end-to-end

1. Install backend deps and run the test suite:
   ```bash
   cd apps/api
   python -m pip install -r requirements.txt
   python -m pytest tests/ -v
   ```
   All tests must pass. Existing test count: 12 (predicates) + however
   many `test_geo_helpers.py` added.

2. Inspect the new files and confirm:
   - `geo.py`'s `geojson_to_geom` uses `ST_GeomFromGeoJSON` (or
     equivalent via geoalchemy2) and enforces SRID 4326.
   - `feature_row_to_response` emits geometry as parsed GeoJSON (not a
     WKT string).
   - `parse_bbox` returns `(minx, miny, maxx, maxy)` and rejects
     malformed inputs with a clear error.
   - `bbox_filter` uses `ST_MakeEnvelope(minx, miny, maxx, maxy, 4326)`
     combined with `ST_Intersects` against `geom`.

3. Add (if missing) an integration test using FastAPI's `TestClient`
   or `httpx.AsyncClient` that:
   - POSTs a building polygon, asserts 201 + GeoJSON roundtrip.
   - POSTs a lighting point, runs `POST /rules/run`, asserts a finding
     fires for `lighting_near_road` when no roads are present.

4. Update `packages/schema/src/index.ts` if any field names drifted from
   the Pydantic models in `apps/api/app/schemas/features.py`. The TS
   side is hand-maintained; do not introduce code-gen.

5. Update SCHEMA.md "Implementation status" section to list the CRUD
   endpoints as live.

**Acceptance criteria:** `pytest tests/ -v` is green; you can POST a
feature, GET it back via bbox query, and the geometry roundtrips
losslessly.

### Task 2 — Run the engine end-to-end against real PostGIS

1. `docker-compose up --build` (starts api + postgres+postgis + redis +
   minio).
2. Seed data via the CRUD endpoints: insert one near-road street_light,
   one far street_light, one local-class road.
3. `POST /rules/run` with an empty body.
4. Assert: exactly the far lamp produces a finding for
   `lighting_near_road`; nothing is produced for the near lamp.
5. Inspect `GET /rules/findings` — the row should be there with
   `severity=error` and the rendered message.

If the executor breaks anywhere in this path, fix it in
`apps/api/app/rules/executor.py` and add a regression test that exercises
the failing branch *without* requiring PostGIS (use the pure
`match_predicate` interface).

### Task 3 — Milestone C: File Geodatabase export

Build the GDB export job. Driver decision is locked: **OpenFileGDB**.

1. Add a worker entrypoint. Two acceptable shapes:
   - In-process FastAPI background task with a status row, OR
   - A separate `worker` service in docker-compose using RQ on the
     existing Redis. Pick one and document in DECISIONS.md.
2. New endpoint `POST /exports/gdb` — triggers a job. Returns a job id
   immediately (do not block the request).
3. New endpoint `GET /exports/{job_id}` — returns status (`pending` /
   `running` / `done` / `failed`) and, when done, a signed URL.
4. The job:
   - Pulls every row from `buildings_polygon`, `roads_polyline`,
     `lighting_point`.
   - Materializes them as `<Category>_<Geometry>` feature classes in a
     GDB using GDAL via `fiona` or the `osgeo.ogr` Python bindings, with
     the `OpenFileGDB` driver. Verify the driver is writable in the
     installed GDAL version (3.6+).
   - Creates empty placeholder feature classes for the other categories
     listed in SCHEMA.md (`Vegetation`, `Water`, `WaterChannels`,
     `Vehicles`) — one of each geometry type per category, per the
     existing schema convention. Empty placeholders preserve the
     consistent across-projects schema.
   - Uploads the resulting GDB folder (zip it) to MinIO under
     `exports/{job_id}.gdb.zip`.
   - Returns a presigned URL on the job status.
5. New migration `0004_exports` adds an `exports` table:
   `id (uuid pk)`, `status` enum, `error` text nullable,
   `object_key` text nullable, `created_at`, `completed_at`.
6. Add an integration test (skippable if MinIO unreachable) that:
   - Inserts a building + a lighting point.
   - Triggers an export, polls until `done`.
   - Downloads the zip and asserts the GDB contains both classes with
     non-empty geometry counts plus the empty placeholder classes.

**Acceptance criteria:** A fresh `docker-compose up` followed by
seeding one feature per class and `POST /exports/gdb` produces a
downloadable GDB zip from MinIO. Opening it in QGIS shows the seeded
features in the correct CRS (4326).

### Task 4 — Milestone D: Frontend list + map

1. Add `apps/web/app/features/page.tsx` — a map page using **MapLibre
   GL JS** (not Mapbox — no token). Vector basemap from a free source
   such as `https://demotiles.maplibre.org/style.json`.
2. The page fetches `GET /features/buildings`,
   `GET /features/roads`, `GET /features/lighting` for the current
   viewport (`bbox=` query param tied to the map bounds) and renders
   them as three separate GeoJSON sources with distinct paint styles.
3. Add a sidebar listing the most recent findings from
   `GET /rules/findings`. Clicking a finding pans the map to the
   referenced feature.
4. Add an action button "Run rules" that calls `POST /rules/run` and
   refreshes the sidebar.
5. Add a "Trigger GDB export" button that calls `POST /exports/gdb`
   and shows a status pill that polls `GET /exports/{id}` until done,
   then becomes a download link.

**Acceptance criteria:** `npm run dev` in `apps/web`, navigate to
`/features`, see seeded features on the map, run rules from the UI,
see a finding appear in the sidebar, trigger an export, download it.

### Task 5 — Add `run_id` to findings (known gap)

In OPEN_QUESTIONS.md, the missing `run_id` on findings is listed as a
known gap — `POST /rules/run` currently can't answer "what findings did
*this* run produce". Fix it:

1. Migration `0005_rule_runs`: new `rule_runs` table
   (`id uuid pk`, `started_at`, `completed_at`, `rules_loaded int`).
   Add `run_id uuid FK rule_runs.id` to `rule_findings`.
2. Update `evaluate_rules` to create a `RuleRun` row, pass its id into
   the finding constructors, and set `completed_at` at the end.
3. Update `POST /rules/run` to return only the findings from this run
   (filter by `run_id`).
4. Update OPEN_QUESTIONS.md to move this from gaps to resolved.

## 5. Conventions to respect

- **SRID 4326 for canonical storage.** Don't reproject on write.
- **Async SQLAlchemy 2.x style** — no `db.session.query(...)` legacy.
- **GeoJSON on the wire, WKB in the DB.** Never expose PostGIS types
  directly from API responses.
- **Migrations are source of truth.** Don't autogenerate without
  reviewing — geo columns and FKs often need manual cleanup.
- **Rule versions are immutable.** Bump `version` if you change a
  rule's semantics.
- **Snake_case on Python, camelCase on TS.** Pydantic models are the
  contract; TS types follow.
- **`packages/schema` is hand-written.** Don't add codegen.

## 6. Commands you'll use

```bash
# Full local stack
docker-compose up --build

# Migrations (run inside apps/api)
alembic upgrade head
alembic revision -m "describe change"

# Tests
cd apps/api && python -m pytest tests/ -v

# Frontend
cd apps/web && npm install && npm run dev

# Smoke-check the rules engine without PostGIS
cd apps/api && python -c "
from pathlib import Path
from app.rules import load_rules_dir
print(load_rules_dir(Path('rules/examples')))
"
```

## 7. Open questions to surface back before you build Task 3

1. **Worker shape** — in-process FastAPI BackgroundTasks or a separate
   `worker` container running RQ on Redis? Confirm with Lia.
2. **Empty placeholder classes in the GDB** — confirm SCHEMA.md's
   convention is what's wanted in the exported GDB, or whether absent
   categories should simply be omitted.
3. **Job status polling vs websockets** — for the frontend, polling is
   simpler; confirm that's acceptable for the MVP.

## 8. Done definition for this batch

When all five tasks are green:

- `docker-compose up` boots the stack cleanly.
- `apps/api/tests/` passes end-to-end.
- A user can: upload an orthophoto → manually POST features →
  trigger rules → see findings (with `run_id`) → trigger GDB export
  → download the GDB zip → view all of it in the frontend map.
- SCHEMA.md, DECISIONS.md, OPEN_QUESTIONS.md, README.md all updated.

Start with Task 1. Don't move to Task 2 until pytest is fully green and
the CRUD endpoints actually roundtrip.
