# Decisions

This file tracks architecture, tech stack, and product decisions for the MVP.

## Initial decisions

- Web App for MVP, not ArcGIS Pro plugin.
- Monorepo with `apps/web`, `apps/api`, and `packages/schema`.
- Local dev stack: PostGIS, Redis, MinIO.
- Shared schema definitions in TypeScript and Python.
- Initial export target: File Geodatabase (GDB).
- Spatial persistence uses PostGIS with SRID 4326 (WGS84).
- The rules engine uses YAML-first rule files validated by JSON Schema v1.
- Upload metadata is persisted in Postgres via the `uploads` table.

## Rules engine — executor (Milestone A)

- **Fetch-and-evaluate in Python.** Candidates and reference features are
  loaded from PostGIS into shapely geometries; predicates run in Python.
  Trades raw throughput for portability + easier debugging vs. a SQL
  translator. Tracked in OPEN_QUESTIONS.md if perf becomes an issue.
- **Findings are first-class AND mutate the row.** When a rule has a
  `set_status`/`set_attribute` action, the executor stages both the
  finding row and the row mutation in the same transaction. `flag` only
  produces the finding. `lia_rules_version` is stamped on mutated rows.
- **Distances** are computed by projecting EPSG:4326 → EPSG:3857 with
  pyproj and measuring Euclidean distance via shapely. Acceptable for
  mid-latitude work; higher-precision regimes should switch to UTM per
  feature.
- **Predicate matcher is pure** (`app/rules/predicates.py`). It takes any
  object with attributes + `.geom_shape` and a `ref_loader` callable, so
  unit tests don't need PostGIS.
- **Reference set caching** is per-rule, keyed on
  `(feature_class, where-spec)`. Avoids re-evaluating the same `where`
  filter across thousands of candidates within one rule.
- **GDB export driver: OpenFileGDB.** Open driver shipped with GDAL 3.6+;
  no Esri SDK / license dependency. Lock-in via the proprietary FileGDB
  driver was rejected.

## Open decisions

- Primary data source for the first demo: still pending.
- Exact feature class schema beyond Buildings/Roads/Lighting.
