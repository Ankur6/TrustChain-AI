from __future__ import annotations

from datetime import datetime, timezone

from .anomaly import SyntheticBaselineAnomalyDetector
from .schemas import (
    AccessRequest,
    ConflictItem,
    Decision,
    DecisionResponse,
    EvidenceItem,
    new_trace_id,
)


class TrustChainDecisionEngine:
    def __init__(self, detector: SyntheticBaselineAnomalyDetector) -> None:
        self.detector = detector

    def evaluate(self, request: AccessRequest) -> DecisionResponse:
        trace_id = new_trace_id()
        evidence: list[EvidenceItem] = []
        conflicts: list[ConflictItem] = []
        missing: list[str] = []
        explanation: list[str] = []

        def add(factor: str, value: object, source: str, assessment: str, note: str) -> str:
            evidence_id = f"ev-{len(evidence) + 1:02d}"
            evidence.append(
                EvidenceItem(
                    evidence_id=evidence_id,
                    factor=factor,
                    observed_value=value,
                    source=source,
                    assessment=assessment,
                    note=note,
                )
            )
            return evidence_id

        identity_id = add(
            "identity_verified", request.identity_verified, "identity-provider",
            "supporting" if request.identity_verified else "failed",
            "Identity-provider verification result.",
        )
        access_id = add(
            "resource_authorized", request.resource_authorized, "access-policy",
            "supporting" if request.resource_authorized else "failed",
            "Whether the user's role is permitted to access this resource.",
        )

        if request.device_security_available and request.device_trust_score is not None:
            device_id = add(
                "device_trust_score", request.device_trust_score, "device-posture-service",
                "supporting" if request.device_trust_score >= 0.75 else "caution",
                "Device trust is an input signal, not proof of identity.",
            )
            device_value = request.device_trust_score
        else:
            device_id = add(
                "device_trust_score", None, "device-posture-service",
                "missing", "Device posture could not be observed; it is not treated as trusted.",
            )
            missing.append("Device security posture")
            device_value = 0.50  # neutral model imputation; missingness lowers evidence confidence

        if request.geo_distance_km is None:
            geo_id = add("geo_distance_km", None, "login-context", "missing", "Location comparison is unavailable.")
            missing.append("Location context")
            geo_value = 5.0
        else:
            geo_value = request.geo_distance_km
            geo_id = add(
                "geo_distance_km", geo_value, "login-context",
                "caution" if geo_value > 500 else "supporting",
                "Distance from the user's expected access location; not a standalone denial reason.",
            )

        if request.network_anomaly_score is None:
            network_id = add(
                "network_anomaly_score", None, "network-telemetry", "missing",
                "Network anomaly telemetry is unavailable.",
            )
            missing.append("Network telemetry")
            network_value = 0.25
        else:
            network_value = request.network_anomaly_score
            network_id = add(
                "network_anomaly_score", network_value, "network-telemetry",
                "caution" if network_value >= 0.65 else "supporting",
                "Normalized telemetry anomaly indicator supplied by the demo event.",
            )

        failed_id = add(
            "failed_logins_24h", request.failed_logins_24h, "authentication-logs",
            "caution" if request.failed_logins_24h >= 5 else "supporting",
            "Failed login count over the preceding 24 hours.",
        )
        add(
            "login_hour", request.login_hour, "identity-provider",
            "caution" if request.login_hour < 5 or request.login_hour > 22 else "supporting",
            "Local login hour; unusual hours require context rather than automatic rejection.",
        )
        add(
            "resource_sensitivity", request.resource_sensitivity, "resource-catalog",
            "high-sensitivity" if request.resource_sensitivity >= 0.8 else "standard-sensitivity",
            "Resource sensitivity adjusts how cautiously unresolved risk is handled; it is not evidence of malicious behavior.",
        )

        if request.identity_verified and request.failed_logins_24h >= 8:
            conflicts.append(
                ConflictItem(
                    conflict_id="cf-01",
                    description="Potential signal tension: the identity provider reports a verified session, while authentication logs show many failed attempts within the same 24-hour window.",
                    evidence_ids=[identity_id, failed_id],
                    handling="Retain both signals and check their timestamps and session linkage. Failed attempts can precede a legitimate login, so this is not proof of account compromise.",
                )
            )

        # Transparent, rule-based policy risk. This is intentionally separate
        # from the Isolation Forest anomaly index.
        policy_risk = 0.0
        policy_risk += min(request.failed_logins_24h * 4.0, 24.0)
        policy_risk += 20.0 if geo_value > 500 else (9.0 if geo_value > 100 else 0.0)
        policy_risk += (1.0 - device_value) * 20.0
        policy_risk += network_value * 25.0
        policy_risk += 6.0 if request.login_hour < 5 or request.login_hour > 22 else 0.0
        policy_risk += request.resource_sensitivity * 8.0
        policy_risk += 5.0 if "Location context" in missing else 0.0
        policy_risk += 7.0 if "Network telemetry" in missing else 0.0
        policy_risk += 8.0 if "Device security posture" in missing else 0.0
        policy_risk = round(min(policy_risk, 100.0), 1)

        model_features = {
            "login_hour": float(request.login_hour),
            "failed_logins_24h": float(request.failed_logins_24h),
            "geo_distance_km": float(geo_value),
            "device_trust_score": float(device_value),
            "network_anomaly_score": float(network_value),
        }
        anomaly_score = self.detector.score(model_features)
        risk_score = round(min(100.0, 0.70 * policy_risk + 0.30 * anomaly_score), 1)

        # Confidence is explicitly an evidence-completeness indicator, not a
        # probability that the decision is correct.
        confidence_score = round(max(20.0, 100.0 - 15.0 * len(missing) - 10.0 * len(conflicts)), 1)

        if not request.identity_verified:
            decision = Decision.DENY
            explanation.append("Identity verification failed; access is denied by the identity policy.")
        elif not request.resource_authorized:
            decision = Decision.DENY
            explanation.append("The access policy does not authorize this user for the requested resource.")
        elif risk_score >= 75:
            decision = Decision.HUMAN_REVIEW
            explanation.append("The combined policy and anomaly risk is high; route this request for human review.")
        elif missing or conflicts or confidence_score < 70 or risk_score >= 40:
            decision = Decision.STEP_UP
            explanation.append("Additional verification is required because evidence is incomplete, conflicting, or risk is elevated.")
        else:
            decision = Decision.ALLOW
            explanation.append("Available evidence satisfies the configured demo policy and no escalation threshold was reached.")

        explanation.extend(
            [
                f"Policy risk index: {policy_risk}/100; ML anomaly index: {anomaly_score}/100.",
                f"Combined risk index: {risk_score}/100. These are heuristic indices, not probabilities.",
                f"Evidence completeness: {confidence_score}/100 based on missing and conflicting evidence.",
            ]
        )
        if missing:
            explanation.append("Missing evidence was kept visible and reduced confidence; it was not fabricated or treated as a trusted observation.")
        if conflicts:
            explanation.append("Conflicting signals were retained in the audit record for follow-up.")

        return DecisionResponse(
            trace_id=trace_id,
            user_id=request.user_id,
            resource=request.resource,
            decision=decision,
            risk_score=risk_score,
            confidence_score=confidence_score,
            confidence_meaning="Evidence completeness indicator; not a probability of correctness.",
            anomaly_score=anomaly_score,
            anomaly_meaning="Relative Isolation Forest anomaly index against a synthetic normal-like demo baseline; not a probability.",
            policy_risk_score=policy_risk,
            evidence=evidence,
            conflicts=conflicts,
            missing_evidence=missing,
            explanation=explanation,
            model_info={
                "algorithm": "IsolationForest",
                "training_data": "2,500 generated normal-like synthetic access events",
                "status": self.detector.status,
                "limitations": "Prototype baseline only; not validated on real organizational traffic.",
            },
            created_at=datetime.now(timezone.utc),
        )
