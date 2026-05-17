-- =============================================================
-- WAMC_DB.sql  —  Core schema + seed data
-- Run this file first to create the database from scratch.
-- After running this, run WAMC_map_setup.sql for map features.
-- =============================================================

DROP DATABASE IF EXISTS WAMC;
CREATE DATABASE WAMC;
USE WAMC;

-- =============================================================
-- SCHEMA
-- =============================================================

-- Occupancy weights (used by report calculations)
CREATE TABLE occupancy_weights (
    label  VARCHAR(20) PRIMARY KEY,
    weight INT NOT NULL
);

-- Users
CREATE TABLE users (
    user_id         INT AUTO_INCREMENT PRIMARY KEY,
    email           VARCHAR(100) UNIQUE NOT NULL,
    username        VARCHAR(50)  UNIQUE NOT NULL,
    password        VARCHAR(255)        NOT NULL,
    role            ENUM('customer','bar_owner','officer','city_council') NOT NULL,
    station_id      VARCHAR(10),
    approval_status ENUM('pending','approved','rejected') NOT NULL,
    created_at      DATETIME,
    approved_at     DATETIME
);

-- Districts  (map bounding-box columns included — populated in seed data below)
CREATE TABLE districts (
    district_id INT PRIMARY KEY,
    name        VARCHAR(100),
    min_x       INT,
    max_x       INT,
    min_y       INT,
    max_y       INT
);

-- Bars
CREATE TABLE bars (
    bar_id          INT PRIMARY KEY,
    district_id     INT,
    name            VARCHAR(100),
    address         VARCHAR(255),
    capacity        INT,
    approval_status VARCHAR(50),
    approved_at     DATETIME,
    map_x           INT,
    map_y           INT,
    FOREIGN KEY (district_id) REFERENCES districts(district_id)
);

CREATE TABLE bars_in_district (
    bar_district_id INT AUTO_INCREMENT PRIMARY KEY,
    district_id     INT,
    bar_id          INT,
    FOREIGN KEY (district_id) REFERENCES districts(district_id),
    FOREIGN KEY (bar_id)      REFERENCES bars(bar_id)
);

-- City Councils
CREATE TABLE city_councils (
    council_id  INT PRIMARY KEY,
    district_id INT,
    name        VARCHAR(100),
    address     VARCHAR(100),
    FOREIGN KEY (district_id) REFERENCES districts(district_id)
);

CREATE TABLE members_per_council (
    MPCC_id    INT AUTO_INCREMENT PRIMARY KEY,
    email      VARCHAR(100),
    council_id INT,
    FOREIGN KEY (email)      REFERENCES users(email),
    FOREIGN KEY (council_id) REFERENCES city_councils(council_id)
);

-- Police
CREATE TABLE police_stations (
    station_id  INT PRIMARY KEY,
    name        VARCHAR(100),
    address     VARCHAR(300),
    district_id INT,
    FOREIGN KEY (district_id) REFERENCES districts(district_id)
);

CREATE TABLE district_police (
    district_id INT,
    station_id  INT,
    PRIMARY KEY (district_id, station_id),
    FOREIGN KEY (district_id) REFERENCES districts(district_id),
    FOREIGN KEY (station_id)  REFERENCES police_stations(station_id)
);

CREATE TABLE officers_in_station (
    officers_in_station_id INT AUTO_INCREMENT PRIMARY KEY,
    email                  VARCHAR(100),
    station_id             INT,
    FOREIGN KEY (email)      REFERENCES users(email),
    FOREIGN KEY (station_id) REFERENCES police_stations(station_id)
);

-- Bar ownership
CREATE TABLE bar_ownership_history (
    history_id INT AUTO_INCREMENT PRIMARY KEY,
    email      VARCHAR(100),
    bar_id     INT,
    license_id INT,
    start_date DATETIME,
    end_date   DATETIME,
    is_owned   BOOLEAN,
    notes      VARCHAR(500),
    FOREIGN KEY (email)  REFERENCES users(email),
    FOREIGN KEY (bar_id) REFERENCES bars(bar_id)
);

-- User-bar access
CREATE TABLE users_access_bar (
    bar_user_id INT AUTO_INCREMENT PRIMARY KEY,
    email       VARCHAR(100),
    bar_id      INT,
    FOREIGN KEY (email)  REFERENCES users(email),
    FOREIGN KEY (bar_id) REFERENCES bars(bar_id)
);

