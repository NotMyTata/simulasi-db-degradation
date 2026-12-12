import { useEffect, useState } from "react";
import {
  CalendarDays,
  MapPin,
  Ticket,
  X,
  LoaderCircle,
  CheckCircle2,
} from "lucide-react";

import { getEvents, createReservation } from "./api";

export default function App() {
  const [events, setEvents] = useState([]);
  const [selected, setSelected] = useState(null);
  const [ticketType, setTicketType] = useState("");
  const [quantity, setQuantity] = useState(1);
  const [customerName, setCustomerName] = useState("");
  const [customerEmail, setCustomerEmail] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState(null);

  async function loadEvents() {
    try {
      setEvents(await getEvents());
    } catch {
      setError("Unable to connect to the reservation service.");
    }
  }

  useEffect(() => {
    loadEvents();
  }, []);

  async function handleReservation(e) {
    e.preventDefault();
    setLoading(true);
    setError("");

    try {
      const result = await createReservation({
        customer_name: customerName,
        customer_email: customerEmail,
        ticket_type_id: Number(ticketType),
        quantity: Number(quantity),
      });

      setSuccess(result);
      setSelected(null);
      setCustomerName("");
      setCustomerEmail("");
      setQuantity(1);
      await loadEvents();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  const money = (value) =>
    new Intl.NumberFormat("id-ID", {
      style: "currency",
      currency: "IDR",
      maximumFractionDigits: 0,
    }).format(value);

  return (
    <main className="page">
      <nav className="navbar">
        <div className="brand">
          <Ticket size={25} />
          <span>EVENTORA</span>
        </div>
        <span className="nav-label">EVENT RESERVATION</span>
      </nav>

      <section className="hero">
        <p className="eyebrow">YOUR NEXT EXPERIENCE STARTS HERE</p>
        <h1>Discover events.<br />Make memories.</h1>
        <p>
          Find your next event and reserve your tickets
          in just a few steps.
        </p>
      </section>

      <section className="events-section">
        <div className="section-heading">
          <div>
            <p className="eyebrow">EXPLORE</p>
            <h2>Upcoming events</h2>
          </div>
          <span>{events.length} events</span>
        </div>

        <div className="event-grid">
          {events.map((event) => (
            <article className="event-card" key={event.id}>
              <div className="event-cover">
                <span className="event-tag">LIVE EVENT</span>
                <Ticket size={48} />
              </div>

              <div className="event-content">
                <h3>{event.name}</h3>
                <p className="event-description">
                  {event.description}
                </p>

                <div className="event-meta">
                  <span>
                    <CalendarDays size={16} />
                    {new Date(event.event_date).toLocaleString("id-ID")}
                  </span>
                  <span>
                    <MapPin size={16} />
                    {event.location}
                  </span>
                </div>

                <div className="event-footer">
                  <div>
                    <small>Starting from</small>
                    <strong>
                      {event.ticket_types.length
                        ? money(Math.min(
                            ...event.ticket_types.map(t => Number(t.price))
                          ))
                        : "Unavailable"}
                    </strong>
                  </div>

                  <button
                    disabled={!event.ticket_types.some(t => t.available > 0)}
                    onClick={() => {
                      setSelected(event);
                      setTicketType(
                        String(
                          event.ticket_types.find(t => t.available > 0)?.id || ""
                        )
                      );
                      setError("");
                    }}
                  >
                    Reserve
                  </button>
                </div>
              </div>
            </article>
          ))}
        </div>
      </section>

      {error && <div className="error">{error}</div>}

      {success && (
        <div className="success">
          <CheckCircle2 size={22} />
          <div>
            <strong>Reservation confirmed!</strong>
            <p>Code: {success.reservation_code}</p>
            <p>Total: {money(success.total_amount)}</p>
          </div>
          <button onClick={() => setSuccess(null)}>Close</button>
        </div>
      )}

      {selected && (
        <div className="modal-backdrop">
          <form className="modal" onSubmit={handleReservation}>
            <button
              type="button"
              className="close-button"
              onClick={() => setSelected(null)}
            >
              <X />
            </button>

            <p className="eyebrow">RESERVE YOUR TICKET</p>
            <h2>{selected.name}</h2>

            <label>Full name</label>
            <input
              required
              minLength={2}
              maxLength={150}
              value={customerName}
              onChange={e => setCustomerName(e.target.value)}
              placeholder="Your full name"
            />

            <label>Email address</label>
            <input
              required
              type="email"
              maxLength={255}
              value={customerEmail}
              onChange={e => setCustomerEmail(e.target.value)}
              placeholder="you@example.com"
            />

            <label>Ticket type</label>
            <select
              required
              value={ticketType}
              onChange={e => setTicketType(e.target.value)}
            >
              {selected.ticket_types
                .filter(t => t.available > 0)
                .map(t => (
                  <option value={t.id} key={t.id}>
                    {t.name} — {money(t.price)} ({t.available} left)
                  </option>
                ))}
            </select>

            <label>Quantity</label>
            <input
              type="number"
              min="1"
              max="10"
              required
              value={quantity}
              onChange={e => setQuantity(e.target.value)}
            />

            <button
              className="submit-button"
              disabled={loading || !ticketType}
              type="submit"
            >
              {loading ? (
                <LoaderCircle className="spin" />
              ) : (
                "Confirm reservation"
              )}
            </button>
          </form>
        </div>
      )}
    </main>
  );
}