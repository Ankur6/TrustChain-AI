# TrustChain AI

**Track:** SNH-AI-05 — TrustChain AI: Self-Auditing AI Decision Engine  
**Day 1 build:** React dashboard + FastAPI service + synthetic-baseline Isolation Forest + transparent decision policy.

TrustChain AI is a hackathon prototype for evidence-aware access decisions. It does more than return allow/deny: it lists evidence sources, marks missing information, detects a starter set of conflicting signals, shows separate risk indicators, and creates a JSON decision trace.

> **Prototype notice:** This is not production access-control software. The ML baseline and demo scenarios are synthetic, risk/anomaly values are indices rather than probabilities, and the audit store is in-memory. Never connect this Day 1 version to a real organization's access-control systems.

## Features in this Day 1 version

- Access request form with identity, device, location, network, and resource context.
- Isolation Forest anomaly index trained on 2,500 generated normal-like events.
- Transparent policy risk rules and hard authorization gates.
- Missing-evidence handling that does not represent imputed values as observations.
- Starter signal-tension detector (verified session + unusually high failed-login count), retained as a review cue rather than proof of compromise.
- Decisions: `ALLOW`, `STEP_UP_VERIFICATION`, `HUMAN_REVIEW`, `DENY`.
- Evidence provenance labels and machine-readable JSON decision trace.
- In-memory audit list and four built-in demo scenarios.

## Architecture

See [`docs/architecture.md`](docs/architecture.md) for the workflow, score definitions, assumptions, and limitations.

```text
React (Vite, port 5173)
        |
        | HTTP / JSON
        v
FastAPI (port 8000)
  |-- Pydantic request validation
  |-- Evidence builder + provenance
  |-- Conflict / missing-evidence checks
  |-- Isolation Forest anomaly index
  |-- Transparent policy and decision engine
  `-- In-memory audit store
```

## Requirements

- Python 3.11 or later (Python 3.13 is suitable if compatible wheels are available)
- Node.js 20 or later and npm
- VS Code (recommended editor)

## Setup in VS Code (Windows PowerShell)

Open the project folder `trustchain-ai` in VS Code. Open two integrated terminals.

### Terminal 1 — backend

```powershell
cd backend
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn app.main:app --reload --app-dir . --port 8000
```

If PowerShell blocks activation, run this once in the current terminal, then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Backend checks:

- Health: http://localhost:8000/api/health
- Interactive API docs: http://localhost:8000/docs
- Scenarios: http://localhost:8000/api/scenarios

### Terminal 2 — frontend

```powershell
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite, normally http://localhost:5173.

## Setup on macOS / Linux

### Terminal 1 — backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn app.main:app --reload --app-dir . --port 8000
```

### Terminal 2 — frontend

```bash
cd frontend
npm install
npm run dev
```

## Run tests

From the repository root, activate the backend virtual environment first, then run:

```bash
python -m pytest -q
```

## Try  the demo

1. Start both servers.
2. Open the React dashboard.
3. Choose **Normal access**, **Suspicious activity**, **Missing evidence**, or **Unauthorized**.
4. Inspect the decision summary, Evidence tab, Audit & conflicts tab, and JSON trace.
5. Submit a changed request and compare how the decision changes.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Backend and model status |
| GET | `/api/scenarios` | Return built-in synthetic scenarios |
| POST | `/api/evaluate` | Evaluate a supplied access request |
| POST | `/api/demo/{scenario_name}` | Evaluate a built-in scenario |
| GET | `/api/audits?limit=25` | Return recent in-memory audit records |

## Third-party technology disclosure

Disclose these in the hackathon submission and README as applicable:

- Python, FastAPI, Pydantic, Uvicorn
- scikit-learn (Isolation Forest), NumPy
- React, React DOM, Vite, Lucide React
- Generated synthetic events used to initialize the Day 1 anomaly detector; no external dataset is used by this initial build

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
