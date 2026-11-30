CREATE TABLE destinations (
    city TEXT NOT NULL,
    country TEXT NOT NULL,
    latitude NUMERIC(8, 5),
    longitude NUMERIC(8, 5),
    hostelworldurl TEXT,
    PRIMARY KEY (city, country),
    CHECK (latitude BETWEEN -90 AND 90),
    CHECK (longitude BETWEEN -180 AND 180)
);