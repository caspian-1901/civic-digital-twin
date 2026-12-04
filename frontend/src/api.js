const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";
const FORECAST_BASE = import.meta.env.VITE_FORECAST_BASE_URL ?? "http://localhost:8002";
const AGENT_BASE = import.meta.env.VITE_AGENT_BASE_URL ?? "http://localhost:8003";

export const USE_MOCKS = import.meta.env.VITE_USE_MOCKS !== "false";

async function request(url, options = {}, accessToken) {
  let response;
  try {
    const headers = new Headers(options.headers || {});
    if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);
    response = await fetch(url, { ...options, headers });
  } catch {
    throw new Error("Could not reach the service. Check that it is running and CORS is enabled.");
  }
  if (!response.ok) {
    if (accessToken && response.status === 401) {
      window.dispatchEvent(new Event("civic-auth-expired"));
    }
    const detail = await response.text();
    throw new Error(detail || `Request failed (${response.status})`);
  }
  return response.json();
}

// Expected backend contract: POST /auth/login with { email, password },
// returning { access_token, user: { role: "controller" } }.
export async function signIn({ email, password }) {
  const result = await request(`${API_BASE}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!result.access_token || result.user?.role !== "controller") {
    throw new Error("This account is not authorized for Operations.");
  }
  return result;
}

export function listReports(accessToken) {
  return request(`${API_BASE}/reports?resolved=false`, {}, accessToken);
}

export function submitReport({ file, lat, lng }) {
  const form = new FormData();
  form.append("image", file);
  form.append("lat", String(lat));
  form.append("lng", String(lng));
  return request(`${API_BASE}/reports`, { method: "POST", body: form });
}

export function resolveReport(id, accessToken) {
  return request(`${API_BASE}/reports/${encodeURIComponent(id)}/resolve`, { method: "POST" }, accessToken);
}

export function getResponseTimes(accessToken) {
  return request(`${API_BASE}/stats/response-times`, {}, accessToken);
}

export function getForecast({ wardId, hours = 48, accessToken } = {}) {
  const query = new URLSearchParams({ hours: String(hours) });
  if (wardId != null) query.set("ward_id", String(wardId));
  return request(`${FORECAST_BASE}/forecast?${query}`, {}, accessToken);
}

// The Agent service fetches reports and forecasts itself, so this POST has no body.
export function generateAgentPlan(accessToken) {
  return request(`${AGENT_BASE}/agent/plan`, {
    method: "POST",
  }, accessToken);
}
