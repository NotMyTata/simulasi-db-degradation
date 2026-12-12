
import { useEffect, useState } from "react";
import { api } from "../services/api";

function TestingPanel({ onRefresh, notify }) {
  const [summary, setSummary] = useState(null);
  const [eventCount, setEventCount] = useState(10);
  const [capacity, setCapacity] = useState(100);
  const [loading, setLoading] = useState(false);

  const refreshSummary = async () => {
    try {
      const data = await api.getTestingSummary();
      setSummary(data);
    } catch (error) {
      setSummary(null);
    }
  };

  useEffect(() => {
    refreshSummary();
  }, []);

  const handleGenerate = async () => {
    if (!window.confirm(`Generate ${eventCount} sample events?`)) return;

    setLoading(true);

    try {
      const result = await api.generateEvents({
        count: Number(eventCount),
        capacity: Number(capacity),
      });

      notify(result.message || "Sample events generated.");

      await Promise.all([
        onRefresh(),
        refreshSummary(),
      ]);
    } catch (error) {
      notify(error.message, "error");
    } finally {
      setLoading(false);
    }
  };

  const handleCleanup = async () => {
    if (
      !window.confirm(
        "Delete all testing data? This action cannot be undone."
      )
    ) return;

    setLoading(true);

    try {
      const result = await api.cleanupTestingData();

      notify(result.message || "Testing data cleaned.");

      await Promise.all([
        onRefresh(),
        refreshSummary(),
      ]);
    } catch (error) {
      notify(error.message, "error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <div className="section-heading">
        <h2>JMeter Testing Tools</h2>
        <span className="section-tag">Test Data Management</span>
      </div>

      <p className="description">
        Generate sample events and manage test data before executing
        JMeter load tests.
      </p>

      <div className="testing-grid">
        <div className="form-group">
          <label>Number of Events</label>
          <input
            type="number"
            min="1"
            max="1000"
            value={eventCount}
            onChange={(e) => setEventCount(e.target.value)}
          />
        </div>

        <div className="form-group">
          <label>Tickets per Event</label>
          <input
            type="number"
            min="1"
            value={capacity}
            onChange={(e) => setCapacity(e.target.value)}
          />
        </div>
      </div>

      <div className="form-actions testing-actions">
        <button
          className="btn-primary"
          onClick={handleGenerate}
          disabled={loading || eventCount < 1 || capacity < 1}
        >
          {loading ? "Processing..." : "Generate Sample Events"}
        </button>

        <button
          className="btn-danger"
          onClick={handleCleanup}
          disabled={loading}
        >
          Cleanup Test Data
        </button>

        <button
          className="btn-secondary"
          onClick={refreshSummary}
          disabled={loading}
        >
          Refresh Summary
        </button>
      </div>

      <div className="testing-summary">
        <h3>Testing Data Summary</h3>

        {summary ? (
          <pre>{JSON.stringify(summary, null, 2)}</pre>
        ) : (
          <p className="empty-state">
            Testing summary unavailable. Check testing API configuration.
          </p>
        )}
      </div>
    </div>
  );
}

export default TestingPanel;
