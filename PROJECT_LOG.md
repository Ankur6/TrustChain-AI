# TrustChain AI — Development Log

## Day 1 — 1 December 2026

### Planned outcome
- Architecture and local project skeleton.
- API request/response contracts.
- Synthetic Isolation Forest baseline.
- Explainable starter decision policy.
- Evidence/provenance and in-memory audit trace.
- React web console with demo scenarios.

### Completed in starter repository
- FastAPI app with `/api/health`, `/api/scenarios`, `/api/evaluate`, `/api/demo/{scenario_name}`, and `/api/audits`.
- Four synthetic demo scenarios.
- Isolation Forest trained on generated normal-like synthetic access events.
- Missing-evidence and one explicit conflict rule.
- React dashboard with input form, decision panel, evidence/audit/JSON tabs, and recent audit list.
- Unit tests for core decision behavior.

### Validation to perform locally
- [ ] Backend dependencies installed.
- [ ] `pytest backend/tests -q` passes.
- [ ] `/api/health` returns `status: ok`.
- [ ] Frontend starts at `http://localhost:5173`.
- [ ] All four scenarios return visible decisions.
- [ ] Manual request with missing network and device evidence triggers escalation.
- [ ] Confirm API errors are visible in the interface.

### Known Day 1 limitations
- Generated demo baseline only; no real dataset has been trained or evaluated.
- Confidence means evidence completeness only.
- Risk and anomaly outputs are heuristic/relative indices, not probabilities.
- Audit records are memory-only and are lost on restart.
- No live enterprise identity, endpoint, or network integrations.
