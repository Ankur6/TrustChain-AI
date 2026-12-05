# TrustChain AI — Self-Auditing AI Decision Engine

**Hackathon Track:** SNH-AI-05 — TrustChain AI  
**Project Type:** AI-powered web application  
**Status:** Working hackathon prototype

## 1. Overview

TrustChain AI is an evidence-aware access decision system designed to make AI-assisted security decisions more transparent and auditable.

Instead of returning only an allow-or-deny result, the system records the evidence used, identifies missing or conflicting signals, calculates separate policy and anomaly risk indicators, and generates an explainable JSON decision trace.

The goal is to make each decision easier to inspect, understand, and review.

## 2. Problem Statement

AI-assisted security systems can produce decisions without giving administrators enough information to understand why a decision was made.

This creates challenges:
- Limited visibility into the evidence behind decisions.
- Missing or conflicting information.
- Difficulty reviewing suspicious access requests.
- Insufficient traceability for auditing decisions.

## 3. Proposed Solution

TrustChain AI combines:
- Evidence collection and provenance labels.
- Missing-evidence detection.
- Explainable signal-conflict detection.
- Rule-based policy risk scoring.
- Machine-learning anomaly scoring.
- Decision explanations and JSON audit traces.

The system evaluates access requests and returns one of four outcomes:

| Decision | Meaning |
|---|---|
| ALLOW | Access satisfies the configured checks |
| DENY | A hard authorization or identity rule blocks access |
| STEP_UP_VERIFICATION | Additional verification is required |
| HUMAN_REVIEW | The request needs human investigation |

## 4. Key Features

1. **Evidence tracking:** Records evidence IDs, observed values, source labels and assessments.
2. **Missing evidence detection:** Identifies unavailable device, location and network information.
3. **Conflict detection:** Flags potentially conflicting signals for further review.
4. **Policy risk engine:** Calculates a transparent rule-based risk index.
5. **ML anomaly detection:** Uses an Isolation Forest baseline trained on generated synthetic normal-like events.
6. **Decision explanation:** Provides a human-readable explanation for the result.
7. **JSON decision trace:** Produces a structured record containing the request, evidence, risk breakdown and decision.
8. **Audit records:** Displays recent decisions and their associated traces while the backend process is running.
9. **Interactive dashboard:** Allows users to evaluate requests and run four demonstration scenarios.

## 5. System Architecture

```text
React + Vite Frontend
        |
        | HTTP / JSON
        v
FastAPI Backend
        |
        v
Pydantic Request Validation
        |
        v
Evidence Collection
        |
        +------ Missing Evidence Detection
        |
        +------ Conflict Detection
        |
        +------ Policy Risk Calculation
        |
        +------ Isolation Forest Anomaly Scoring
        |
        v
Decision and Escalation Engine
        |
        v
Explanation + JSON Decision Trace
        |
        v
In-Memory Audit Store
        |
        v
React Dashboard
```

## 6. Technology Stack

**Frontend**
- React
- JavaScript
- Vite
- CSS
- Lucide React

**Backend**
- Python
- FastAPI
- Pydantic
- Uvicorn

**Machine Learning and Data Processing**
- Scikit-learn
- Isolation Forest
- NumPy

## 7. Risk Scoring Approach

The prototype combines two separate indicators:

- Policy risk score: calculated using explicit rule-based contributions.
- Anomaly score: generated using the Isolation Forest baseline.

The combined risk index is:

`risk_score = (0.70 × policy_risk_score) + (0.30 × anomaly_score)`

These are heuristic indices, not calibrated probabilities.

The confidence score currently represents evidence completeness. It does not represent the probability that a decision is correct.

## 8. Demonstration Scenarios

The application includes four built-in scenarios:

| Scenario | Demonstrated decision |
|---|---|
| Normal access | ALLOW |
| Suspicious activity | HUMAN_REVIEW |
| Missing evidence | STEP_UP_VERIFICATION |
| Unauthorized access | DENY |

These scenarios use synthetic demonstration inputs.

## 9. API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Check backend status |
| GET | `/api/scenarios` | Retrieve demo scenarios |
| POST | `/api/evaluate` | Evaluate an access request |
| POST | `/api/demo/{scenario_name}` | Run a built-in scenario |
| GET | `/api/audits?limit=25` | Retrieve recent audit records |

Interactive API documentation is available at `/docs` when the backend is running.

## 10. Project Setup

### Requirements

- Python 3.11 or later
- Node.js 20 or later
- npm
- VS Code

### Backend — Windows PowerShell

Open a terminal in the project root:

```powershell
cd backend
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --app-dir . --port 8000
```

### Frontend — New Terminal

```powershell
cd frontend
npm install
npm run dev
```

Open the local frontend URL printed by Vite, normally:

`http://localhost:5173`

### Backend API checks

- Health: `http://127.0.0.1:8000/api/health`
- API documentation: `http://127.0.0.1:8000/docs`
- Scenarios: `http://127.0.0.1:8000/api/scenarios`

## 11. Testing

Run backend tests from the backend directory:

```powershell
python -m pytest -v
```

The project previously passed a seven-test backend run. Re-run the tests against the final submitted version and record the result.

Also demonstrate all four scenarios through the frontend.

## 12. Limitations and Future Scope

This is a hackathon prototype, not production access-control software.

Current limitations:
- Model training and demonstration scenarios use synthetic data.
- The anomaly model has not been validated on real organizational traffic.
- Audit records are stored in memory and are lost when the backend restarts.
- Evidence source labels are recorded but not cryptographically authenticated.
- No live enterprise identity provider, SIEM or endpoint security integration is connected.
- Outcome-based feedback, calibration and automated error attribution are not implemented in this version.
- The system has no production-grade authentication or multi-tenant isolation.

## Try  the demo
Potential future improvements:
- Persistent audit storage.
- Cryptographic evidence integrity and provenance verification.
- Outcome feedback and decision-quality evaluation.
- Evidence relationship visualization.
- Real-world dataset validation.
- Enterprise identity and security integrations.

**Do not connect this prototype to real organizational access-control systems or use it to make real employee access decisions.**

## 13. Third-Party Technologies and Originality

The project uses open-source technologies including React, FastAPI, Pydantic, Uvicorn, Scikit-learn and NumPy.

The Isolation Forest implementation uses generated synthetic training events. No claim is made that these third-party frameworks or algorithms were developed by this project.

Any reused code, assets, libraries or external services should be disclosed accurately in the final submission.

## 14. Project Objective

Record exact installed versions after setup (`pip freeze` and `npm list --depth=0`) before final submission. Do not claim a third-party tool, model, dataset, or API was developed by the team.

## Originality and development log

This repository is a new implementation scaffold for the hackathon. Keep a development log of your own design decisions, code changes, tests, and demo results. If you reuse any prior code or assets, document that reuse and the modifications made. Do not invent evaluation results; run and record measurements from the final build.

## Suggested Git workflow

```bash
git init
git add .
git commit -m "Day 1: establish  TrustChain AI architecture and prototype"
```

Add a remote repository only after creating it under your own account. Keep API keys and `.env` files out of Git.
TrustChain AI aims to demonstrate how AI-assisted access decisions can become more transparent through evidence tracking, conflict detection, explainable risk indicators and structured audit traces.
