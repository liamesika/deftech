"""Rule executor — loads features from PostGIS, evaluates predicates in
Python via shapely, applies actions, and stages findings.

The executor is `fetch-and-evaluate`: it pulls candidates from the DB and
runs predicate logic in Python (per DECISIONS.md). This trades raw
performance for portability + easier debugging — the predicate code is
testable without a DB and the rules engine doesn't need to translate every
operator into SQL.

Distances are computed by projecting features from EPSG:4326 to EPSG:3857
and measuring Euclidean distance in meters. This is accurate enough for
mid-latitude work (e.g. ~3% at 32°N); higher-precision regimes should
switch to a local UTM projection. Tracked in OPEN_QUESTIONS.md.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any, Callable

from geoalchemy2.shape import to_shape
from pyproj import Transformer
from shapely.geometry.base import BaseGeometry
from shapely.ops import transform as shapely_transform
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import func

from app.models import (
    BuildingPolygon,
    FeatureStatus,
    FeatureClassName,
    FindingSeverity,
    LightingPoint,
    RoadPolyline,
    RuleFinding,
    RuleRun,
)
from app.rules.predicates import match_predicate, render_message


# Map DSL feature-class names → ORM classes
_MODEL_BY_NAME: dict[str, type] = {
    "buildings_polygon": BuildingPolygon,
    "roads_polyline": RoadPolyline,
    "lighting_point": LightingPoint,
}


# ---------------------------------------------------------------------------
# Findings
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class FindingResult:
    """In-memory finding before it gets flushed to the DB."""

    rule_id: str
    rule_version: int
    feature_class: str
    feature_id: uuid.UUID
    severity: str
    message: str


# ---------------------------------------------------------------------------
# Spatial helpers
# ---------------------------------------------------------------------------


_to_meters_transformer = Transformer.from_crs(
    "EPSG:4326", "EPSG:3857", always_xy=True
).transform


def _project_to_meters(g: BaseGeometry) -> BaseGeometry:
    return shapely_transform(_to_meters_transformer, g)


def shapely_meter_distance(a: BaseGeometry, b: BaseGeometry) -> float:
    """Distance in meters between two EPSG:4326 shapely geometries."""
    return _project_to_meters(a).distance(_project_to_meters(b))


# ---------------------------------------------------------------------------
# Feature view — a thin adapter so ORM rows look like FeatureLike
# ---------------------------------------------------------------------------


class FeatureView:
    """Wraps an ORM row so the predicate layer gets a uniform interface.

    Adds a `.geom_shape` attribute (shapely geometry decoded from the row's
    PostGIS column). Attribute access on the view falls through to the row.
    """

    __slots__ = ("_row", "geom_shape")

    def __init__(self, row: Any):
        self._row = row
        self.geom_shape = to_shape(row.geom) if row.geom is not None else None

    def __getattr__(self, name: str) -> Any:
        return getattr(self._row, name)

    @property
    def row(self) -> Any:
        return self._row


async def _load_features(session: AsyncSession, feature_class: str) -> list[FeatureView]:
    model = _MODEL_BY_NAME[feature_class]
    result = await session.execute(select(model))
    return [FeatureView(r) for r in result.scalars().all()]


# ---------------------------------------------------------------------------
# Predicate walking — collect referenced classes so we can pre-load them
# ---------------------------------------------------------------------------


def _collect_reference_classes(pred: dict) -> set[str]:
    out: set[str] = set()
    if "spatial" in pred:
        ref = pred["spatial"]["reference"]
        out.add(ref["feature_class"])
        sub_where = ref.get("where")
        if sub_where:
            out |= _collect_reference_classes(sub_where)
    for branch_key in ("all", "any"):
        if branch_key in pred:
            for p in pred[branch_key]:
                out |= _collect_reference_classes(p)
    if "not" in pred:
        out |= _collect_reference_classes(pred["not"])
    return out


# ---------------------------------------------------------------------------
# Actions
# ---------------------------------------------------------------------------


def _apply_action(rule: dict, view: FeatureView) -> None:
    """Mutate the underlying row per the rule's action.

    `flag` is a no-op (it produces a finding but doesn't touch the row).
    Mutating actions stamp `lia_rules_version` for traceability.
    """
    action = rule.get("action", {"type": "flag"})
    atype = action["type"]
    if atype == "flag":
        return
    row = view.row
    if atype == "set_status":
        row.status = FeatureStatus(action["value"])
    elif atype == "set_attribute":
        setattr(row, action["attr"], action["value"])
    else:  # pragma: no cover — JSON Schema rejects this
        raise ValueError(f"Unknown action type {atype!r}")
    row.lia_rules_version = str(rule["version"])


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


async def evaluate_rule(
    session: AsyncSession,
    rule: dict,
    *,
    distance_fn: Callable[[Any, Any], float] = shapely_meter_distance,
) -> list[FindingResult]:
    """Evaluate a single rule. Returns findings produced.

    Mutating actions are staged on the session but NOT committed; the caller
    owns the transaction. Finding rows are NOT staged here — use
    `evaluate_rules` for that, or stage them yourself.
    """
    target_class = rule["target"]
    candidates = await _load_features(session, target_class)

    # Pre-load every referenced class so the sync ref-loader doesn't need to
    # await. Per-rule cache: keyed by (feature_class, where-spec).
    ref_cache: dict[tuple[str, str], list[FeatureView]] = {}
    for fc in _collect_reference_classes(rule["when"]):
        ref_cache[(fc, "<base>")] = await _load_features(session, fc)

    def ref_loader(ref_spec: dict) -> list[FeatureView]:
        fc = ref_spec["feature_class"]
        where = ref_spec.get("where")
        key = (fc, json.dumps(where, sort_keys=True) if where else "<base>")
        if key in ref_cache:
            return ref_cache[key]
        # Must already have the base set pre-loaded.
        base = ref_cache.get((fc, "<base>"))
        if base is None:  # pragma: no cover - defensive
            raise RuntimeError(f"Base set for {fc!r} not preloaded")
        filtered = [
            r
            for r in base
            if match_predicate(where, r, ref_loader, distance_fn)
        ]
        ref_cache[key] = filtered
        return filtered

    findings: list[FindingResult] = []
    for view in candidates:
        try:
            matched = match_predicate(rule["when"], view, ref_loader, distance_fn)
        except Exception as exc:  # noqa: BLE001 — surface the eval error
            findings.append(
                FindingResult(
                    rule_id=rule["id"],
                    rule_version=int(rule["version"]),
                    feature_class=target_class,
                    feature_id=view.row.id,
                    severity="error",
                    message=f"Evaluation error: {exc}",
                )
            )
            continue
        if not matched:
            continue
        _apply_action(rule, view)
        findings.append(
            FindingResult(
                rule_id=rule["id"],
                rule_version=int(rule["version"]),
                feature_class=target_class,
                feature_id=view.row.id,
                severity=rule["severity"],
                message=render_message(rule.get("message", ""), view),
            )
        )
    return findings


async def evaluate_rules(
    session: AsyncSession,
    rules: Iterable[dict],
    *,
    distance_fn: Callable[[Any, Any], float] = shapely_meter_distance,
    persist_findings: bool = True,
) -> list[FindingResult]:
    """Evaluate a batch of rules.

    Mutating actions and (optionally) RuleFinding rows are staged on the
    session. The caller commits.
    """
    run = RuleRun(rules_loaded=len(list(rules)))
    session.add(run)
    await session.flush()  # Get the ID

    all_findings: list[FindingResult] = []
    rules_list = list(rules)  # Consume once
    for rule in rules_list:
        all_findings.extend(
            await evaluate_rule(session, rule, distance_fn=distance_fn)
        )

    if persist_findings:
        for f in all_findings:
            session.add(
                RuleFinding(
                    rule_id=f.rule_id,
                    rule_version=f.rule_version,
                    feature_class=FeatureClassName(f.feature_class),
                    feature_id=f.feature_id,
                    severity=FindingSeverity(f.severity),
                    message=f.message,
                    run_id=run.id,
                )
            )

    run.completed_at = func.now()
    return all_findings
