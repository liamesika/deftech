"""Integration tests for API endpoints using FastAPI TestClient."""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    """TestClient fixture for API tests."""
    return TestClient(app)


def test_post_building_roundtrip(client: TestClient):
    """POST a building polygon and GET it back, asserting GeoJSON roundtrip."""
    geojson = {
        "type": "Polygon",
        "coordinates": [[[34.77, 32.08], [34.78, 32.08], [34.78, 32.09], [34.77, 32.09], [34.77, 32.08]]]
    }
    payload = {
        "upload_id": str(uuid.uuid4()),
        "status": "valid",
        "confidence": 0.95,
        "source_date": "2026-05-15",
        "detection_model": "test-model",
        "lia_rules_version": "v1",
        "classification_level": "internal",
        "geometry": geojson,
        "building_type": "residential",
        "height_m": 12.0,
        "floors_est": 3,
    }

    response = client.post("/features/buildings", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["geometry"] == geojson
    assert data["building_type"] == "residential"

    # Now GET it back
    response = client.get("/features/buildings?bbox=34.76,32.07,34.79,32.10")
    assert response.status_code == 200
    buildings = response.json()
    assert len(buildings) == 1
    assert buildings[0]["id"] == data["id"]
    assert buildings[0]["geometry"] == geojson


def test_lighting_near_road_rule_fires(client: TestClient):
    """POST a lighting point far from roads, run rules, assert finding."""
    # First, post a lighting point far away
    geojson = {"type": "Point", "coordinates": [35.0, 32.0]}  # Far location
    payload = {
        "upload_id": str(uuid.uuid4()),
        "status": "valid",
        "confidence": 0.95,
        "source_date": "2026-05-15",
        "detection_model": "test-model",
        "lia_rules_version": "v1",
        "classification_level": "internal",
        "geometry": geojson,
        "fixture_type": "street_light",
        "wattage_est": 100,
    }

    response = client.post("/features/lighting", json=payload)
    assert response.status_code == 200
    lighting_data = response.json()

    # Now run rules
    response = client.post("/rules/run", json={})
    assert response.status_code == 200
    findings = response.json()
    assert len(findings) == 1
    finding = findings[0]
    assert finding["feature_id"] == lighting_data["id"]
    assert finding["rule_id"] == "lighting_near_road"
    assert finding["severity"] == "error"
    assert "street light" in finding["message"]