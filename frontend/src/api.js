const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(`API ${response.status}: ${detail || response.statusText}`);
  }
  return response.json();
}

export const api = {
  health: () => request('/api/health'),
  scenarios: () => request('/api/scenarios'),
  evaluate: (payload) => request('/api/evaluate', { method: 'POST', body: JSON.stringify(payload) }),
  demo: (name) => request(`/api/demo/${name}`, { method: 'POST' }),
  audits: () => request('/api/audits'),
};
