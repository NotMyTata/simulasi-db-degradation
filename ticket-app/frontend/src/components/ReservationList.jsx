
function ReservationList({ reservations, onCancel }) {
  return (
    <div>
      <div className="section-heading">
        <h2>Reservation List</h2>
        <span className="section-tag">
          {reservations.length} Reservations
        </span>
      </div>

      {reservations.length === 0 ? (
        <p className="empty-state">No reservations found.</p>
      ) : (
        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Customer</th>
                <th>Email</th>
                <th>Event</th>
                <th>Quantity</th>
                <th>Status</th>
                <th>Date</th>
                <th>Actions</th>
              </tr>
            </thead>

            <tbody>
              {reservations.map((reservation) => (
                <tr key={reservation.id}>
                  <td>{reservation.id}</td>
                  <td>{reservation.customer_name}</td>
                  <td>{reservation.customer_email}</td>
                  <td>
                    {reservation.event_name ||
                      `Event #${reservation.event_id}`}
                  </td>
                  <td>{reservation.ticket_quantity}</td>
                  <td>
                    <span className={`status-badge ${reservation.status}`}>
                      {reservation.status}
                    </span>
                  </td>
                  <td>
                    {reservation.created_at
                      ? new Date(reservation.created_at).toLocaleString()
                      : "-"}
                  </td>
                  <td>
                    {reservation.status === "confirmed" && (
                      <button
                        className="btn-small btn-delete"
                        onClick={() => onCancel(reservation.id)}
                      >
                        Cancel
                      </button>
                    )}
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

export default ReservationList;
