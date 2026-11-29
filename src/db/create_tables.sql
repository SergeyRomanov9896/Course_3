CREATE TABLE IF NOT EXISTS countries (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    south REAL,
    north REAL,
    west REAL,
    east REAL
);

CREATE TABLE IF NOT EXISTS aircraft (
    id SERIAL PRIMARY KEY,
    country_id INTEGER NOT NULL REFERENCES countries (id),
    icao24 VARCHAR(10) NOT NULL,
    callsign VARCHAR(20),
    origin_country VARCHAR(100),
    longitude REAL,
    latitude REAL,
    baro_altitude REAL,
    on_ground BOOLEAN,
    velocity_kmh REAL,
    UNIQUE (country_id, icao24)
);
