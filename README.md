# Geo Platform MVP

Monorepo scaffold for the Unified Geospatial Information Management System MVP.

## Structure

- `apps/web` — Next.js frontend
- `apps/api` — FastAPI backend
- `packages/schema` — shared schema/types

## Local development

1. Copy `.env.example` to `.env`
2. Start local services:
   ```bash
   docker-compose up --build
   ```
3. In a separate terminal, run backend dependencies and migrations:
   ```bash
   cd apps/api
   python -m pip install -r requirements.txt
   alembic upgrade head
   ```
4. Start the API:
   ```bash
   npm run dev:api
   ```
5. Start the frontend:
   ```bash
   cd apps/web
   npm install
   npm run dev
   ```

## Current implementation

- Upload orthophotos to local storage; metadata persisted in `uploads`
- Shared feature schema types in TypeScript and Python
- PostGIS feature class models for Buildings, Roads, Lighting (SRID 4326)
- Rules Engine v1 DSL (YAML + JSON Schema) with loader
- Rule executor: fetch-and-evaluate in Python (shapely + pyproj)
- `POST /rules/run` evaluates loaded rules, persists findings to
  `rule_findings`, applies `set_status`/`set_attribute` mutations
- `GET /rules/findings` lists recent findings

## Running the rules engine

After uploading and ingesting features (CRUD endpoints land in the next
milestone), trigger a rules run:

```bash
curl -X POST http://localhost:8000/rules/run \
  -H 'Content-Type: application/json' \
  -d '{}'
```

The server loads YAML from `apps/api/rules/examples/` by default; override
with `{"rules_dir": "/some/other/path"}`.

## Tests

```bash
cd apps/api
python -m pytest tests/ -v
```

The predicate matcher is testable without PostGIS (12 tests, runs in ~0.4s).

## Next milestones

- Add feature-class CRUD endpoints (POST/GET buildings/roads/lighting) so
  the rules engine has data to evaluate end-to-end.
- Add File Geodatabase export job (OpenFileGDB driver).
- Add a `run_id` to `rule_findings` so a single run is addressable.
