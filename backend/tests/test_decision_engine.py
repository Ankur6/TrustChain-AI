from app.anomaly import SyntheticBaselineAnomalyDetector
from app.decision_engine import TrustChainDecisionEngine
from app.demo_data import SCENARIOS
from app.schemas import AccessRequest, Decision


def build_engine() -> TrustChainDecisionEngine:
    return TrustChainDecisionEngine(SyntheticBaselineAnomalyDetector())


def test_normal_demo_is_allow_or_step_up_not_deny() -> None:
    result = build_engine().evaluate(SCENARIOS["normal"])
    assert result.decision in {Decision.ALLOW, Decision.STEP_UP}
    assert 0 <= result.risk_score <= 100
    assert result.trace_id.startswith("tc-")


def test_unauthorized_resource_is_denied() -> None:
    result = build_engine().evaluate(SCENARIOS["unauthorized"])
    assert result.decision == Decision.DENY


def test_missing_evidence_is_visible_and_lowers_completeness() -> None:
    result = build_engine().evaluate(SCENARIOS["missing_evidence"])
    assert "Device security posture" in result.missing_evidence
    assert "Location context" in result.missing_evidence
    assert "Network telemetry" in result.missing_evidence
    assert result.confidence_score < 100
    assert result.decision == Decision.STEP_UP


def test_verified_session_with_many_failed_logins_creates_conflict() -> None:
    request = AccessRequest(failed_logins_24h=10)
    result = build_engine().evaluate(request)
    assert len(result.conflicts) == 1
    assert "failed attempts" in result.conflicts[0].description