-- Sensors
CREATE TABLE sensors (
    sensor_id    INT PRIMARY KEY,
    bar_id       INT,
    sensor_type  ENUM('air quality','ldr','distance','camera'),
    location     VARCHAR(50),
    registered_at DATETIME,
    is_active    BOOLEAN,
    FOREIGN KEY (bar_id) REFERENCES bars(bar_id)
);

CREATE TABLE sensors_per_bar (
    sensors_per_bar_id INT AUTO_INCREMENT PRIMARY KEY,
    sensor_id          INT,
    bar_id             INT,
    date               DATETIME,
    FOREIGN KEY (sensor_id) REFERENCES sensors(sensor_id),
    FOREIGN KEY (bar_id)    REFERENCES bars(bar_id)
);

-- Sensor readings
CREATE TABLE distance_readings (
    reading_id  INT AUTO_INCREMENT PRIMARY KEY,
    sensor_id   INT,
    distance_cm DECIMAL(6,2),
    occupancy   ENUM('empty','quiet','moderate','busy','packed'),
    timestamp   DATETIME,
    FOREIGN KEY (sensor_id) REFERENCES sensors(sensor_id)
);

CREATE TABLE camera_readings (
    reading_id INT AUTO_INCREMENT PRIMARY KEY,
    sensor_id  INT,
    image_blob MEDIUMBLOB,
    image_ref  VARCHAR(100),
    timestamp  DATETIME,
    FOREIGN KEY (sensor_id) REFERENCES sensors(sensor_id)
);

CREATE TABLE ldr_readings (
    reading_id INT AUTO_INCREMENT PRIMARY KEY,
    sensor_id  INT,
    adc_value  INT,
    timestamp  DATETIME,
    FOREIGN KEY (sensor_id) REFERENCES sensors(sensor_id)
);

CREATE TABLE aqi_readings (
    reading_id INT AUTO_INCREMENT PRIMARY KEY,
    sensor_id  INT,
    adc_value  INT,
    timestamp  DATETIME,
    FOREIGN KEY (sensor_id) REFERENCES sensors(sensor_id)
);

-- =============================================================
-- SEED DATA
-- =============================================================

INSERT INTO occupancy_weights (label, weight) VALUES
('empty',    0),
('quiet',   25),
('moderate',50),
('busy',    75),
('packed', 100);

INSERT INTO users (email, username, password, role, approval_status, created_at, approved_at) VALUES
('alex@gmail.com',    'Alex',    '12345', 'customer',     'approved', NOW(), NOW()),
('chris@gmail.com',   'Chris',   '12345', 'bar_owner',    'approved', NOW(), NOW()),
('waseem@gmail.com',  'Waseem',  '12345', 'bar_owner',    'approved', NOW(), NOW()),
('daniel@gmail.com',  'Daniel',  '12345', 'bar_owner',    'approved', NOW(), NOW()),
('sergio@gmail.com',  'Sergio',  '12345', 'bar_owner',    'approved', NOW(), NOW()),
('albert@gmail.com',  'Albert',  '12345', 'officer',      'approved', NOW(), NOW()),
('miqueas@gmail.com', 'Miqueas', '12345', 'officer',      'approved', NOW(), NOW()),
('robert@gmail.com',  'Robert',  '12345', 'officer',      'approved', NOW(), NOW()),
('wesley@gmail.com',  'Wesley',  '12345', 'city_council', 'approved', NOW(), NOW()),
('james@gmail.com',   'James',   '12345', 'city_council', 'approved', NOW(), NOW()),
('richard@gmail.com', 'Richard', '12345', 'city_council', 'approved', NOW(), NOW());

-- Districts — bounds follow the 3×2 seamless grid (0–100 world units)
-- ROW 1 (y 0–50):   Downtown | Financial | Old Town
-- ROW 2 (y 50–100): Riverside | University | Tech Park
INSERT INTO districts (district_id, name, min_x, max_x, min_y, max_y) VALUES
(1, 'Downtown District',        0,  33,  0,  50),
(2, 'Financial District',      33,  67,  0,  50),
(3, 'Riverside District',       0,  33, 50, 100),
(4, 'Old Town District',       67, 100,  0,  50),
(5, 'University Area District',33,  67, 50, 100),
(6, 'Tech Park District',      67, 100, 50, 100);

