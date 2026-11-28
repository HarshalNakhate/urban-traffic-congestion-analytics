-- Urban Traffic Congestion & Accident Hotspot Analytics
-- Target Engine: SQLite (ANSI SQL compatible; for PostgreSQL replace
-- INTEGER PRIMARY KEY AUTOINCREMENT with INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY
-- and DATETIME with TIMESTAMP).

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS resource_deployments;
DROP TABLE IF EXISTS accidents;
DROP TABLE IF EXISTS traffic_volume;
DROP TABLE IF EXISTS locations;

-- Table 1: Road Corridors & Geographic Metadata
CREATE TABLE locations (
    location_id     INTEGER PRIMARY KEY,
    borough         TEXT NOT NULL CHECK (borough IN ('Manhattan', 'Brooklyn', 'Queens', 'Bronx', 'Staten Island')),
    corridor_name   TEXT NOT NULL,
    latitude        REAL NOT NULL,
    longitude       REAL NOT NULL,
    road_type       TEXT CHECK (road_type IN ('Arterial', 'Highway', 'Boulevard', 'Avenue')),
    speed_limit_mph INTEGER NOT NULL CHECK (speed_limit_mph > 0),
    lanes           INTEGER NOT NULL CHECK (lanes > 0)
);

-- Table 2: Hourly Traffic Volume & Congestion Metrics
CREATE TABLE traffic_volume (
    record_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    location_id      INTEGER NOT NULL REFERENCES locations(location_id) ON DELETE CASCADE,
    timestamp        DATETIME NOT NULL,
    hour_of_day      INTEGER NOT NULL CHECK (hour_of_day BETWEEN 0 AND 23),
    day_of_week      TEXT NOT NULL CHECK (day_of_week IN ('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun')),
    vehicle_count    INTEGER NOT NULL CHECK (vehicle_count >= 0),
    avg_speed_mph    REAL NOT NULL CHECK (avg_speed_mph >= 0),
    congestion_score REAL NOT NULL CHECK (congestion_score BETWEEN 0 AND 100)
);

-- Table 3: Crash & Incident Logs
CREATE TABLE accidents (
    accident_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    location_id         INTEGER NOT NULL REFERENCES locations(location_id) ON DELETE CASCADE,
    timestamp           DATETIME NOT NULL,
    severity            TEXT NOT NULL CHECK (severity IN ('Minor', 'Moderate', 'Severe', 'Fatal')),
    severity_weight     INTEGER NOT NULL CHECK (severity_weight IN (1, 3, 7, 15)),
    casualties          INTEGER NOT NULL DEFAULT 0 CHECK (casualties >= 0),
    weather_condition   TEXT NOT NULL CHECK (weather_condition IN ('Clear', 'Rain', 'Snow', 'Fog')),
    contributing_factor TEXT NOT NULL CHECK (
        contributing_factor IN (
            'Speeding',
            'Distracted Driving',
            'Failure to Yield',
            'Signal Violation',
            'Weather'
        )
    )
);

-- Table 4: Safety Resource Deployments & Post-Intervention Impact
CREATE TABLE resource_deployments (
    deployment_id              INTEGER PRIMARY KEY AUTOINCREMENT,
    deployment_date            DATE NOT NULL,
    location_id                INTEGER NOT NULL REFERENCES locations(location_id) ON DELETE CASCADE,
    officers_assigned          INTEGER NOT NULL DEFAULT 0 CHECK (officers_assigned >= 0),
    signal_units_active        INTEGER NOT NULL DEFAULT 0 CHECK (signal_units_active >= 0),
    vms_boards_deployed        INTEGER NOT NULL DEFAULT 0 CHECK (vms_boards_deployed >= 0),
    post_intervention_risk_delta REAL
);

-- Analytical Indexes
CREATE INDEX idx_traffic_loc_ts ON traffic_volume(location_id, timestamp);
CREATE INDEX idx_traffic_dow_hour ON traffic_volume(day_of_week, hour_of_day);
CREATE INDEX idx_accidents_loc_ts ON accidents(location_id, timestamp);
CREATE INDEX idx_deployments_date_loc ON resource_deployments(deployment_date, location_id);
