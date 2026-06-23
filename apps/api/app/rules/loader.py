"""Load + validate rules YAML against the v1 JSON Schema.

Usage:
    from app.rules import load_rule_file, load_rules_dir

    rule = load_rule_file(Path("rules/examples/building_min_confidence.yaml"))
    rules = load_rules_dir(Path("rules/examples"))

This module deliberately stops at "parsed + validated dict". Translating a
rule into a PostGIS query is the executor's job (next milestone).
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator, ValidationError


# rules/schema.json lives next to apps/api/rules/ at the package root, two
# levels above this file: app/rules/loader.py -> app/ -> apps/api/
RULES_DIR_DEFAULT = Path(__file__).resolve().parents[2] / "rules"
SCHEMA_PATH = RULES_DIR_DEFAULT / "schema.json"


class RuleLoadError(ValueError):
    """Raised when a rule file is malformed or fails schema validation."""


@lru_cache(maxsize=1)
def _validator() -> Draft202012Validator:
    with SCHEMA_PATH.open("r", encoding="utf-8") as fh:
        schema = json.load(fh)
    # Surface schema authoring errors loudly at import time of the validator.
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def load_rule_file(path: Path) -> dict[str, Any]:
    """Parse + validate a single rule YAML file. Returns the rule as a dict."""
    try:
        with path.open("r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
    except yaml.YAMLError as exc:
        raise RuleLoadError(f"{path}: invalid YAML: {exc}") from exc

    if not isinstance(data, dict):
        raise RuleLoadError(f"{path}: top-level must be a mapping, got {type(data).__name__}")

    errors = sorted(_validator().iter_errors(data), key=lambda e: list(e.absolute_path))
    if errors:
        first: ValidationError = errors[0]
        loc = "/".join(str(p) for p in first.absolute_path) or "<root>"
        raise RuleLoadError(f"{path}: schema violation at {loc}: {first.message}")

    return data


def load_rules_dir(directory: Path) -> list[dict[str, Any]]:
    """Load every `*.yaml` / `*.yml` file in a directory (non-recursive).

    Files are returned sorted by `id` so rule evaluation order is
    deterministic. Duplicate IDs raise.
    """
    rules: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    for path in sorted(directory.iterdir()):
        if path.suffix.lower() not in {".yaml", ".yml"}:
            continue
        rule = load_rule_file(path)
        rid = rule["id"]
        if rid in seen_ids:
            raise RuleLoadError(f"Duplicate rule id {rid!r} (from {path})")
        seen_ids.add(rid)
        rules.append(rule)

    rules.sort(key=lambda r: r["id"])
    return rules
