
const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function request(endpoint, options = {}) {
  const response = await fetch(`${API_URL}${endpoint}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
  });

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    throw new Error(
      data?.detail || `Request failed: ${response.status}`
    );
  }

  return data;
}

export const api = {
  health: () => request("/api/health"),

  getEvents: () => request("/api/events"),
  createEvent: (data) =>
    request("/api/events", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  updateEvent: (id, data) =>
    request(`/api/events/${id}`, {
      method: "PUT",
      body: JSON.stringify(data),
    }),
  deleteEvent: (id) =>
    request(`/api/events/${id}`, {
      method: "DELETE",
    }),

  getReservations: () => request("/api/reservations"),
  createReservation: (data) =>
    request("/api/reservations", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  cancelReservation: (id) =>
    request(`/api/reservations/${id}`, {
      method: "DELETE",
    }),

  generateEvents: (data) =>
    request("/api/testing/generate-events", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  getTestingSummary: () =>
    request("/api/testing/summary"),
  cleanupTestingData: () =>
    request("/api/testing/cleanup", {
      method: "DELETE",
    }),
};
