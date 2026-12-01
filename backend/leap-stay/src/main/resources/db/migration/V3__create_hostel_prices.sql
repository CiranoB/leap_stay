CREATE TABLE hostel_price_searches (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    city TEXT NOT NULL,
    country TEXT NOT NULL,
    provider TEXT NOT NULL CHECK (provider = 'hostelworld'),
    arrival DATE NOT NULL,
    departure DATE NOT NULL CHECK (departure = arrival + 3),
    guests INTEGER NOT NULL CHECK (guests = 1),
    accommodation TEXT NOT NULL CHECK (accommodation = 'dorm'),
    currency TEXT NOT NULL CHECK (currency = 'EUR'),
    checked_at TIMESTAMPTZ NOT NULL,
    FOREIGN KEY (city, country) REFERENCES destinations (city, country),
    CHECK (EXTRACT(ISODOW FROM arrival) = 5)
);

CREATE INDEX hostel_price_search_freshness ON hostel_price_searches
    (city, country, provider, arrival, departure, guests, accommodation, currency, checked_at DESC);

CREATE TABLE hostel_price_observations (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    search_id BIGINT NOT NULL REFERENCES hostel_price_searches (id),
    property_id TEXT NOT NULL,
    property_name TEXT NOT NULL,
    source_url TEXT NOT NULL,
    total_price NUMERIC(12, 2) NOT NULL CHECK (total_price > 0),
    local_charges TEXT NOT NULL DEFAULT '',
    last_seen_at TIMESTAMPTZ NOT NULL,
    UNIQUE (search_id, property_id)
);