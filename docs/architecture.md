# TrustChain AI — System Architecture

## 1. Product Goal

TrustChain AI is an evidence-aware access-decision prototype based on Zero Trust principles.

For every access request, the system evaluates available evidence, identifies missing or conflicting signals, applies policy rules, calculates risk indicators, and generates an explainable decision trace.

The system supports four possible outcomes:

- **ALLOW** — Access is permitted.
- **DENY** — Access is rejected by a hard policy rule.
- **STEP_UP_VERIFICATION** — Additional verification is required.
- **HUMAN_REVIEW** — The request requires human assessment.

## 2. System Architecture

```mermaid
flowchart TD
    U[React + Vite Dashboard] -->|API Request| API[FastAPI Backend]
    API --> V[Pydantic Request Validation]
    V --> E[Evidence Builder]
    E --> C[Missing Evidence and Conflict Checks]
    E --> P[Policy Risk Engine]
    E --> M[Isolation Forest Anomaly Detector]
    P --> D[Decision Engine]
    M --> D
    C --> D
    D --> X[Explanation and JSON Decision Trace]
    X --> A[SQLite Audit Store]
    A --> S[Persistent Audit Records]
    X --> U
```

## 3. Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite |
| Backend | Python, FastAPI |
| Request validation | Pydantic |
| Machine learning | Scikit-learn Isolation Forest |
| Data processing | NumPy |
| Audit storage | SQLite |
| API server | Uvicorn |
| Testing | Pytest |

## 4. Decision Flow

1. Receive an access request from the frontend or a demo scenario.
2. Validate request fields and numeric ranges using Pydantic.
3. Build evidence records containing evidence IDs, source labels, observed values, and assessments.
4. Identify missing evidence and possible conflicts between signals.
5. Calculate the policy risk score using transparent rule-based checks.
6. Calculate the anomaly score using the Isolation Forest model.
7. Combine the two risk indicators into a final prototype risk score.
8. Apply hard policy rules and escalation thresholds to determine the decision.
9. Generate an explanation and machine-readable JSON decision trace.
10. Store the request and decision record in SQLite for later audit retrieval.

## 5. Risk Scoring Model

TrustChain AI uses two separate indicators:

- `policy_risk_score`: A rule-based risk index.
- `anomaly_score`: An Isolation Forest anomaly index.

The combined risk score is:

`risk_score = (0.70 × policy_risk_score) + (0.30 × anomaly_score)`

The anomaly detector is trained on 2,500 generated normal-like synthetic access events.

**Important interpretation:**

- Risk scores are prototype indices, not calibrated probabilities.
- The anomaly score does not prove malicious activity.
- The confidence score represents evidence completeness, not the probability that a decision is correct.
- The model has not yet been validated using real organizational traffic.

## 6. Decision Policy

The decision engine applies hard policy checks before risk-based escalation.

| Condition | Outcome |
|---|---|
| Identity verification failure | DENY |
| Explicit resource-policy denial | DENY |
| High combined risk | HUMAN_REVIEW |
| Missing or conflicting evidence | STEP_UP_VERIFICATION |
| Moderate risk | STEP_UP_VERIFICATION |
| Low risk with sufficient evidence | ALLOW |

The system keeps the policy risk and ML anomaly indicators separate in the decision trace to support explainability.

## 7. Evidence and Provenance Model

Each evidence item records:

- Trace-local evidence ID.
- Factor name.
- Observed value, or `null` when missing.
- Named source system.
- Assessment label.
- Plain-language explanation of how the evidence is used.

The prototype records source labels but does not yet authenticate source systems or cryptographically verify evidence. Therefore, provenance labels should not be interpreted as proof of source authenticity.

## 8. Audit Storage

TrustChain AI uses SQLite for persistent audit records.

The audit store:

- Saves access requests and their decision responses.
- Stores decision traces as JSON records.
- Supports retrieval of recent audit records through the API.
- Preserves records across backend restarts.
- Uses a default retrieval limit of 500 records.

The database is stored at:

`backend/trustchain_audit.db`

Audit storage provides a foundation for traceability and review. It is not yet a tamper-proof or cryptographically secured audit system.

## 9. API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Backend health check |
| GET | `/api/scenarios` | List available demo scenarios |
| POST | `/api/evaluate` | Evaluate an access request |
| POST | `/api/demo/{scenario_name}` | Run a predefined scenario |
| GET | `/api/audits?limit=25` | Retrieve recent audit records |

## 10. Demonstration Scenarios

The current prototype supports four scenarios:

1. **Normal Access:** A normal request with sufficient evidence results in ALLOW.
2. **Suspicious Activity:** High risk and conflicting signals result in HUMAN_REVIEW.
3. **Missing Evidence:** Incomplete telemetry results in STEP_UP_VERIFICATION.
4. **Unauthorized Access:** A hard authorization rule results in DENY, even when anomaly risk is low.

These scenarios demonstrate how policy rules, evidence completeness, anomaly detection, and decision outcomes work together.

## 11. Current Limitations and Security Boundaries

- Demo scenarios and model training data are synthetic.
- No live identity provider, endpoint agent, SIEM, or enterprise network is connected.
- Evidence source labels are not cryptographically authenticated.
- No user authentication or multi-tenant isolation is implemented.
- No verified outcome-feedback or model-calibration pipeline is implemented.
- The prototype has not been validated for real organizational access decisions.
- It must not be connected to production access-control infrastructure.

## 12. Future Enhancements

- Validate the model using suitable real-world security datasets.
- Add authenticated evidence sources and cryptographic provenance verification.
- Implement verified decision-outcome feedback and model evaluation.
- Add evidence relationship visualization.
- Integrate with identity providers and security monitoring systems.
- Introduce authentication, authorization, and multi-tenant security controls.
- Improve audit integrity and operational monitoring.

## 13. Conclusion

TrustChain AI demonstrates an evidence-aware access-decision workflow that combines rule-based policy evaluation, machine-learning anomaly detection, explainable decisions, and persistent audit storage.

The prototype demonstrates how missing evidence, conflicting signals, and explicit authorization rules can influence access decisions while preserving a machine-readable record for review.