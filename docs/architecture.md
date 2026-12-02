# TrustChain AI — Day 1 Architecture

## Product goal

Build a self-auditing access-decision prototype. For every access request, the service should retain the evidence it used, identify unavailable or conflicting evidence, evaluate explicit policy constraints, calculate transparent risk indicators, and emit a machine-readable decision trace.

## Day 1 architecture

```mermaid
flowchart TD
    U[React decision console] -->|POST /api/evaluate| API[FastAPI service]
    U -->|POST /api/demo scenario| API
    API --> V[Request validation - Pydantic]
    V --> E[Evidence builder and provenance labels]
    E --> C[Conflict and missing-evidence checks]
    E --> P[Policy risk rules]
    E --> M[Isolation Forest anomaly index]
    P --> D[Decision and escalation policy]
    M --> D
    C --> D
    D --> X[Explanation and JSON decision trace]
    X --> A[In-memory audit store]
    X --> U
```

## Decision flow

1. Validate event fields and numeric ranges.
2. Record each input as evidence with an ID, source label, observed value, and assessment.
3. Explicitly mark unavailable fields as missing. The prototype uses neutral imputation only for the ML feature vector; it never writes the imputed value as an observation.
4. Detect a starter set of explainable signal tensions (for example, a verified session alongside an unusually high failed-login count). The latter can precede a legitimate login, so it is a review cue, not proof of compromise.
5. Calculate a rule-based policy risk index and a separate Isolation Forest anomaly index.
6. Combine those indices using the documented Day 1 weights: 70% policy risk and 30% ML anomaly index.
7. Apply hard policy gates first, then escalation thresholds.
8. Save the request and complete response as an audit record for the current API process.

## Day 1 scoring notes

- `anomaly_score` is a relative index from 0 to 100 based on an Isolation Forest trained on 2,500 generated normal-like synthetic events. It is **not a probability** and is not validated for a real organization.
- `policy_risk_score` is a transparent heuristic from fixed rules. We will document and tune the weights using controlled validation scenarios.
- `risk_score = 0.70 * policy_risk_score + 0.30 * anomaly_score` is a prototype index, not a calibrated probability of compromise.
- `confidence_score` is currently an evidence-completeness indicator. It falls when evidence is missing or conflicts exist; it is **not a probability that the decision is correct**.
- Identity failure and explicit resource-policy denial are hard deny gates. High combined risk routes to human review. Missing/conflicting evidence or moderate risk routes to step-up verification.

## Provenance model

Every evidence item records:

- a trace-local evidence ID;
- the factor name;
- the observed value (or `null` if missing);
- the named source system (for example, `identity-provider`, `authentication-logs`, `network-telemetry`);
- an assessment label; and
- a plain-language note describing how the signal is used.

The Day 1 prototype trusts supplied source labels; it does not yet authenticate source systems or cryptographically sign evidence. These are later engineering tasks.

## Day 1 limitations and security boundaries

- Demo scenarios and model training data are synthetic.
- Audit records are held in memory and disappear when the backend process restarts.
- No live identity provider, endpoint agent, SIEM, or enterprise network is connected.
- There is no user authentication or multi-tenant isolation in the prototype.
- Do not connect this prototype to real access-control infrastructure or use it to make real employee decisions.
- The API should run locally for the hackathon demo until authentication, durable storage, validation, and security review are implemented.

## Next increments

- Day 2: add a documented dataset adapter and repeatable model evaluation; store model metadata and baseline version.
- Day 3: persist audit records, add evidence graph visualization and richer contradiction rules.
- Day 4: implement verified-outcome capture and calibration reports; preserve history rather than silently changing past traces.
- Day 5: add API tests, UI polish, failure handling, and demo scripts.
