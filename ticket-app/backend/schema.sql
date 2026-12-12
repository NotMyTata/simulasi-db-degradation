
-- ============================================
-- Ticket Reservation App - Phase 1.1
-- Neon PostgreSQL Schema
-- ============================================

-- 1. EVENTS TABLE
CREATE TABLE IF NOT EXISTS events (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    location VARCHAR(255) NOT NULL,
    event_date TIMESTAMPTZ NOT NULL,
    capacity INTEGER NOT NULL CHECK (capacity > 0),
    available_tickets INTEGER NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'published',
    is_test_data BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    CONSTRAINT check_available_tickets_nonnegative
        CHECK (available_tickets >= 0),

    CONSTRAINT check_available_not_above_capacity
        CHECK (available_tickets <= capacity)
);

-- 2. RESERVATIONS TABLE
CREATE TABLE IF NOT EXISTS reservations (
    id SERIAL PRIMARY KEY,
    event_id INTEGER NOT NULL,
    customer_name VARCHAR(255) NOT NULL,
    customer_email VARCHAR(255) NOT NULL,
    ticket_quantity INTEGER NOT NULL CHECK (ticket_quantity > 0),
    status VARCHAR(30) NOT NULL DEFAULT 'confirmed',
    is_test_data BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),

    CONSTRAINT fk_reservation_event
        FOREIGN KEY (event_id)
        REFERENCES events(id)
        ON DELETE RESTRICT,

    CONSTRAINT check_reservation_status
        CHECK (status IN ('confirmed', 'cancelled'))
);

-- 3. INDEXES
CREATE INDEX IF NOT EXISTS ix_events_event_date
    ON events(event_date);

CREATE INDEX IF NOT EXISTS ix_events_status
    ON events(status);

CREATE INDEX IF NOT EXISTS ix_events_is_test_data
    ON events(is_test_data);

CREATE INDEX IF NOT EXISTS ix_reservations_event_id
    ON reservations(event_id);

CREATE INDEX IF NOT EXISTS ix_reservations_email
    ON reservations(customer_email);

CREATE INDEX IF NOT EXISTS ix_reservations_created_at
    ON reservations(created_at);

CREATE INDEX IF NOT EXISTS ix_reservations_is_test_data
    ON reservations(is_test_data);

-- ============================================
-- INITIAL DATABASE VERIFICATION
-- ============================================

SELECT
    table_name
FROM information_schema.tables
WHERE table_schema = 'public'
AND table_name IN ('events', 'reservations');

