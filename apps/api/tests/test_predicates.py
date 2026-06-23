"""Unit tests for the pure-Python predicate matcher.

These tests do not require PostGIS — they construct in-memory feature stand-
ins with the attributes and shapely geometries the matcher expects.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any

import pytest
from shapely.geometry import LineString, Point

from app.rules import (
    load_rules_dir,
    match_predicate,
    render_message,
    shapely_meter_distance,
)


# --- Fakes ----------------------------------------------------------------


@dataclass
class FakeFeature:
    """Minimal stand-in for a FeatureView."""

    id: uuid.UUID = field(default_factory=uuid.uuid4)
    geom_shape: Any = None
    # Attribute bag — any kwarg becomes an attribute.
    attrs: dict[str, Any] = field(default_factory=dict)

    def __getattr__(self, name: str) -> Any:
        if name in self.attrs:
            return self.attrs[name]
        raise AttributeError(name)


def feature(**kwargs: Any) -> FakeFeature:
    geom = kwargs.pop("geom_shape", None)
    fid = kwargs.pop("id", uuid.uuid4())
    return FakeFeature(id=fid, geom_shape=geom, attrs=kwargs)


def empty_loader(_spec: dict) -> list[FakeFeature]:
    return []


# --- Attribute predicates -------------------------------------------------


def test_attr_eq_ne():
    f = feature(road_class="primary")
    assert match_predicate({"attr": "road_class", "op": "eq", "value": "primary"}, f, empty_loader, shapely_meter_distance)
    assert not match_predicate({"attr": "road_class", "op": "ne", "value": "primary"}, f, empty_loader, shapely_meter_distance)


def test_attr_comparisons():
    f = feature(confidence=0.42)
    assert match_predicate({"attr": "confidence", "op": "lt", "value": 0.5}, f, empty_loader, shapely_meter_distance)
    assert match_predicate({"attr": "confidence", "op": "lte", "value": 0.42}, f, empty_loader, shapely_meter_distance)
    assert match_predicate({"attr": "confidence", "op": "gt", "value": 0.1}, f, empty_loader, shapely_meter_distance)
    assert match_predicate({"attr": "confidence", "op": "gte", "value": 0.42}, f, empty_loader, shapely_meter_distance)


def test_attr_in_not_in():
    f = feature(surface_type="gravel")
    assert match_predicate({"attr": "surface_type", "op": "in", "value": ["gravel", "dirt"]}, f, empty_loader, shapely_meter_distance)
    assert match_predicate({"attr": "surface_type", "op": "not_in", "value": ["asphalt", "concrete"]}, f, empty_loader, shapely_meter_distance)


def test_attr_null_ops():
    f = feature(height_m=None)
    assert match_predicate({"attr": "height_m", "op": "is_null"}, f, empty_loader, shapely_meter_distance)
    assert not match_predicate({"attr": "height_m", "op": "is_not_null"}, f, empty_loader, shapely_meter_distance)


def test_attr_missing_attribute_is_false_for_non_null_ops():
    f = feature()  # no attrs
    # is_null on a missing attribute should be True (treated as null)
    assert match_predicate({"attr": "missing", "op": "is_null"}, f, empty_loader, shapely_meter_distance)
    # Comparisons against missing attributes are False, not exceptions.
    assert not match_predicate({"attr": "missing", "op": "eq", "value": "x"}, f, empty_loader, shapely_meter_distance)


# --- Logical combinators --------------------------------------------------


def test_all_any_not():
    f = feature(confidence=0.42, status="valid")
    pred = {
        "all": [
            {"attr": "confidence", "op": "lt", "value": 0.6},
            {"attr": "status", "op": "eq", "value": "valid"},
        ]
    }
    assert match_predicate(pred, f, empty_loader, shapely_meter_distance)

    or_pred = {
        "any": [
            {"attr": "confidence", "op": "gt", "value": 0.9},
            {"attr": "status", "op": "eq", "value": "valid"},
        ]
    }
    assert match_predicate(or_pred, f, empty_loader, shapely_meter_distance)

    not_pred = {"not": {"attr": "status", "op": "eq", "value": "invalid"}}
    assert match_predicate(not_pred, f, empty_loader, shapely_meter_distance)


# --- Spatial predicates ---------------------------------------------------


def _ref_loader_returning(refs: list[FakeFeature]):
    def loader(_spec: dict) -> list[FakeFeature]:
        return refs
    return loader


def test_spatial_distance_to_finds_close_road():
    """A lighting point ~10m from a road should pass distance_to <= 50."""
    # Tel Aviv area, 4326. Lighting at (34.7800, 32.0850); road from (34.7799,
    # 32.0850) to (34.7801, 32.0850) — basically right under the lamp.
    lamp = feature(geom_shape=Point(34.7800, 32.0850), fixture_type="street_light")
    road = feature(geom_shape=LineString([(34.7799, 32.0850), (34.7801, 32.0850)]))
    pred = {
        "spatial": {
            "predicate": "distance_to",
            "reference": {"feature_class": "roads_polyline"},
            "operator": "lte",
            "value_m": 50,
        }
    }
    assert match_predicate(pred, lamp, _ref_loader_returning([road]), shapely_meter_distance)


def test_spatial_distance_to_rejects_far_road():
    """A lighting point ~5km from any road should fail distance_to <= 50."""
    lamp = feature(geom_shape=Point(34.7800, 32.0850))
    # ~5km east
    road = feature(geom_shape=LineString([(34.8330, 32.0850), (34.8332, 32.0850)]))
    pred = {
        "spatial": {
            "predicate": "distance_to",
            "reference": {"feature_class": "roads_polyline"},
            "operator": "lte",
            "value_m": 50,
        }
    }
    assert not match_predicate(pred, lamp, _ref_loader_returning([road]), shapely_meter_distance)


def test_spatial_distance_to_with_empty_refs_is_false():
    """A distance_to predicate with no references can't be satisfied."""
    lamp = feature(geom_shape=Point(34.78, 32.085))
    pred = {
        "spatial": {
            "predicate": "distance_to",
            "reference": {"feature_class": "roads_polyline"},
            "operator": "lte",
            "value_m": 50,
        }
    }
    assert not match_predicate(pred, lamp, empty_loader, shapely_meter_distance)


