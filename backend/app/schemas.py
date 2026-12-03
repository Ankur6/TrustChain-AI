
from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field, ConfigDict


class Decision(str, Enum):
    ALLOW = "ALLOW"
    STEP_UP = "STEP_UP_VERIFICATION"
    HUMAN_REVIEW = "HUMAN_REVIEW"
    DENY = "DENY"


class AccessRequest(BaseModel):
    """Synthetic access-event fields used by the Day 1 prototype."""

    model_config = ConfigDict(str_strip_whitespace=True)

    user_id: str = Field(default="employee-104", min_length=2, max_length=80)
    resource: str = Field(default="finance/shared-report", min_length=2, max_length=160)

    identity_verified: bool = True
    resource_authorized: bool = True

    device_security_available: bool = True
    device_trust_score: float | None = Field(default=0.95, ge=0, le=1)

    login_hour: int = Field(default=10, ge=0, le=23)
    failed_logins_24h: int = Field(default=0, ge=0, le=100)

    geo_distance_km: float | None = Field(default=4.0, ge=0, le=20000)
    network_anomaly_score: float | None = Field(default=0.05, ge=0, le=1)

    resource_sensitivity: float = Field(default=0.5, ge=0, le=1)


class EvidenceItem(BaseModel):
    evidence_id: str
    factor: str
    observed_value: Any
    source: str
    assessment: str
    note: str


class RiskContribution(BaseModel):
    """Individual contribution to the transparent policy risk index."""

    factor: str
    contribution: float = Field(ge=0, le=100)
    evidence_id: str | None = None
    explanation: str


class ConflictItem(BaseModel):
    conflict_id: str
    description: str
    evidence_ids: list[str]
    handling: str


class DecisionResponse(BaseModel):
    trace_id: str
    user_id: str
    resource: str

    decision: Decision

    risk_score: float
    confidence_score: float

    confidence_meaning: str

    anomaly_score: float
    anomaly_meaning: str

    policy_risk_score: float

    # New Day 2 explainability field
    risk_breakdown: list[RiskContribution]

    evidence: list[EvidenceItem]
    conflicts: list[ConflictItem]
    missing_evidence: list[str]

    explanation: list[str]

    model_info: dict[str, str]

    created_at: datetime


class AuditRecord(BaseModel):
    trace_id: str
    created_at: datetime
    request: AccessRequest
    result: DecisionResponse


class HealthResponse(BaseModel):
    status: str
    service: str
    model_status: str
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


def new_trace_id() -> str:
    return f"tc-{uuid4().hex[:12]}"
