
from __future__ import annotations

from datetime import datetime, timezone

from .anomaly import SyntheticBaselineAnomalyDetector

from .schemas import (
    AccessRequest,
    ConflictItem,
    Decision,
    DecisionResponse,
    EvidenceItem,
    RiskContribution,
    new_trace_id,
)


class TrustChainDecisionEngine:

    def __init__(
        self,
        detector: SyntheticBaselineAnomalyDetector
    ) -> None:
        self.detector = detector

    def evaluate(self, request: AccessRequest) -> DecisionResponse:

        trace_id = new_trace_id()

        evidence: list[EvidenceItem] = []
        conflicts: list[ConflictItem] = []
        missing: list[str] = []
        explanation: list[str] = []

        # --------------------------------------------------
        # 1. EVIDENCE COLLECTION
        # --------------------------------------------------

        def add(
            factor: str,
            value: object,
            source: str,
            assessment: str,
            note: str
        ) -> str:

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

        # Identity verification

        identity_id = add(
            "identity_verified",
            request.identity_verified,
            "identity-provider",
            "supporting" if request.identity_verified else "failed",
            "Identity-provider verification result.",
        )

        # Resource authorization

        access_id = add(
            "resource_authorized",
            request.resource_authorized,
            "access-policy",
            "supporting" if request.resource_authorized else "failed",
            "Whether the user's role is permitted to access this resource.",
        )

        # --------------------------------------------------
        # 2. DEVICE TRUST EVIDENCE
        # --------------------------------------------------

        if (
            request.device_security_available
            and request.device_trust_score is not None
        ):

            device_value = request.device_trust_score

            device_id = add(
                "device_trust_score",
                device_value,
                "device-posture-service",
                "supporting" if device_value >= 0.75 else "caution",
                "Device trust is an input signal, not proof of identity.",
            )

        else:

            device_value = 0.50

            device_id = add(
                "device_trust_score",
                None,
                "device-posture-service",
                "missing",
                "Device posture could not be observed; it is not treated as trusted.",
            )

            missing.append("Device security posture")

        # --------------------------------------------------
        # 3. GEOLOCATION EVIDENCE
        # --------------------------------------------------

        if request.geo_distance_km is None:

            geo_value = 5.0

            geo_id = add(
                "geo_distance_km",
                None,
                "login-context",
                "missing",
                "Location comparison is unavailable.",
            )

            missing.append("Location context")

        else:

            geo_value = request.geo_distance_km

            geo_id = add(
                "geo_distance_km",
                geo_value,
                "login-context",
                "caution" if geo_value > 500 else "supporting",
                "Distance from the user's expected access location; not a standalone denial reason.",
            )

        # --------------------------------------------------
        # 4. NETWORK EVIDENCE
        # --------------------------------------------------

        if request.network_anomaly_score is None:

            network_value = 0.25

            network_id = add(
                "network_anomaly_score",
                None,
                "network-telemetry",
                "missing",
                "Network anomaly telemetry is unavailable.",
            )

            missing.append("Network telemetry")

        else:

            network_value = request.network_anomaly_score

            network_id = add(
                "network_anomaly_score",
                network_value,
                "network-telemetry",
                "caution" if network_value >= 0.65 else "supporting",
                "Normalized telemetry anomaly indicator supplied by the demo event.",
            )

        # --------------------------------------------------
        # 5. AUTHENTICATION EVIDENCE
        # --------------------------------------------------

        failed_id = add(
            "failed_logins_24h",
            request.failed_logins_24h,
            "authentication-logs",
            "caution" if request.failed_logins_24h >= 5 else "supporting",
            "Failed login count over the preceding 24 hours.",
        )

        login_id = add(
            "login_hour",
            request.login_hour,
            "identity-provider",
            "caution"
            if request.login_hour < 5 or request.login_hour > 22
            else "supporting",
            "Local login hour; unusual hours require context rather than automatic rejection.",
        )

        # --------------------------------------------------
        # 6. RESOURCE SENSITIVITY EVIDENCE
        # --------------------------------------------------

        sensitivity_id = add(
            "resource_sensitivity",
            request.resource_sensitivity,
            "resource-catalog",
            "high-sensitivity"
            if request.resource_sensitivity >= 0.8
            else "standard-sensitivity",
            "Resource sensitivity adjusts how cautiously unresolved risk is handled; it is not evidence of malicious behavior.",
        )

        # --------------------------------------------------
        # 7. CONFLICT DETECTION
        # --------------------------------------------------

        if (
            request.identity_verified
            and request.failed_logins_24h >= 8
        ):

            conflicts.append(
                ConflictItem(
                    conflict_id="cf-01",

                    description=(
                        "Potential signal tension: the identity provider "
                        "reports a verified session, while authentication "
                        "logs show many failed attempts within the same "
                        "24-hour window."
                    ),

                    evidence_ids=[
                        identity_id,
                        failed_id
                    ],

                    handling=(
                        "Retain both signals and check their timestamps "
                        "and session linkage. Failed attempts can precede "
                        "a legitimate login, so this is not proof of "
                        "account compromise."
                    ),
                )
            )

        # --------------------------------------------------
        # 8. EXPLAINABLE POLICY RISK BREAKDOWN
        # --------------------------------------------------

        risk_breakdown: list[RiskContribution] = [

            RiskContribution(
                factor="failed_logins_24h",

                contribution=min(
                    request.failed_logins_24h * 4.0,
                    24.0
                ),

                evidence_id=failed_id,

                explanation=(
                    "Risk contribution from failed login attempts."
                ),
            ),

            RiskContribution(
                factor="geo_distance_km",

                contribution=(
                    20.0 if geo_value > 500
                    else 9.0 if geo_value > 100
                    else 0.0
                ),

                evidence_id=geo_id,

                explanation=(
                    "Risk contribution from geographic distance."
                ),
            ),

            RiskContribution(
                factor="device_trust_score",

                contribution=(1.0 - device_value) * 20.0,

                evidence_id=device_id,

                explanation=(
                    "Risk contribution from device trust score."
                ),
            ),

            RiskContribution(
                factor="network_anomaly_score",

                contribution=network_value * 25.0,

                evidence_id=network_id,

                explanation=(
                    "Risk contribution from network anomaly."
                ),
            ),

            RiskContribution(
                factor="login_hour",

                contribution=(
                    6.0
                    if request.login_hour < 5
                    or request.login_hour > 22
                    else 0.0
                ),

                evidence_id=login_id,

                explanation=(
                    "Risk contribution from unusual login hours."
                ),
            ),

            RiskContribution(
                factor="resource_sensitivity",

                contribution=request.resource_sensitivity * 8.0,

                evidence_id=sensitivity_id,

                explanation=(
                    "Additional caution for sensitive resources."
                ),
            ),

            RiskContribution(
                factor="missing_location_context",

                contribution=(
                    5.0
                    if "Location context" in missing
                    else 0.0
                ),

                evidence_id=geo_id,

                explanation=(
                    "Penalty for unavailable location evidence."
                ),
            ),

            RiskContribution(
                factor="missing_network_telemetry",

                contribution=(
                    7.0
                    if "Network telemetry" in missing
                    else 0.0
                ),

                evidence_id=network_id,

                explanation=(
                    "Penalty for unavailable network evidence."
                ),
            ),

            RiskContribution(
                factor="missing_device_posture",

                contribution=(
                    8.0
                    if "Device security posture" in missing
                    else 0.0
                ),

                evidence_id=device_id,

                explanation=(
                    "Penalty for unavailable device security evidence."
                ),
            ),
        ]

        # Total policy risk

        policy_risk = round(
            min(
                sum(item.contribution for item in risk_breakdown),
                100.0
            ),
            1
        )

        # --------------------------------------------------
        # 9. MACHINE LEARNING ANOMALY DETECTION
        # --------------------------------------------------

        model_features = {

            "login_hour": float(request.login_hour),

            "failed_logins_24h": float(
                request.failed_logins_24h
            ),

            "geo_distance_km": float(geo_value),

            "device_trust_score": float(device_value),

            "network_anomaly_score": float(network_value),
        }

        anomaly_score = self.detector.score(model_features)

        # Combined policy and ML score

        risk_score = round(
            min(
                100.0,
                0.70 * policy_risk
                + 0.30 * anomaly_score
            ),
            1
        )

        # --------------------------------------------------
        # 10. EVIDENCE COMPLETENESS
        # --------------------------------------------------

        confidence_score = round(
            max(
                20.0,
                100.0
                - 15.0 * len(missing)
                - 10.0 * len(conflicts)
            ),
            1
        )

        # --------------------------------------------------
        # 11. ACCESS DECISION
        # --------------------------------------------------

        if not request.identity_verified:

            decision = Decision.DENY

            explanation.append(
                "Identity verification failed; access is denied by the identity policy."
            )

        elif not request.resource_authorized:

            decision = Decision.DENY

            explanation.append(
                "The access policy does not authorize this user for the requested resource."
            )

        elif risk_score >= 75:

            decision = Decision.HUMAN_REVIEW

            explanation.append(
                "The combined policy and anomaly risk is high; route this request for human review."
            )

        elif (
            missing
            or conflicts
            or confidence_score < 70
            or risk_score >= 40
        ):

            decision = Decision.STEP_UP

            explanation.append(
                "Additional verification is required because evidence is incomplete, conflicting, or risk is elevated."
            )

        else:

            decision = Decision.ALLOW

            explanation.append(
                "Available evidence satisfies the configured demo policy and no escalation threshold was reached."
            )

        # --------------------------------------------------
        # 12. EXPLAINABLE DECISION MESSAGES
        # --------------------------------------------------

        explanation.extend([

            (
                f"Policy risk index: {policy_risk}/100; "
                f"ML anomaly index: {anomaly_score}/100."
            ),

            (
                f"Combined risk index: {risk_score}/100. "
                "These are heuristic indices, not probabilities."
            ),

            (
                f"Evidence completeness: {confidence_score}/100 "
                "based on missing and conflicting evidence."
            ),

        ])

        # Explain individual risk contributions

        highest_risks = sorted(
            risk_breakdown,
            key=lambda item: item.contribution,
            reverse=True
        )

        significant_risks = [
            item for item in highest_risks
            if item.contribution > 0
        ]

        if significant_risks:

            explanation.append(
                "Significant policy risk contributors: "
                + ", ".join(
                    f"{item.factor} ({item.contribution:.1f})"
                    for item in significant_risks[:3]
                )
                + "."
            )

        if missing:

            explanation.append(
                "Missing evidence was kept visible and reduced confidence; "
                "it was not fabricated or treated as a trusted observation."
            )

        if conflicts:

            explanation.append(
                "Conflicting signals were retained in the audit record for follow-up."
            )

        # --------------------------------------------------
        # 13. FINAL API RESPONSE
        # --------------------------------------------------

        return DecisionResponse(

            trace_id=trace_id,

            user_id=request.user_id,

            resource=request.resource,

            decision=decision,

            risk_score=risk_score,

            confidence_score=confidence_score,

            confidence_meaning=(
                "Evidence completeness indicator; "
                "not a probability of correctness."
            ),

            anomaly_score=anomaly_score,

            anomaly_meaning=(
                "Relative Isolation Forest anomaly index against "
                "a synthetic normal-like demo baseline; "
                "not a probability."
            ),

            policy_risk_score=policy_risk,

            # New Day 2 field
            risk_breakdown=risk_breakdown,

            evidence=evidence,

            conflicts=conflicts,

            missing_evidence=missing,

            explanation=explanation,

            model_info={

                "algorithm": "IsolationForest",

                "training_data": (
                    "2,500 generated normal-like synthetic access events"
                ),

                "status": self.detector.status,

                "limitations": (
                    "Prototype baseline only; "
                    "not validated on real organizational traffic."
                ),
            },

            created_at=datetime.now(timezone.utc),
        )