# --- End-to-end: real example rule ---------------------------------------


def test_lighting_near_road_example_against_seeded_features(tmp_path, monkeypatch):
    """The `lighting_near_road.yaml` example should flag a lamp 5km from any
    road while leaving a nearby lamp untouched."""
    from pathlib import Path

    examples_dir = Path(__file__).resolve().parents[1] / "rules" / "examples"
    rules = load_rules_dir(examples_dir)
    lighting_rule = next(r for r in rules if r["id"] == "lighting_near_road")

    near_lamp = feature(
        geom_shape=Point(34.7800, 32.0850),
        fixture_type="street_light",
    )
    far_lamp = feature(
        geom_shape=Point(34.7800, 32.0850),
        fixture_type="street_light",
    )
    # Override far_lamp's geom to actually be far.
    far_lamp.geom_shape = Point(34.8330, 32.0850)
    road = feature(
        geom_shape=LineString([(34.7799, 32.0850), (34.7801, 32.0850)]),
        road_class="local",
    )

    loader = _ref_loader_returning([road])

    assert not match_predicate(lighting_rule["when"], near_lamp, loader, shapely_meter_distance), \
        "Lamp right under the road should NOT match (rule fires when no road within 50m)."
    assert match_predicate(lighting_rule["when"], far_lamp, loader, shapely_meter_distance), \
        "Lamp 5km from any road SHOULD match the rule."


# --- Message templating ---------------------------------------------------


def test_render_message_substitutes_attributes():
    f = feature(id="abc-123", confidence=0.42, status="valid")
    out = render_message("feature {{id}} confidence={{confidence}} status={{status}}", f)
    assert out == "feature abc-123 confidence=0.42 status=valid"


def test_render_message_missing_attribute_renders_empty():
    f = feature(id="abc-123")
    out = render_message("[{{missing}}]", f)
    assert out == "[]"
