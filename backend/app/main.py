from __future__ import annotations

from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from .anomaly import SyntheticBaselineAnomalyDetector
from .audit_store import InMemoryAuditStore
from .decision_engine import TrustChainDecisionEngine
from .demo_data import SCENARIOS
from .schemas import AccessRequest, AuditRecord, DecisionResponse, HealthResponse

app = FastAPI(
    title="TrustChain AI API",
    description="Evidence-aware, self-auditing access decision prototype.",
    version="0.1.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5174",
],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

detector = SyntheticBaselineAnomalyDetector()
engine = TrustChainDecisionEngine(detector)
audit_store = InMemoryAuditStore()


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", service="TrustChain AI", model_status=detector.status)


@app.get("/api/scenarios")
def scenarios() -> dict[str, dict]:
    return {name: payload.model_dump() for name, payload in SCENARIOS.items()}


@app.post("/api/evaluate", response_model=DecisionResponse)
def evaluate(payload: AccessRequest) -> DecisionResponse:
    result = engine.evaluate(payload)
    audit_store.add(
        AuditRecord(
            trace_id=result.trace_id,
            created_at=datetime.now(timezone.utc),
            request=payload,
            result=result,
        )
    )
    return result


@app.get("/api/audits", response_model=list[AuditRecord])
def audits(limit: int = Query(default=25, ge=1, le=100)) -> list[AuditRecord]:
    return audit_store.list(limit)


@app.post("/api/demo/{scenario_name}", response_model=DecisionResponse)
def run_demo(scenario_name: str) -> DecisionResponse:
    payload = SCENARIOS.get(scenario_name)
    if payload is None:
        raise HTTPException(status_code=404, detail="Unknown demo scenario")
    return evaluate(payload)
