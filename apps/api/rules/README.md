# LIA Rules Engine — DSL v1

Rules are authored as YAML files and validated against
[`schema.json`](./schema.json) (JSON Schema 2020-12). This v1 draft covers
the schema only; the executor that runs rules against PostGIS will land in a
follow-up.

## Anatomy of a rule

```yaml
id: building_min_confidence        # snake_case, stable
version: 1                         # bump when semantics change
title: Building confidence threshold
description: >
  Optional longer explanation.

target: buildings_polygon          # one of the MVP feature classes
severity: warning                  # info | warning | error

when:                              # the predicate tree (see below)
  all:
    - attr: confidence
      op: lt
      value: 0.6
    - attr: status
      op: eq
      value: valid

action:                            # optional — what to do on match
  type: set_status
  value: needs_review

message: "Building {{id}} confidence {{confidence}} < 0.6."
```

## Predicate kinds

### Attribute predicate

```yaml
attr: <column_name>
op:   eq | ne | gt | gte | lt | lte | in | not_in | is_null | is_not_null
value: <scalar or list, depending on op>
```

`is_null` and `is_not_null` take no `value`. `in` / `not_in` take a list.

### Spatial predicate

```yaml
spatial:
  predicate: within | intersects | contains | disjoint | distance_to
  reference:
    feature_class: roads_polyline   # which layer to test against
    where:                          # optional sub-predicate to filter references
      attr: road_class
      op: in
      value: [primary, secondary]
  # only for distance_to:
  operator: lte
  value_m: 50
```

### Logical combinators

```yaml
all: [ <predicate>, <predicate>, ... ]   # AND
any: [ <predicate>, <predicate>, ... ]   # OR
not: <predicate>                         # NOT
```

Predicates compose freely — `not` can wrap a `spatial`, an `all` can contain
mixed attribute + spatial predicates, etc.

## Actions

| Type            | What it does                                          | Required fields    |
| --------------- | ----------------------------------------------------- | ------------------ |
| `flag`          | Emit a finding; do not mutate the feature.            | —                  |
| `set_status`    | Mutate the feature's `status` to one of the enum values. | `value`         |
| `set_attribute` | Mutate a named attribute.                             | `attr`, `value`    |

If `action` is omitted, the rule is treated as a `flag`.

## Messages

`message` is a simple `{{token}}` template. Tokens are looked up on the
matched feature row (any column on the target table). The executor will
render at evaluation time; templating is not yet validated by the schema.

## Validation

```python
from app.rules import load_rule_file
rule = load_rule_file(Path("rules/examples/building_min_confidence.yaml"))
```

Invalid rules raise `RuleLoadError` with the path and the failing JSON
Pointer. CI should run `load_rules_dir(...)` over `rules/examples/` and any
production rule dir to catch authoring mistakes before they ship.

## Example rules

See `rules/examples/`:

- `building_min_confidence.yaml` — attribute-only, `set_status` action.
- `lighting_near_road.yaml` — spatial + attribute mix, `flag` action.
- `primary_road_surface.yaml` — pure attribute, `not_in` operator.
