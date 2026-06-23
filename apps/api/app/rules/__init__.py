"""Rules engine — DSL loader + executor.

- `load_rule_file` / `load_rules_dir` — parse + validate YAML against the v1
  JSON Schema (`apps/api/rules/schema.json`).
- `evaluate_rule` / `evaluate_rules` — run rules against PostGIS via shapely.
- `match_predicate` / `render_message` — pure-Python primitives, exported
  so tests and ad-hoc tooling can reuse them without a DB.
"""

from app.rules.executor import (
    FindingResult,
    evaluate_rule,
    evaluate_rules,
    shapely_meter_distance,
)
from app.rules.loader import RuleLoadError, load_rule_file, load_rules_dir
from app.rules.predicates import match_predicate, render_message

__all__ = [
    "RuleLoadError",
    "load_rule_file",
    "load_rules_dir",
    "FindingResult",
    "evaluate_rule",
    "evaluate_rules",
    "shapely_meter_distance",
    "match_predicate",
    "render_message",
]
