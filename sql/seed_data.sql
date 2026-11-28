-- Seed data for NYC primary monitored corridors across all 5 boroughs.
-- Coordinates represent realistic mid-corridor intersections in NYC.

INSERT OR REPLACE INTO locations (
    location_id, borough, corridor_name, latitude, longitude, road_type, speed_limit_mph, lanes
) VALUES
    (1, 'Brooklyn',      'Atlantic Ave',    40.6844, -73.9776, 'Arterial',  25, 6),
    (2, 'Bronx',         'Grand Concourse', 40.8266, -73.9225, 'Boulevard', 25, 6),
    (3, 'Queens',        'Queens Blvd',     40.7336, -73.8712, 'Boulevard', 25, 8),
    (4, 'Staten Island', 'Hylan Blvd',      40.5754, -74.1157, 'Boulevard', 35, 4),
    (5, 'Queens',        'Northern Blvd',   40.7556, -73.8842, 'Arterial',  25, 4),
    (6, 'Brooklyn',      'Flatbush Ave',    40.6627, -73.9619, 'Avenue',    25, 4),
    (7, 'Bronx',         'Fordham Rd',      40.8615, -73.8979, 'Arterial',  25, 4),
    (8, 'Manhattan',     '2nd Ave',         40.7580, -73.9673, 'Avenue',    25, 5),
    (9, 'Manhattan',     'Canal St',        40.7185, -74.0001, 'Arterial',  25, 4),
    (10, 'Manhattan',    'FDR Drive',       40.7465, -73.9712, 'Highway',   40, 6);
