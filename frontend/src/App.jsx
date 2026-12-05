import { useEffect, useMemo, useState } from 'react';
import {
  Activity, AlertTriangle, ArrowDownRight, ArrowUpRight, BadgeCheck,
  CircleHelp, Clock3, FileJson, Fingerprint, GitBranch, LockKeyhole,
  Network, RefreshCw, Shield, ShieldAlert, ShieldCheck, Siren,
} from 'lucide-react';
import { api } from './api';

const initialForm = {
  user_id: 'employee-104',
  resource: 'finance/shared-report',
  identity_verified: true,
  resource_authorized: true,
  device_security_available: true,
  device_trust_score: '0.97',
  login_hour: '10',
  failed_logins_24h: '0',
  geo_distance_km: '4.5',
  network_anomaly_score: '0.03',
  resource_sensitivity: '0.45',
};

const decisionLabels = {
  ALLOW: 'Access allowed',
  STEP_UP_VERIFICATION: 'Step-up verification',
  HUMAN_REVIEW: 'Human review required',
  DENY: 'Access denied',
};

function numberOrNull(value) {
  return value === '' || value === null || value === undefined ? null : Number(value);
}

function toPayload(form) {
  return {
    ...form,
    device_trust_score: form.device_security_available ? numberOrNull(form.device_trust_score) : null,
    login_hour: Number(form.login_hour),
    failed_logins_24h: Number(form.failed_logins_24h),
    geo_distance_km: numberOrNull(form.geo_distance_km),
    network_anomaly_score: numberOrNull(form.network_anomaly_score),
    resource_sensitivity: Number(form.resource_sensitivity),
  };
}

function StatusPill({ children, tone = 'neutral' }) {
  return <span className={`pill ${tone}`}>{children}</span>;
}

function Metric({ label, value, suffix = '/100', icon: Icon, tone = '' }) {
  return (
    <div className="metric-card">
      <div className="metric-top"><span>{label}</span><Icon size={16} /></div>
      <div className={`metric-value ${tone}`}>{value}<small>{suffix}</small></div>
    </div>
  );
}

