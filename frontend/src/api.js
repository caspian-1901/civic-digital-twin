const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";
const FORECAST_BASE = import.meta.env.VITE_FORECAST_BASE_URL ?? "http://localhost:8002";
const AGENT_BASE = import.meta.env.VITE_AGENT_BASE_URL ?? "http://localhost:8003";

export const USE_MOCKS = import.meta.env.VITE_USE_MOCKS !== "false";

async function request(url, options) {
  let response;
  try {
    response = await fetch(url, options);
  } catch {
    throw new Error("Could not reach the service. Check that it is running and CORS is enabled.");
  }
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Request failed (${response.status})`);
  }
  return response.json();
}

export function listReports() {
  return request(`${API_BASE}/reports?resolved=false`);
}

export function submitReport({ file, lat, lng }) {
  const form = new FormData();
  form.append("image", file);
  form.append("lat", String(lat));
  form.append("lng", String(lng));
  return request(`${API_BASE}/reports`, { method: "POST", body: form });
}

export function resolveReport(id) {
  return request(`${API_BASE}/reports/${encodeURIComponent(id)}/resolve`, { method: "POST" });
}

export function getResponseTimes() {
  return request(`${API_BASE}/stats/response-times`);
}

export function getForecast({ wardId, hours = 48 } = {}) {
  const query = new URLSearchParams({ hours: String(hours) });
  if (wardId != null) query.set("ward_id", String(wardId));
  return request(`${FORECAST_BASE}/forecast?${query}`);
}

// CONTRACTS.md does not yet specify the request body for this endpoint.
export function generateAgentPlan(payload = {}) {
  return request(`${AGENT_BASE}/agent/plan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}
