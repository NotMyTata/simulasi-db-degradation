
function EventList({ events, onEdit, onDelete }) {
  return (
    <div>
      <div className="section-heading">
        <h2>Event List</h2>
        <span className="section-tag">{events.length} Events</span>
      </div>

      {events.length === 0 ? (
        <p className="empty-state">No events available. Create your first event.</p>
      ) : (
        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Event</th>
                <th>Location</th>
                <th>Date</th>
                <th>Capacity</th>
                <th>Available</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>

            <tbody>
              {events.map((event) => (
                <tr key={event.id}>
                  <td>{event.id}</td>
                  <td>
                    <strong>{event.name}</strong>
                    {event.is_test_data && (
                      <span className="test-label">TEST</span>
                    )}
                  </td>
                  <td>{event.location}</td>
                  <td>
                    {new Date(event.event_date).toLocaleString()}
                  </td>
                  <td>{event.capacity}</td>
                  <td>{event.available_tickets}</td>
                  <td>
                    <span className={`status-badge ${event.status}`}>
                      {event.status}
                    </span>
                  </td>
                  <td>
                    <div className="action-buttons">
                      <button
                        className="btn-small btn-edit"
                        onClick={() => onEdit(event)}
                      >
                        Edit
                      </button>

                      <button
                        className="btn-small btn-delete"
                        onClick={() => onDelete(event.id)}
                      >
                        Delete
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export default EventList;
