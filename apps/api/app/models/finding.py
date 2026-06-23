"""`rule_findings` table — one row per rule match.

Per the persistence decision: findings are first-class rows AND any
`set_status` / `set_attribute` actions mutate the target feature in the same
transaction. The finding is the audit trail for that mutation (or, for
`flag` rules, the only record of the match).

The `feature_id` is intentionally a plain UUID (not an FK) because it has to
point to one of three different tables. The DB can't express a polymorphic
FK without extra machinery, and bounded-context referential integrity is
acceptable here — we always look up findings via `feature_class + feature_id`
together.
"""

from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class FindingSeverity(str, enum.Enum):
    info = "info"
    warning = "warning"
    error = "error"


class FeatureClassName(str, enum.Enum):
    """Mirrors the table names of the MVP feature classes."""

    buildings_polygon = "buildings_polygon"
    roads_polyline = "roads_polyline"
    lighting_point = "lighting_point"


class RuleFinding(Base):
    __tablename__ = "rule_findings"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    rule_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    rule_version: Mapped[int] = mapped_column(Integer, nullable=False)
    feature_class: Mapped[FeatureClassName] = mapped_column(
        Enum(FeatureClassName, name="feature_class_name"), nullable=False
    )
    feature_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    severity: Mapped[FindingSeverity] = mapped_column(
        Enum(FindingSeverity, name="finding_severity"), nullable=False
    )
    message: Mapped[str] = mapped_column(String(2048), nullable=False, default="")
    run_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    def __repr__(self) -> str:  # pragma: no cover
        return (
            f"<RuleFinding rule={self.rule_id}@{self.rule_version} "
            f"{self.feature_class.value}:{self.feature_id} "
            f"severity={self.severity.value}>"
        )
