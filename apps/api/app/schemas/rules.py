"""Pydantic schemas for the rules engine API."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


FeatureClassNameLiteral = Literal[
    "buildings_polygon", "roads_polyline", "lighting_point"
]
SeverityLiteral = Literal["info", "warning", "error"]


class RuleFindingRead(BaseModel):
    """A single rule finding as returned by /rules/run."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    rule_id: str
    rule_version: int
    feature_class: FeatureClassNameLiteral
    feature_id: uuid.UUID
    severity: SeverityLiteral
    message: str
    created_at: datetime


class RulesRunRequest(BaseModel):
    """Optional knobs for /rules/run. If omitted, the server uses defaults."""

    rules_dir: str | None = Field(
        default=None,
        description=(
            "Path to a directory of rule YAML files. Defaults to the "
            "server-side `rules/examples` directory."
        ),
    )


class RulesRunResponse(BaseModel):
    """Summary of one rules-engine run."""

    rules_loaded: int
    findings_count: int
    findings: list[RuleFindingRead]
