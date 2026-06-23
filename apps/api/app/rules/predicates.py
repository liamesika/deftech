"""Pure-Python predicate evaluation for the rules DSL.

This module is intentionally DB- and ORM-agnostic. Callers pass in objects
that quack like features (attribute access + a `.geom_shape` attribute
holding a shapely geometry) plus a reference loader and a distance function.
This makes the predicate logic unit-testable without PostGIS.

Predicate shapes (see rules/schema.json for the contract):

  attribute:  {"attr": ..., "op": ..., "value": ...}
  spatial:    {"spatial": {"predicate": ..., "reference": {...}, ...}}
  logical:    {"all": [...]} | {"any": [...]} | {"not": {...}}
"""

from __future__ import annotations

import re
from typing import Any, Callable, Iterable


_TEMPLATE_RE = re.compile(r"\{\{(\w+)\}\}")


def _coerce(value: Any) -> Any:
    """Unwrap enum instances so they compare cleanly against YAML scalars."""
    if value is None:
        return None
    val_attr = getattr(value, "value", None)
    if val_attr is not None and not isinstance(value, (int, float, str, bool)):
        return val_attr
    return value


def render_message(template: str, row: Any) -> str:
    """Render a `{{token}}` template against attributes of `row`."""

    def _replace(match: re.Match[str]) -> str:
        attr = match.group(1)
        value = _coerce(getattr(row, attr, ""))
        return "" if value is None else str(value)

    return _TEMPLATE_RE.sub(_replace, template)


def eval_attr(pred: dict, row: Any) -> bool:
    op = pred["op"]
    actual = _coerce(getattr(row, pred["attr"], None))
    value = pred.get("value")

    if op == "is_null":
        return actual is None
    if op == "is_not_null":
        return actual is not None

    # Other operators are false when the attribute is missing.
    if actual is None:
        return False

    if op == "eq":
        return actual == value
    if op == "ne":
        return actual != value
    if op == "gt":
        return actual > value
    if op == "gte":
        return actual >= value
    if op == "lt":
        return actual < value
    if op == "lte":
        return actual <= value
    if op == "in":
        return actual in value
    if op == "not_in":
        return actual not in value
    raise ValueError(f"Unknown attribute op {op!r}")


def _compare(op: str, a: float, b: float) -> bool:
    return {
        "lt": a < b,
        "lte": a <= b,
        "gt": a > b,
        "gte": a >= b,
    }[op]


def eval_spatial(
    spec: dict,
    row: Any,
    refs: Iterable[Any],
    distance_fn: Callable[[Any, Any], float],
) -> bool:
    predicate = spec["predicate"]
    g = row.geom_shape
    ref_list = list(refs)

    if predicate == "within":
        return any(g.within(r.geom_shape) for r in ref_list)
    if predicate == "intersects":
        return any(g.intersects(r.geom_shape) for r in ref_list)
    if predicate == "contains":
        return any(g.contains(r.geom_shape) for r in ref_list)
    if predicate == "disjoint":
        # Vacuously true when there are no references.
        return all(g.disjoint(r.geom_shape) for r in ref_list)
    if predicate == "distance_to":
        if not ref_list:
            # No candidates means no proximity can be established.
            return False
        threshold = float(spec["value_m"])
        op = spec["operator"]
        min_dist = min(distance_fn(g, r.geom_shape) for r in ref_list)
        return _compare(op, min_dist, threshold)
    raise ValueError(f"Unknown spatial predicate {predicate!r}")


def match_predicate(
    pred: dict,
    row: Any,
    ref_loader: Callable[[dict], list[Any]],
    distance_fn: Callable[[Any, Any], float],
) -> bool:
    """Evaluate a predicate tree against a single feature row."""
    if "attr" in pred:
        return eval_attr(pred, row)
    if "spatial" in pred:
        spec = pred["spatial"]
        refs = ref_loader(spec["reference"])
        return eval_spatial(spec, row, refs, distance_fn)
    if "all" in pred:
        return all(
            match_predicate(p, row, ref_loader, distance_fn) for p in pred["all"]
        )
    if "any" in pred:
        return any(
            match_predicate(p, row, ref_loader, distance_fn) for p in pred["any"]
        )
    if "not" in pred:
        return not match_predicate(pred["not"], row, ref_loader, distance_fn)
    raise ValueError(f"Unknown predicate shape: {pred!r}")
