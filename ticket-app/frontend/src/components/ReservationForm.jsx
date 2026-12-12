
import { useState } from "react";

function ReservationForm({ events, onSubmit }) {
  const [form, setForm] = useState({
    event_id: "",
    customer_name: "",
    customer_email: "",
    ticket_quantity: 1,
  });

  const [saving, setSaving] = useState(false);

  const selectedEvent = events.find(
    (event) => event.id === Number(form.event_id)
  );

  const handleChange = (event) => {
    setForm({
      ...form,
      [event.target.name]: event.target.value,
    });
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setSaving(true);

    try {
      await onSubmit({
        ...form,
        event_id: Number(form.event_id),
        ticket_quantity: Number(form.ticket_quantity),
      });

      setForm({
        event_id: "",
        customer_name: "",
        customer_email: "",
        ticket_quantity: 1,
      });
    } finally {
      setSaving(false);
    }
  };

  return (
    <div>
      <div className="section-heading">
        <h2>New Reservation</h2>
        <span className="section-tag">Ticket Booking</span>
      </div>

      {events.length === 0 ? (
        <p className="empty-state">No published events available.</p>
      ) : (
        <form onSubmit={handleSubmit} className="form-grid">
          <div className="form-group full-width">
            <label>Select Event</label>
            <select
              name="event_id"
              value={form.event_id}
              onChange={handleChange}
              required
            >
              <option value="">Choose an event</option>

              {events.map((event) => (
                <option
                  key={event.id}
                  value={event.id}
                  disabled={event.available_tickets === 0}
                >
                  {event.name} ({event.available_tickets} available)
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label>Customer Name</label>
            <input
              name="customer_name"
              value={form.customer_name}
              onChange={handleChange}
              placeholder="John Doe"
              minLength={2}
              required
            />
          </div>

          <div className="form-group">
            <label>Email Address</label>
            <input
              type="email"
              name="customer_email"
              value={form.customer_email}
              onChange={handleChange}
              placeholder="john@example.com"
              required
            />
          </div>

          <div className="form-group">
            <label>Ticket Quantity</label>
            <input
              type="number"
              name="ticket_quantity"
              value={form.ticket_quantity}
              onChange={handleChange}
              min="1"
              max={Math.min(20, selectedEvent?.available_tickets || 20)}
              required
            />
          </div>

          <div className="form-group">
            <label>Available Tickets</label>
            <input
              value={selectedEvent?.available_tickets ?? "-"}
              readOnly
            />
          </div>

          <div className="form-actions full-width">
            <button
              className="btn-primary"
              disabled={saving || !selectedEvent || selectedEvent.available_tickets < 1}
            >
              {saving ? "Processing..." : "Reserve Tickets"}
            </button>
          </div>
        </form>
      )}
    </div>
  );
}

export default ReservationForm;
