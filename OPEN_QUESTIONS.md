# Open Questions

This file tracks questions that need alignment before the next phase.

## Resolved

- Rules Engine configuration format: YAML-first rule files validated against JSON Schema v1.
- Upload metadata persistence: yes, via `uploads` table in Postgres.
- Rule findings storage: first-class `rule_findings` table **and** row mutations on `set_status`/`set_attribute` actions, both in the same transaction.
- Rule executor architecture: fetch-and-evaluate in Python (shapely + pyproj). SQL translation deferred.
- GDB export driver: OpenFileGDB (GDAL 3.6+).
- No `run_id` on findings — added `rule_runs` table and `run_id` FK on `rule_findings`. `POST /rules/run` now returns only findings from that run.

## Architecture and product

- Should the MVP remain a Web App only for the first demo?
- Which open orthophoto source should we use for the first demo?

## Implementation

- Should `packages/schema` expose both TypeScript and Python models from the same source, or keep separate language definitions?
- What declaration format should the frontend use for `Upload` metadata? Simple REST or GraphQL?
- Should GDB export be generated in the API process or offloaded to a worker job?

## Rules engine — known gaps

- Distance computation uses EPSG:3857 projection. Mid-latitude (e.g. Israel) is fine (~3% distortion); near-pole work will need per-feature UTM.
- `reference.where` predicates with their own spatial sub-predicates can cycle if they reference the same feature class. Document as a v1 limitation.
- `message` templating is a flat `{{token}}` replacement — no formatters, no conditionals.