-- Bars — coordinates placed beside their street address (safe zones respected)
-- Safe zone = district bounds ± 5 padding (enforced by triggers in map_setup)
INSERT INTO bars (bar_id, district_id, name, address, capacity, approval_status, approved_at, map_x, map_y) VALUES
-- Downtown  (safe: x 5–28, y 5–45)
(1, 1, 'Neon Nights',  '12 Main St',       120, 'approved', NOW(), 13, 16),
(2, 1, 'Pulse Club',   '45 King St',        90, 'approved', NOW(), 21, 39),
-- Financial (safe: x 38–62, y 5–45)
(3, 2, 'Sky Lounge',   '88 Market St',     200, 'approved', NOW(), 45, 22),
(4, 2, 'Elite Club',   '100 Finance Ave',  180, 'approved', NOW(), 56, 30),
-- Riverside (safe: x 5–28, y 55–95)
(5, 3, 'River Bar',    '3 Water Rd',       110, 'approved', NOW(), 13, 66),
(6, 3, 'Panda Bar',    '19 Birch Street',  150, 'approved', NOW(), 21, 74),
-- Old Town  (safe: x 72–95, y 5–45)
(7, 4, 'Vintage Pub',  '7 Old St',          80, 'approved', NOW(), 79, 32),
-- University (safe: x 38–62, y 55–95)
(8, 5, 'Campus Bar',   '21 College Ave',   140, 'approved', NOW(), 45, 68),
-- Tech Park (safe: x 72–95, y 55–95)
(9, 6, 'Tech Brew',    '9 Innovation Dr',  130, 'approved', NOW(), 79, 68);

INSERT INTO bars_in_district (district_id, bar_id) VALUES
(1,1),(1,2),
(2,3),(2,4),
(3,5),(3,6),
(4,7),
(5,8),
(6,9);

INSERT INTO city_councils (council_id, district_id, name, address) VALUES
(1, 1, 'Downtown Council',    '1 Civic Plaza'),
(2, 2, 'Finance Council',     '22 Wall Street'),
(3, 3, 'Riverside Council',   '5 River Rd'),
(4, 4, 'Old Town Council',    '9 Heritage St'),
(5, 5, 'University Council',  '12 Campus Way'),
(6, 6, 'Tech Council',        '99 Innovation Blvd');

INSERT INTO members_per_council (email, council_id) VALUES
('wesley@gmail.com',  1),
('james@gmail.com',   2),
('richard@gmail.com', 3),
('wesley@gmail.com',  4),
('james@gmail.com',   5),
('richard@gmail.com', 6);

INSERT INTO police_stations (station_id, name, address, district_id) VALUES
(1, 'Central Station',   '10 Justice Ave',       1),
(2, 'Finance Station',   '50 Market St',         2),
(3, 'Riverside Station', '2 River Rd',           3),
(4, 'Old Town Station',  '6 Heritage St',        4),
(5, 'Campus Station',    '15 College Ave',       5),
(6, 'Tech Station',      '120 Innovation Blvd',  6);

INSERT INTO district_police (district_id, station_id) VALUES
(1,1),(2,2),(3,3),(4,4),(5,5),(6,6);

INSERT INTO officers_in_station (email, station_id) VALUES
('albert@gmail.com',  1),
('miqueas@gmail.com', 2),
('robert@gmail.com',  3),
('albert@gmail.com',  4),
('miqueas@gmail.com', 5),
('robert@gmail.com',  6);

INSERT INTO bar_ownership_history (email, bar_id, license_id, start_date, end_date, is_owned, notes) VALUES
('chris@gmail.com',   1, 101, '2022-01-01', NULL,         1, 'Active owner'),
('waseem@gmail.com',  2, 102, '2021-06-01', NULL,         1, 'Active owner'),
('daniel@gmail.com',  3, 103, '2020-03-15', NULL,         1, 'High-end bar'),
('chris@gmail.com',   5, 105, '2018-01-01', '2022-12-31', 0, 'Sold'),
('waseem@gmail.com',  6, 106, '2023-07-01', NULL,         1, 'New ownership'),
('daniel@gmail.com',  7, 107, '2022-08-01', NULL,         1, 'Tech-themed bar'),
('sergio@gmail.com',  8, 108, '2021-11-01', NULL,         1, 'VIP club');

