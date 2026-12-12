
# DDL


CREATE TABLE events (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    location VARCHAR(200) NOT NULL,
    event_date TIMESTAMPTZ NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'published',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT valid_event_status
    CHECK (status IN ('draft', 'published', 'cancelled'))
);

CREATE TABLE ticket_types (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    event_id BIGINT NOT NULL REFERENCES events(id),
    name VARCHAR(100) NOT NULL,
    price NUMERIC(12,2) NOT NULL CHECK (price >= 0),
    quota INTEGER NOT NULL CHECK (quota >= 0),
    available INTEGER NOT NULL CHECK (
        available >= 0 AND available <= quota
    ),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE reservations (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    reservation_code VARCHAR(50) UNIQUE NOT NULL,
    customer_name VARCHAR(150) NOT NULL,
    customer_email VARCHAR(255) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'confirmed',
    total_amount NUMERIC(12,2) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT valid_reservation_status
    CHECK (status IN ('confirmed', 'cancelled'))
);

CREATE TABLE reservation_items (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    reservation_id BIGINT NOT NULL
        REFERENCES reservations(id),
    ticket_type_id BIGINT NOT NULL
        REFERENCES ticket_types(id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price NUMERIC(12,2) NOT NULL
);

CREATE INDEX idx_events_date
ON events(event_date);

CREATE INDEX idx_ticket_event
ON ticket_types(event_id);

CREATE INDEX idx_reservations_created
ON reservations(created_at);

CREATE INDEX idx_reservations_email
ON reservations(customer_email);

CREATE INDEX idx_reservations_status
ON reservations(status);

CREATE INDEX idx_reservation_items_reservation
ON reservation_items(reservation_id);


# Sample Data

WITH new_event AS (
    INSERT INTO events (
        name,
        description,
        location,
        event_date,
        status
    )
    VALUES (
        'Jakarta Tech Summit 2027',
        'Technology conference for developers and innovators.',
        'Jakarta Convention Center',
        '2027-03-15 09:00:00+07',
        'published'
    )
    RETURNING id
)
INSERT INTO ticket_types (
    event_id,
    name,
    price,
    quota,
    available
)
SELECT
    id,
    'Regular',
    150000,
    500,
    500
FROM new_event;

WITH new_event AS (
    INSERT INTO events (
        name,
        description,
        location,
        event_date,
        status
    )
    VALUES (
        'Indonesia Music Festival 2027',
        'A music festival featuring local artists.',
        'Gelora Bung Karno, Jakarta',
        '2027-04-20 15:00:00+07',
        'published'
    )
    RETURNING id
)
INSERT INTO ticket_types (
    event_id,
    name,
    price,
    quota,
    available
)
SELECT id, 'VIP', 350000, 200, 200
FROM new_event;
