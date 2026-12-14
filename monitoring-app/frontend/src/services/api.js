const API_BASE = import.meta.env.VITE_API_URL || "";

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
  });

  const data = await res.json().catch(() => null);
  if (!res.ok) {
    throw new Error(data?.detail || `HTTP ${res.status}`);
  }
  return data;
}

export const api = {
  getLatestMetrics: () => request("/api/metrics/latest"),
  getMetricsHistory: (minutes = 60, limit = 300) =>
    request(`/api/metrics/history?minutes=${minutes}&limit=${limit}`),
  getIncidents: (status = "", severity = "") => {
    const params = new URLSearchParams();
    if (status) params.set("status", status);
    if (severity) params.set("severity", severity);
    const qs = params.toString();
    return request(`/api/incidents${qs ? `?${qs}` : ""}`);
  },
  acknowledgeIncident: (id) =>
    request(`/api/incidents/${id}/acknowledge`, { method: "POST" }),
  getThresholds: () => request("/api/thresholds"),
  updateThresholds: (payload) =>
    request("/api/thresholds", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  sendTestNotification: () =>
    request("/api/notifications/test", { method: "POST" }),
};