INSERT INTO sensors (sensor_id, bar_id, sensor_type, location, registered_at, is_active) VALUES
(1,  1, 'ldr',         'entrance',  NOW(), 1),
(2,  1, 'air quality', 'main hall', NOW(), 1),
(3,  1, 'distance',    'door',      NOW(), 1),
(4,  1, 'camera',      'ceiling',   NOW(), 1),
(5,  2, 'ldr',         'entrance',  NOW(), 1),
(6,  2, 'air quality', 'hall',      NOW(), 1),
(7,  2, 'distance',    'door',      NOW(), 1),
(8,  2, 'camera',      'ceiling',   NOW(), 1),
(9,  3, 'ldr',         'entrance',  NOW(), 1),
(10, 3, 'air quality', 'hall',      NOW(), 1),
(11, 3, 'distance',    'door',      NOW(), 1),
(12, 3, 'camera',      'ceiling',   NOW(), 1);

INSERT INTO sensors_per_bar (sensor_id, bar_id, date) VALUES
(1,1,NOW()),(2,1,NOW()),(3,1,NOW()),(4,1,NOW()),
(5,2,NOW()),(6,2,NOW());

-- Distance readings — 2025 historical + 2026 data for weekly report testing
INSERT INTO distance_readings (sensor_id, distance_cm, occupancy, timestamp) VALUES
(3, 120, 'empty',    '2025-03-28 18:00:00'),
(3,  80, 'quiet',    '2025-03-28 20:00:00'),
(3,  50, 'moderate', '2025-03-28 22:00:00'),
(3,  20, 'packed',   '2025-03-29 00:00:00'),
(3,  60, 'moderate', '2025-03-29 02:00:00'),
(3, 120, 'empty',    '2026-04-21 18:00:00'),
(3,  80, 'quiet',    '2026-04-21 20:00:00'),
(3,  50, 'moderate', '2026-04-22 22:00:00'),
(3,  20, 'packed',   '2026-04-22 00:00:00'),
(3,  60, 'moderate', '2026-04-23 02:00:00'),
(7, 110, 'empty',    '2025-03-28 18:00:00'),
(7,  90, 'quiet',    '2025-03-28 20:00:00'),
(7,  65, 'moderate', '2025-03-28 22:00:00'),
(7,  30, 'busy',     '2025-03-29 00:00:00'),
(7,  70, 'quiet',    '2025-03-29 02:00:00'),
(7, 110, 'empty',    '2026-04-21 18:00:00'),
(7,  90, 'quiet',    '2026-04-21 20:00:00'),
(7,  65, 'moderate', '2026-04-22 22:00:00'),
(7,  30, 'busy',     '2026-04-22 00:00:00'),
(7,  70, 'quiet',    '2026-04-23 02:00:00');

INSERT INTO camera_readings (sensor_id, image_blob, image_ref, timestamp) VALUES
(4, NULL, 'bar1_1800.jpg', '2025-03-28 18:00:00'),
(4, NULL, 'bar1_2000.jpg', '2025-03-28 20:00:00'),
(4, NULL, 'bar1_2200.jpg', '2025-03-28 22:00:00'),
(4, NULL, 'bar1_0000.jpg', '2025-03-29 00:00:00'),
(8, NULL, 'bar2_1800.jpg', '2025-03-28 18:00:00'),
(8, NULL, 'bar2_2200.jpg', '2025-03-28 22:00:00'),
(8, NULL, 'bar2_0000.jpg', '2025-03-29 00:00:00');

INSERT INTO aqi_readings (sensor_id, adc_value, timestamp) VALUES
(2,  50, '2025-03-28 18:00:00'),
(2,  90, '2025-03-28 20:00:00'),
(2, 130, '2025-03-28 22:00:00'),
(2, 180, '2025-03-29 00:00:00'),
(2, 120, '2025-03-29 02:00:00'),
(6,  45, '2025-03-28 18:00:00'),
(6,  85, '2025-03-28 20:00:00'),
(6, 110, '2025-03-28 22:00:00'),
(6, 150, '2025-03-29 00:00:00');

INSERT INTO ldr_readings (sensor_id, adc_value, timestamp) VALUES
(1, 900, '2025-03-28 18:00:00'),
(1, 600, '2025-03-28 20:00:00'),
(1, 300, '2025-03-28 22:00:00'),
(1, 200, '2025-03-29 00:00:00'),
(5, 850, '2025-03-28 18:00:00'),
(5, 500, '2025-03-28 21:00:00'),
(5, 250, '2025-03-29 00:00:00');