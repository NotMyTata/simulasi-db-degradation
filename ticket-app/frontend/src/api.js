const API = "/api";

export async function getEvents() {
  const response = await fetch(`${API}/events`);

  if (!response.ok) {
    throw new Error("Failed to load events");
  }

  return response.json();
}

export async function createReservation(data) {
  const response = await fetch(`${API}/reservations`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(data),
  });

  const result = await response.json();

  if (!response.ok) {
    throw new Error(result.detail || "Reservation failed");
  }

  return result;
}

export async function cancelReservation(code) {
  const response = await fetch(
    `${API}/reservations/${encodeURIComponent(code)}/cancel`,
    { method: "POST" }
  );

  const result = await response.json();

  if (!response.ok) {
    throw new Error(result.detail || "Cancellation failed");
  }

  return result;
}