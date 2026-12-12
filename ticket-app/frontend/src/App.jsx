
import { useCallback, useEffect, useState } from "react";
import { api } from "./services/api";

import EventForm from "./components/EventForm";
import EventList from "./components/EventList";
import ReservationForm from "./components/ReservationForm";
import ReservationList from "./components/ReservationList";
import TestingPanel from "./components/TestingPanel";

function App() {
  const [events, setEvents] = useState([]);
  const [reservations, setReservations] = useState([]);
  const [editingEvent, setEditingEvent] = useState(null);
  const [health, setHealth] = useState("checking");
  const [loading, setLoading] = useState(true);
  const [notification, setNotification] = useState(null);

  const refreshData = useCallback(async () => {
    try {
      const [eventData, reservationData] = await Promise.all([
        api.getEvents(),
        api.getReservations(),
      ]);

      setEvents(eventData);
      setReservations(reservationData);
      setHealth("connected");
    } catch (error) {
      setHealth("disconnected");
      throw error;
    } finally {
      setLoading(false);
    }
  }, []);

  const notify = (message, type = "success") => {
    setNotification({ message, type });
    setTimeout(() => setNotification(null), 4000);
  };

  useEffect(() => {
    refreshData().catch(() => {
      notify("Unable to connect to the backend.", "error");
    });
  }, [refreshData]);

  const handleSaveEvent = async (data) => {
    try {
      if (editingEvent) {
        await api.updateEvent(editingEvent.id, data);
        notify("Event updated successfully.");
      } else {
        await api.createEvent(data);
        notify("Event created successfully.");
      }

      setEditingEvent(null);
      await refreshData();
    } catch (error) {
      notify(error.message, "error");
    }
  };

  const handleDeleteEvent = async (id) => {
    if (!window.confirm("Delete or archive this event?")) return;

    try {
      const result = await api.deleteEvent(id);
      notify(result.message);
      await refreshData();
    } catch (error) {
      notify(error.message, "error");
    }
  };

  const handleReservation = async (data) => {
    try {
      await api.createReservation(data);
      notify("Reservation successful.");
      await refreshData();
    } catch (error) {
      notify(error.message, "error");
      throw error;
    }
  };

  const handleCancelReservation = async (id) => {
    if (!window.confirm("Cancel this reservation?")) return;

    try {
      const result = await api.cancelReservation(id);
      notify(result.message);
      await refreshData();
    } catch (error) {
      notify(error.message, "error");
    }
  };

  const activeEvents = events.filter(
    (event) => event.status === "published"
  );

  const totalReservations = reservations.filter(
    (reservation) => reservation.status === "confirmed"
  ).length;

  const totalTickets = reservations
    .filter((reservation) => reservation.status === "confirmed")
    .reduce((sum, reservation) => sum + reservation.ticket_quantity, 0);

  return (
    <div className="app">
      <header className="topbar">
        <div>
          <h1>Ticket Reservation</h1>
          <p>Event management and reservation testing platform</p>
        </div>

        <div className={`connection ${health}`}>
          <span className="status-dot"></span>
          Database: {health}
        </div>
      </header>

      <main className="container">
        {notification && (
          <div className={`notification ${notification.type}`}>
            {notification.message}
          </div>
        )}

        <section className="stats-grid">
          <div className="stat-card">
            <span>Total Events</span>
            <strong>{events.length}</strong>
          </div>

          <div className="stat-card">
            <span>Published Events</span>
            <strong>{activeEvents.length}</strong>
          </div>

          <div className="stat-card">
            <span>Confirmed Reservations</span>
            <strong>{totalReservations}</strong>
          </div>

          <div className="stat-card">
            <span>Reserved Tickets</span>
            <strong>{totalTickets}</strong>
          </div>
        </section>

        {loading ? (
          <div className="loading">Loading application data...</div>
        ) : (
          <>
            <section className="panel">
              <EventForm
                editingEvent={editingEvent}
                onSave={handleSaveEvent}
                onCancel={() => setEditingEvent(null)}
              />
            </section>

            <section className="panel">
              <EventList
                events={events}
                onEdit={setEditingEvent}
                onDelete={handleDeleteEvent}
              />
            </section>

            <section className="panel">
              <ReservationForm
                events={activeEvents}
                onSubmit={handleReservation}
              />
            </section>

            <section className="panel">
              <ReservationList
                reservations={reservations}
                onCancel={handleCancelReservation}
              />
            </section>

            <section className="panel">
              <TestingPanel onRefresh={refreshData} notify={notify} />
            </section>
          </>
        )}

        <footer>
          Ticket Reservation App · Phase 1.1 · React + FastAPI + Neon
        </footer>
      </main>
    </div>
  );
}

export default App;
