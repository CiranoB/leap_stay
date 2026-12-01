ALTER TABLE destinations
    ADD COLUMN tourism_tax NUMERIC(8, 2)
    CHECK (tourism_tax IS NULL OR tourism_tax >= 0);

UPDATE destinations SET tourism_tax = 3.00
    WHERE city = 'Porto' AND country = 'Portugal';
UPDATE destinations SET tourism_tax = 6.60
    WHERE city = 'Barcelona' AND country = 'Spain';
UPDATE destinations SET tourism_tax = 4.00
    WHERE city = 'Lisbon' AND country = 'Portugal';

ALTER TABLE hostel_price_observations
    RENAME COLUMN total_price TO price_per_night;
ALTER TABLE hostel_price_observations
    RENAME CONSTRAINT hostel_price_observations_total_price_check
    TO hostel_price_observations_price_per_night_check;
ALTER TABLE hostel_price_observations
    RENAME COLUMN last_seen_at TO observed_at;

ALTER TABLE hostel_price_observations
    ADD COLUMN city TEXT,
    ADD COLUMN country TEXT,
    ADD COLUMN provider TEXT,
    ADD COLUMN arrival DATE,
    ADD COLUMN departure DATE,
    ADD COLUMN guests INTEGER,
    ADD COLUMN accommodation TEXT,
    ADD COLUMN currency TEXT;

UPDATE hostel_price_observations AS observation
SET city = search.city,
    country = search.country,
    provider = search.provider,
    arrival = search.arrival,
    departure = search.departure,
    guests = search.guests,
    accommodation = search.accommodation,
    currency = search.currency,
    price_per_night = ROUND(
        observation.price_per_night / (search.departure - search.arrival),
        2
    )
FROM hostel_price_searches AS search
WHERE observation.search_id = search.id;

ALTER TABLE hostel_price_observations
    ALTER COLUMN city SET NOT NULL,
    ALTER COLUMN country SET NOT NULL,
    ALTER COLUMN provider SET NOT NULL,
    ALTER COLUMN arrival SET NOT NULL,
    ALTER COLUMN departure SET NOT NULL,
    ALTER COLUMN guests SET NOT NULL,
    ALTER COLUMN accommodation SET NOT NULL,
    ALTER COLUMN currency SET NOT NULL;

ALTER TABLE hostel_price_observations
    ADD CONSTRAINT hostel_price_observations_destination_fkey
        FOREIGN KEY (city, country) REFERENCES destinations (city, country),
    ADD CONSTRAINT hostel_price_observations_provider_check
        CHECK (provider = 'hostelworld'),
    ADD CONSTRAINT hostel_price_observations_stay_check
        CHECK (departure = arrival + 3 AND EXTRACT(ISODOW FROM arrival) = 5),
    ADD CONSTRAINT hostel_price_observations_guests_check CHECK (guests = 1),
    ADD CONSTRAINT hostel_price_observations_accommodation_check
        CHECK (accommodation = 'dorm'),
    ADD CONSTRAINT hostel_price_observations_currency_check CHECK (currency = 'EUR');

ALTER TABLE hostel_price_observations
    DROP CONSTRAINT hostel_price_observations_search_id_fkey,
    DROP CONSTRAINT hostel_price_observations_search_id_property_id_key,
    DROP COLUMN search_id,
    DROP COLUMN local_charges;

DROP TABLE hostel_price_searches;

CREATE INDEX hostel_price_observation_freshness ON hostel_price_observations
    (city, country, provider, arrival, departure, guests, accommodation, currency, observed_at DESC);