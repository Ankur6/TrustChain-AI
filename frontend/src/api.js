
const API_BASE = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

/**
 * Common API request handler
 */
async function request(path, options = {}) {
  try {
    const response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers: {
        Accept: "application/json",
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...(options.headers || {}),
      },
    });

    const contentType = response.headers.get("content-type") || "";

    let data;

    if (contentType.includes("application/json")) {
      data = await response.json();
    } else {
      data = await response.text();
    }

    if (!response.ok) {
      const message =
        typeof data === "object"
          ? data.detail || data.message || JSON.stringify(data)
          : data;

      throw new Error(
        `API Error ${response.status}: ${message || response.statusText}`
      );
    }

    return data;
  } catch (error) {
    if (error instanceof TypeError) {
      throw new Error(
        "Cannot connect to TrustChain AI backend. Check whether FastAPI is running on port 8000."
      );
    }

    throw error;
  }
}

/**
 * TrustChain AI API services
 */
export const api = {
  // Backend health check
  health: () => request("/api/health"),

  // Get available demo scenarios
  scenarios: () => request("/api/scenarios"),

  // Evaluate access request
  evaluate: (payload) =>
    request("/api/evaluate", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // Run a demo scenario
  demo: (name) =>
    request(`/api/demo/${encodeURIComponent(name)}`, {
      method: "POST",
    }),

  // Get audit records
  audits: () => request("/api/audits"),
};

// Export base URL if required elsewhere
export { API_BASE };
