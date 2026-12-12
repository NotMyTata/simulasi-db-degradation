
import { useEffect, useState } from "react";

const initialForm = {
  name: "",
  description: "",
  location: "",
  event_date: "",
  capacity: 100,
};

function EventForm({ editingEvent, onSave, onCancel }) {
  const [form, setForm] = useState(initialForm);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (editingEvent) {
      setForm({
        name: editingEvent.name,
        description: editingEvent.description || "",
        location: editingEvent.location,
        event_date: editingEvent.event_date.slice(0, 16),
        capacity: editingEvent.capacity,
      });
    } else {
      setForm(initialForm);
    }
  }, [editingEvent]);

  const handleChange = (event) => {
    const { name, value } = event.target;

    setForm((previous) => ({
      ...previous,
      [name]: value,
    }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setSaving(true);

    try {
      await onSave({
        ...form,
        capacity: Number(form.capacity),
        event_date: new Date(form.event_date).toISOString(),
      });

      setForm(initialForm);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div>
      <div className="section-heading">
        <h2>{editingEvent ? "Edit Event" : "Create New Event"}</h2>
        <span className="section-tag">Event Management</span>
      </div>

      <form onSubmit={handleSubmit} className="form-grid">
        <div className="form-group">
          <label>Event Name</label>
          <input
            name="name"
            value={form.name}
            onChange={handleChange}
            placeholder="Technology Conference"
            minLength={3}
            required
          />
        </div>

        <div className="form-group">
          <label>Location</label>
          <input
            name="location"
            value={form.location}
            onChange={handleChange}
            placeholder="Jakarta"
            minLength={2}
            required
          />
        </div>

        <div className="form-group">
          <label>Event Date</label>
          <input
            type="datetime-local"
            name="event_date"
            value={form.event_date}
            onChange={handleChange}
            required
          />
        </div>

        <div className="form-group">
          <label>Ticket Capacity</label>
          <input
            type="number"
            name="capacity"
            value={form.capacity}
            onChange={handleChange}
            min="1"
            required
          />
        </div>

        <div className="form-group full-width">
          <label>Description</label>
          <textarea
            name="description"
            value={form.description}
            onChange={handleChange}
            placeholder="Event description..."
            rows="3"
          />
        </div>

        <div className="form-actions full-width">
          <button className="btn-primary" disabled={saving}>
            {saving ? "Saving..." : editingEvent ? "Update Event" : "Create Event"}
          </button>

          {editingEvent && (
            <button
              type="button"
              className="btn-secondary"
              onClick={onCancel}
            >
              Cancel
            </button>
          )}
        </div>
      </form>
    </div>
  );
}

export default EventForm;