function App() {
  const [form, setForm] = useState(initialForm);
  const [result, setResult] = useState(null);
  const [audits, setAudits] = useState([]);
  const [health, setHealth] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [activeTab, setActiveTab] = useState('evidence');
  const [activePage, setActivePage] = useState('console');
  const [refreshing, setRefreshing] = useState(false);
  const [refreshMessage, setRefreshMessage] = useState('');
  const [copyStatus, setCopyStatus] = useState('');

  const decisionTone = useMemo(() => {
    if (!result) return 'neutral';
    if (result.decision === 'ALLOW') return 'good';
    if (result.decision === 'DENY' || result.decision === 'HUMAN_REVIEW') return 'bad';
    return 'warn';
  }, [result]);

  async function refreshHealth() {
    try {
      setHealth(await api.health());
      return true;
    } catch {
      setHealth(null);
      return false;
    }
  }

  async function refreshAudits() {
    try {
      const records = await api.audits();
      setAudits(Array.isArray(records) ? records : []);
      return true;
    } catch {
      return false;
    }
  }

  async function refreshAll() {
    if (refreshing) return;
    setRefreshing(true);
    setRefreshMessage('');

    const [healthOk, auditsOk] = await Promise.all([
      refreshHealth(),
      refreshAudits(),
    ]);

    if (healthOk && auditsOk) {
      setRefreshMessage(`Updated ${new Date().toLocaleTimeString()}`);
    } else if (healthOk) {
      setRefreshMessage('API online; audit records could not refresh');
    } else {
      setRefreshMessage('Could not reach the API');
    }
    setRefreshing(false);
  }

  useEffect(() => {
    refreshHealth();
    refreshAudits();
  }, []);

  function update(key, value) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  async function evaluate(payload = toPayload(form)) {
    setBusy(true);
    setError('');
    try {
      const data = await api.evaluate(payload);
      setResult(data);
      setCopyStatus('');
      setActivePage('console');
      setActiveTab('evidence');
      await refreshAudits();
    } catch (err) {
      setError(`${err.message}. Confirm the FastAPI backend is running on port 8000.`);
    } finally {
      setBusy(false);
    }
  }

  async function runDemo(name) {
    setBusy(true);
    setError('');
    try {
      const scenarios = await api.scenarios();
      const selected = scenarios[name];
      setForm({
        ...initialForm,
        ...selected,
        device_trust_score: selected.device_trust_score ?? '',
        geo_distance_km: selected.geo_distance_km ?? '',
        network_anomaly_score: selected.network_anomaly_score ?? '',
        login_hour: String(selected.login_hour),
        failed_logins_24h: String(selected.failed_logins_24h),
        resource_sensitivity: String(selected.resource_sensitivity),
      });
      const data = await api.demo(name);
      setResult(data);
      setCopyStatus('');
      setActivePage('console');
      setActiveTab('evidence');
      await refreshAudits();
    } catch (err) {
      setError(`${err.message}. Confirm the FastAPI backend is running on port 8000.`);
    } finally {
      setBusy(false);
    }
  }

  
function legacyCopyText(text) {
  let textArea;

  try {
    textArea = document.createElement('textarea');
    textArea.value = text;
    textArea.setAttribute('readonly', '');
    textArea.setAttribute('aria-hidden', 'true');
    textArea.style.position = 'fixed';
    textArea.style.left = '-9999px';
    textArea.style.top = '0';
    textArea.style.opacity = '0';

    document.body.appendChild(textArea);
    textArea.focus();
    textArea.select();
    textArea.setSelectionRange(0, textArea.value.length);

    return document.execCommand('copy');
  } catch (err) {
    console.warn('Legacy clipboard copy failed:', err);
    return false;
  } finally {
    if (textArea?.parentNode) {
      textArea.parentNode.removeChild(textArea);
    }
  }
}

async function copyTrace() {
  if (!result) {
    setCopyStatus('No decision trace to copy');
    return;
  }

  const jsonText = JSON.stringify(result, null, 2);
  setCopyStatus('Copying…');
  setError('');

  // Try the synchronous fallback during the original button click. This helps
  // when the browser blocks or rejects the asynchronous Clipboard API.
  const copiedWithFallback = legacyCopyText(jsonText);

  if (copiedWithFallback) {
    setCopyStatus('Copied!');
    return;
  }

  try {
    if (!navigator.clipboard?.writeText || !window.isSecureContext) {
      throw new Error('Clipboard API is unavailable in this browser context.');
    }

    await navigator.clipboard.writeText(jsonText);
    setCopyStatus('Copied!');
  } catch (err) {
    console.error('Copy trace failed:', err);
    setCopyStatus('Copy failed');
    setError(
      'The browser blocked clipboard access. You can still select the JSON trace and copy it manually.'
    );
  }
}


  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand"><div className="brand-mark"><Shield size={21} /></div><div><strong>TrustChain</strong><span>AI DECISION INTELLIGENCE</span></div></div>
        <div className="workspace-label">WORKSPACE</div>
        <button
          type="button"
          className={`nav-item ${activePage === 'console' ? 'active' : ''}`}
          onClick={() => setActivePage('console')}
          aria-current={activePage === 'console' ? 'page' : undefined}
          title="Open decision console"
        >
          <Activity size={17} aria-hidden="true" /> <span>Decision console</span>
        </button>
        <button
          type="button"
          className={`nav-item ${activePage === 'audits' ? 'active' : ''}`}
          onClick={() => setActivePage('audits')}
          aria-current={activePage === 'audits' ? 'page' : undefined}
          title="Open audit records"
        >
          <FileJson size={17} aria-hidden="true" /> <span>Audit records</span> <span className="nav-count">{audits.length}</span>
        </button>
        <div className="sidebar-bottom">
          <div className="api-status"><span className={`status-dot ${health ? 'online' : ''}`} /><div><b>{health ? 'API connected' : 'API disconnected'}</b><small>{health?.model_status || 'Waiting for backend'}</small></div></div>
          <div className="prototype-note">HACKATHON PROTOTYPE<br/>Synthetic data • Local development</div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div>
            <div className="eyebrow">SECURITY OPERATIONS / ACCESS GOVERNANCE</div>
            <h1>{activePage === 'audits' ? 'Audit records' : 'Decision console'}</h1>
            <p>{activePage === 'audits' ? 'Review decision history and open a machine-readable trace.' : 'Evaluate access requests with traceable evidence and policy-aware AI signals.'}</p>
          </div>
          <div className="topbar-right">
            <StatusPill tone={health ? 'good' : 'warn'}>{health ? 'SYSTEM ONLINE' : 'API OFFLINE'}</StatusPill>
            <button
              type="button"
              className="icon-button"
              onClick={refreshAll}
              disabled={refreshing}
              title="Refresh API status and audit records"
              aria-label="Refresh API status and audit records"
            >
              <RefreshCw size={17} className={refreshing ? 'spin' : ''} aria-hidden="true" />
            </button>
            <span className="refresh-feedback" role="status" aria-live="polite">{refreshing ? 'Refreshing…' : refreshMessage}</span>
          </div>
        </header>

        {error && <div className="error-banner"><AlertTriangle size={17}/><span>{error}</span><button type="button" onClick={() => setError('')}>Dismiss</button></div>}

        {activePage === 'audits' ? (
          <section className="panel audit-page-panel">
            <div className="panel-heading">
              <div>
                <span className="section-kicker">DECISION HISTORY</span>
                <h2>All audit records</h2>
              </div>
              <button type="button" className="text-button" onClick={refreshAll} disabled={refreshing}>
                <RefreshCw size={13} className={refreshing ? 'spin' : ''} aria-hidden="true" />
                {refreshing ? 'Refreshing…' : 'Refresh records'}
              </button>
            </div>
            {audits.length ? (
              <div className="audit-history-list">
                {audits.map((row) => {
                  const decision = row.result?.decision || 'UNKNOWN';
                  const tone = decision === 'ALLOW' ? 'good' : decision === 'DENY' || decision === 'HUMAN_REVIEW' ? 'bad' : 'warn';
                  return (
                    <div className="audit-history-row" key={row.trace_id}>
                      <span className="recent-icon"><Clock3 size={15} aria-hidden="true" /></span>
                      <div className="audit-history-copy">
                        <strong>{row.request?.user_id || 'Unknown user'}</strong>
                        <small>{row.request?.resource || 'Resource not recorded'}</small>
                        <small>{row.trace_id} · {row.created_at ? new Date(row.created_at).toLocaleString() : 'Time unavailable'}</small>
                      </div>
                      <StatusPill tone={tone}>{decision.replaceAll('_', ' ')}</StatusPill>
                      <button
                        type="button"
                        className="text-button"
                        disabled={!row.result}
                        onClick={() => {
                          setResult(row.result);
                          setCopyStatus('');
                          setActiveTab('json');
                          setActivePage('console');
                        }}
                        title="Open this decision trace"
                      >
                        View trace
                      </button>
                    </div>
                  );
                })}
              </div>
            ) : (
              <div className="no-audits">No audit records are available. Run a scenario or refresh the records.</div>
            )}
          </section>
        ) : (
          <>
        <section className="scenario-strip">
          <div><span className="section-kicker">QUICK SIMULATIONS</span><strong>Run a scenario</strong></div>
          <div className="scenario-actions">
            <button onClick={() => runDemo('normal')} disabled={busy}><ShieldCheck size={16}/> Normal access</button>
            <button onClick={() => runDemo('suspicious')} disabled={busy}><Siren size={16}/> Suspicious activity</button>
            <button onClick={() => runDemo('missing_evidence')} disabled={busy}><CircleHelp size={16}/> Missing evidence</button>
            <button onClick={() => runDemo('unauthorized')} disabled={busy}><LockKeyhole size={16}/> Unauthorized</button>
          </div>
        </section>

        <div className="content-grid">
          <section className="panel request-panel">
            <div className="panel-heading"><div><span className="section-kicker">INPUT / EVENT CONTEXT</span><h2>Access request</h2></div><span className="step-label">01 / INGEST</span></div>
            <div className="form-grid">
              <label className="field full"><span>User ID</span><input value={form.user_id} onChange={(e) => update('user_id', e.target.value)} /></label>
              <label className="field full"><span>Requested resource</span><input value={form.resource} onChange={(e) => update('resource', e.target.value)} /></label>
              <div className="field full"><span>Identity verified</span><button className={`toggle ${form.identity_verified ? 'on' : ''}`} onClick={() => update('identity_verified', !form.identity_verified)} type="button"><span/>{form.identity_verified ? 'Verified' : 'Not verified'}</button></div>
              <div className="field full"><span>Resource authorized</span><button className={`toggle ${form.resource_authorized ? 'on' : ''}`} onClick={() => update('resource_authorized', !form.resource_authorized)} type="button"><span/>{form.resource_authorized ? 'Authorized' : 'Not authorized'}</button></div>
              <div className="field full"><span>Device posture available</span><button className={`toggle ${form.device_security_available ? 'on' : ''}`} onClick={() => update('device_security_available', !form.device_security_available)} type="button"><span/>{form.device_security_available ? 'Available' : 'Unavailable'}</button></div>
              <label className="field"><span>Device trust <small>0–1</small></span><input type="number" min="0" max="1" step="0.01" disabled={!form.device_security_available} value={form.device_trust_score} onChange={(e) => update('device_trust_score', e.target.value)} /></label>
              <label className="field"><span>Login hour <small>0–23</small></span><input type="number" min="0" max="23" value={form.login_hour} onChange={(e) => update('login_hour', e.target.value)} /></label>
              <label className="field"><span>Failed logins <small>last 24h</small></span><input type="number" min="0" value={form.failed_logins_24h} onChange={(e) => update('failed_logins_24h', e.target.value)} /></label>
              <label className="field"><span>Geo distance <small>km</small></span><input type="number" min="0" value={form.geo_distance_km} onChange={(e) => update('geo_distance_km', e.target.value)} placeholder="Unknown" /></label>
              <label className="field"><span>Network anomaly <small>0–1</small></span><input type="number" min="0" max="1" step="0.01" value={form.network_anomaly_score} onChange={(e) => update('network_anomaly_score', e.target.value)} placeholder="Unknown" /></label>
              <label className="field"><span>Resource sensitivity <small>0–1</small></span><input type="number" min="0" max="1" step="0.01" value={form.resource_sensitivity} onChange={(e) => update('resource_sensitivity', e.target.value)} /></label>
            </div>
            <div className="form-footer"><span><Fingerprint size={14}/> Data is evaluated locally by your API.</span><button className="primary-button" onClick={() => evaluate()} disabled={busy}>{busy ? 'Evaluating…' : 'Evaluate request'} <ArrowUpRight size={16}/></button></div>
          </section>

          <section className="right-column">
            <div className="panel decision-panel">
              <div className="panel-heading"><div><span className="section-kicker">OUTPUT / POLICY RESULT</span><h2>Decision summary</h2></div><span className="step-label">02 / DECIDE</span></div>
              {!result ? (
                <div className="empty-state"><div className="empty-icon"><GitBranch size={24}/></div><strong>Awaiting an access request</strong><p>Run a quick simulation or submit your own event to generate an auditable decision.</p></div>
              ) : (
                <>
                  <div className={`decision-banner ${decisionTone}`}><div className="decision-symbol">{result.decision === 'ALLOW' ? <ShieldCheck/> : result.decision === 'DENY' ? <ShieldAlert/> : <AlertTriangle/>}</div><div><small>RECOMMENDED ACTION</small><h3>{decisionLabels[result.decision]}</h3><span>Trace ID: {result.trace_id}</span></div></div>
                  <div className="metrics-grid"><Metric label="Risk index" value={result.risk_score.toFixed(1)} icon={Activity} tone={result.risk_score >= 70 ? 'red-text' : result.risk_score >= 40 ? 'amber-text' : 'green-text'}/><Metric label="Evidence completeness" value={result.confidence_score.toFixed(1)} icon={BadgeCheck}/><Metric label="ML anomaly" value={result.anomaly_score.toFixed(1)} icon={Network}/></div>
                  <div className="score-note"><CircleHelp size={14}/> Risk and anomaly values are heuristic indices, not probabilities. Completeness reflects missing/conflicting evidence.</div>
                </>
              )}
            </div>

            {result && <div className="panel detail-panel">
              <div className="tabs"><button className={activeTab === 'evidence' ? 'selected' : ''} onClick={() => setActiveTab('evidence')}>Evidence <span>{result.evidence.length}</span></button><button className={activeTab === 'audit' ? 'selected' : ''} onClick={() => setActiveTab('audit')}>Audit & conflicts <span>{result.conflicts.length}</span></button><button className={activeTab === 'json' ? 'selected' : ''} onClick={() => setActiveTab('json')}>JSON trace</button></div>
              {activeTab === 'evidence' && <div className="evidence-list">{result.evidence.map((item) => <div className="evidence-row" key={item.evidence_id}><div className="evidence-marker"><GitBranch size={14}/></div><div className="evidence-copy"><strong>{item.factor.replaceAll('_', ' ')}</strong><p>{item.note}</p><small>{item.source} · {item.evidence_id}</small></div><StatusPill tone={item.assessment === 'failed' ? 'bad' : item.assessment === 'missing' || item.assessment === 'caution' ? 'warn' : 'good'}>{item.assessment}</StatusPill></div>)}</div>}
              {activeTab === 'audit' && <div className="audit-detail"><div className="audit-block"><h4><AlertTriangle size={15}/> Conflicting evidence ({result.conflicts.length})</h4>{result.conflicts.length ? result.conflicts.map((item) => <div className="conflict-card" key={item.conflict_id}><strong>{item.description}</strong><p>{item.handling}</p><small>Linked: {item.evidence_ids.join(', ')}</small></div>) : <p className="muted">No explicit evidence conflicts detected in this request.</p>}</div><div className="audit-block"><h4><CircleHelp size={15}/> Missing evidence ({result.missing_evidence.length})</h4>{result.missing_evidence.length ? <div className="tag-row">{result.missing_evidence.map((x) => <StatusPill key={x} tone="warn">{x}</StatusPill>)}</div> : <p className="muted">No required signal was marked missing.</p>}</div><div className="audit-block"><h4><FileJson size={15}/> Decision explanation</h4>{result.explanation.map((line, i) => <p className="explanation-line" key={i}>{line}</p>)}</div></div>}
              {activeTab === 'json' && <div className="json-wrap"><div className="json-toolbar"><span>Machine-readable decision trace</span><button
                      type="button"
                      onClick={copyTrace}
                      title={copyStatus === 'Copied!' ? 'JSON copied to clipboard' : 'Copy decision JSON'}
                      aria-label="Copy decision JSON"
                    >
                      {copyStatus || 'Copy JSON'}
                    </button></div><pre>{JSON.stringify(result, null, 2)}</pre></div>}
            </div>}
          </section>
        </div>

        <section className="bottom-grid">
          <div className="panel model-panel"><div className="panel-heading"><div><span className="section-kicker">MODEL CARD / DAY 1</span><h2>Detection baseline</h2></div><StatusPill tone={health ? 'good' : 'warn'}>{health ? 'READY' : 'OFFLINE'}</StatusPill></div><div className="model-info"><div><span>Algorithm</span><b>Isolation Forest</b></div><div><span>Training baseline</span><b>2,500 synthetic events</b></div><div><span>Purpose</span><b>Relative anomaly ranking</b></div><div><span>Validation</span><b>Not yet validated on real data</b></div></div></div>
          <div className="panel audit-list-panel"><div className="panel-heading"><div><span className="section-kicker">LOCAL SESSION / RECENT</span><h2>Recent audit records</h2></div><button type="button" className="text-button" onClick={refreshAll} disabled={refreshing}>{refreshing ? 'Refreshing…' : 'Refresh'} <RefreshCw size={13} className={refreshing ? 'spin' : ''} aria-hidden="true" /></button></div>{audits.length ? <div className="recent-list">{audits.slice(0, 4).map((row) => <div className="recent-row" key={row.trace_id}><span className="recent-icon"><Clock3 size={15}/></span><div><strong>{row.request.user_id}</strong><small>{row.trace_id} · {new Date(row.created_at).toLocaleTimeString()}</small></div><StatusPill tone={row.result.decision === 'ALLOW' ? 'good' : row.result.decision === 'DENY' || row.result.decision === 'HUMAN_REVIEW' ? 'bad' : 'warn'}>{row.result.decision.replaceAll('_', ' ')}</StatusPill></div>)}</div> : <div className="no-audits">No decisions in this API session yet.</div>}</div>
        </section>
        <footer className="footer"><span>TRUSTCHAIN AI · DAY 1 FOUNDATION</span><span><ArrowDownRight size={13}/> Local prototype · Synthetic data only · Not for production access control</span></footer>
          </>
        )}
      </main>
    </div>
  );
}

export default App;
