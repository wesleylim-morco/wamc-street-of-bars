DROP DATABASE IF EXISTS WAMC;
CREATE DATABASE WAMC;
USE WAMC;

-- report logic data fix test
-- 1. Create the lookup table for occupancy calculations
CREATE TABLE IF NOT EXISTS occupancy_weights (
    label VARCHAR(20) PRIMARY KEY,
    weight INT
);

-- 2. Populate the weights (This ensures 43% is calculated consistently)
INSERT IGNORE INTO occupancy_weights (label, weight) VALUES 
('empty', 0), 
('quiet', 25), 
('moderate', 50), 
('busy', 75), 
('packed', 100);

-- ========================
-- USERS
-- ========================
CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(100) UNIQUE NOT NULL,
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    role ENUM('customer','bar_owner','officer','city_council') NOT NULL,
    station_id VARCHAR(10),
    approval_status ENUM('pending','approved','rejected') NOT NULL,
    created_at DATETIME,
    approved_at DATETIME
);

-- ========================
-- DISTRICTS
-- ========================
CREATE TABLE districts (
    district_id INT PRIMARY KEY,
    name VARCHAR(100)
);

-- ========================
-- BARS
-- ========================
CREATE TABLE bars (
    bar_id INT PRIMARY KEY,
    district_id INT,
    name VARCHAR(100),
    address VARCHAR(255),
    capacity INT,
    approval_status VARCHAR(50),
    approved_at DATETIME,
    map_x INT,
    map_y INT,
    FOREIGN KEY (district_id) REFERENCES districts(district_id)
);

CREATE TABLE bars_in_district (
    bar_district_id INT AUTO_INCREMENT PRIMARY KEY,
    district_id INT,
    bar_id INT,
    FOREIGN KEY (district_id) REFERENCES districts(district_id),
    FOREIGN KEY (bar_id) REFERENCES bars(bar_id)
);

-- ========================
-- CITY COUNCILS
-- ========================
CREATE TABLE city_councils (
    council_id INT PRIMARY KEY,
    district_id INT,
    name VARCHAR(100),
    address VARCHAR(100),
    FOREIGN KEY (district_id) REFERENCES districts(district_id)
);

CREATE TABLE members_per_council (
    MPCC_id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(100),
    council_id INT,
    FOREIGN KEY (email) REFERENCES users(email),
    FOREIGN KEY (council_id) REFERENCES city_councils(council_id)
);

-- ========================
-- POLICE
-- ========================
CREATE TABLE police_stations (
    station_id INT PRIMARY KEY,
    name VARCHAR(100),
    address VARCHAR(300),
    district_id INT ,
    FOREIGN KEY (district_id) REFERENCES districts(district_id)
);

CREATE TABLE district_police (
    district_id INT,
    station_id INT,
    PRIMARY KEY (district_id, station_id),
    FOREIGN KEY (district_id) REFERENCES districts(district_id),
    FOREIGN KEY (station_id) REFERENCES police_stations(station_id)
);

CREATE TABLE officers_in_station(
    officers_in_station_id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(100),
    station_id INT,
    FOREIGN KEY (email) REFERENCES users(email),
    FOREIGN KEY (station_id) REFERENCES police_stations(station_id)
);

-- ========================
-- BAR OWNERSHIP
-- ========================
CREATE TABLE bar_ownership_history(
    history_id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(100),
    bar_id INT,
    license_id INT,
    start_date DATETIME,
    end_date DATETIME,
    is_owned BOOLEAN,
    notes VARCHAR(500),
    FOREIGN KEY (email) REFERENCES users(email),
    FOREIGN KEY (bar_id) REFERENCES bars(bar_id)
);

-- ========================
-- USER ACCESS
-- ========================
CREATE TABLE users_access_bar(
    bar_user_id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(100),
    bar_id INT,
    FOREIGN KEY (email) REFERENCES users(email),
    FOREIGN KEY (bar_id) REFERENCES bars(bar_id)
);

-- ========================
-- SENSORS
-- ========================
CREATE TABLE sensors(
    sensor_id INT PRIMARY KEY,
    bar_id INT,
    sensor_type ENUM('air quality','ldr','distance','camera'),
    location VARCHAR(50),
    registered_at DATETIME,
    is_active BOOLEAN,
    FOREIGN KEY (bar_id) REFERENCES bars(bar_id)
);

CREATE TABLE sensors_per_bar(
    sensors_per_bar_id INT AUTO_INCREMENT PRIMARY KEY,
    sensor_id INT,
    bar_id INT,
    date DATETIME,
    FOREIGN KEY (sensor_id) REFERENCES sensors(sensor_id),
    FOREIGN KEY (bar_id) REFERENCES bars(bar_id)
);

-- ========================
-- SENSOR READINGS
-- ========================
CREATE TABLE distance_readings(
    reading_id INT AUTO_INCREMENT PRIMARY KEY,
    sensor_id INT,
    distance_cm DECIMAL(6,2),
    occupancy ENUM('empty','quiet','moderate','busy','packed'),
    timestamp DATETIME,
    FOREIGN KEY (sensor_id) REFERENCES sensors(sensor_id)
);

CREATE TABLE camera_readings(
    reading_id INT AUTO_INCREMENT PRIMARY KEY,
    sensor_id INT,
    image_blob MEDIUMBLOB,
    image_ref VARCHAR(100),
    timestamp DATETIME,
    FOREIGN KEY (sensor_id) REFERENCES sensors(sensor_id)
);

CREATE TABLE ldr_readings(
	reading_id INT AUTO_INCREMENT PRIMARY KEY,
    sensor_id INT,
    adc_value INT,
    timestamp DATETIME,
    FOREIGN KEY (sensor_id) REFERENCES sensors(sensor_id)
);

CREATE TABLE aqi_readings(
	reading_id INT AUTO_INCREMENT PRIMARY KEY,
    sensor_id INT,
    adc_value INT,
    timestamp DATETIME,
    FOREIGN KEY (sensor_id) REFERENCES sensors(sensor_id)
);

-- ========================
-- SAMPLE DATA ------------
-- ========================

INSERT INTO users (email, username, password, role, approval_status, created_at, approved_at) VALUES
('alex@gmail.com','Alex','12345','customer','approved',NOW(),NOW()),
('chris@gmail.com','Chris','12345','bar_owner','approved',NOW(),NOW()),
('waseem@gmail.com','Waseem','12345','bar_owner','approved',NOW(),NOW()),
('daniel@gmail.com','Daniel','12345','bar_owner','approved',NOW(),NOW()),
('sergio@gmail.com','Sergio','12345','bar_owner','approved',NOW(),NOW()),
('albert@gmail.com','Albert','12345','officer','approved',NOW(),NOW()),
('miqueas@gmail.com','Miqueas','12345','officer','approved',NOW(),NOW()),
('robert@gmail.com','Robert','12345','officer','approved',NOW(),NOW()),
('wesley@gmail.com','Wesley','12345','city_council','approved',NOW(),NOW()),
('james@gmail.com','James','12345','city_council','approved',NOW(),NOW()),
('richard@gmail.com','Richard','12345','city_council','approved',NOW(),NOW());

INSERT INTO districts (district_id, name) VALUES
(1,'Downtown District'),
(2,'Financial District'),
(3,'Riverside District'),
(4,'Old Town District'),
(5,'University Area District'),
(6,'Tech Park District');

INSERT INTO bars (bar_id, district_id, name, address, capacity, approval_status, approved_at, map_x, map_y) VALUES
-- DISTRICT 1 BARS
(1,1,'Neon Nights','12 Main St',120,'approved',NOW(),10,20),
(2,1,'Pulse Club','45 King St',90,'approved',NOW(),20,30),

-- DISTRICT 2 BARS
(3,2,'Sky Lounge','88 Market St',200,'approved',NOW(),50,60),
(4,2,'Elite Club','100 Finance Ave',180,'approved',NOW(),55,65),

-- DISTRICT 3 BARS
(5,3,'River Bar','3 Water Rd',110,'approved',NOW(),15,35),
(6, 3, 'Panda Bar', '19 Birch Street', 150, 'approved', NOW(), 10,43),

-- DISTRICT 4 BARS
(7,4,'Vintage Pub','7 Old St',80,'approved',NOW(),25,45),

-- DISTRICT 5 BARS
(8,5,'Campus Bar','21 College Ave',140,'approved',NOW(),60,80),

-- DISTRICT 6 BARS 
(9,6,'Tech Brew','9 Innovation Dr',130,'approved',NOW(),75,90);

INSERT INTO bars_in_district (district_id, bar_id) VALUES
-- BARS IN DIS01
(1,1),(1,2),
-- BARS IN DIS02
(2,3),(2,4),
-- BARS IN DIS03
(3,5),(3,6),
-- BARS IN DIS04
(4,7),
-- BARS IN DIS05
(5,8),
-- BARS IN DIS06
(6,9);

INSERT INTO city_councils (council_id, district_id, name, address) VALUES
(1,1,'Downtown Council','1 Civic Plaza'),
(2,2,'Finance Council','22 Wall Street'),
(3,3,'Riverside Council','5 River Rd'),
(4,4,'Old Town Council','9 Heritage St'),
(5,5,'University Council','12 Campus Way'),
(6,6,'Tech Council','99 Innovation Blvd');

INSERT INTO members_per_council (email, council_id) VALUES
('wesley@gmail.com',1),
('james@gmail.com',2),
('richard@gmail.com',3),
('wesley@gmail.com',4),
('james@gmail.com',5),
('richard@gmail.com',6);

INSERT INTO police_stations (station_id, name, address, district_id) VALUES
(1,'Central Station','10 Justice Ave',1),
(2,'Finance Station','50 Market St',2),
(3,'Riverside Station','2 River Rd',3),
(4,'Old Town Station','6 Heritage St',4),
(5,'Campus Station','15 College Ave',5),
(6,'Tech Station','120 Innovation Blvd',6);

INSERT INTO district_police (district_id, station_id) VALUES
(1,1),
(2,2),
(3,3),
(4,4),
(5,5),
(6,6);

INSERT INTO officers_in_station (email, station_id) VALUES
('albert@gmail.com',1),
('miqueas@gmail.com',2),
('robert@gmail.com',3),
('albert@gmail.com',4),
('miqueas@gmail.com',5),
('robert@gmail.com',6);

INSERT INTO bar_ownership_history (email, bar_id, license_id, start_date, end_date, is_owned, notes) VALUES
('chris@gmail.com',1,101,'2022-01-01',NULL,1,'Active owner'),
('waseem@gmail.com',2,102,'2021-06-01',NULL,1,'Active owner'),
('daniel@gmail.com',3,103,'2020-03-15',NULL,1,'High-end bar'),
('chris@gmail.com',5,105,'2018-01-01','2022-12-31',0,'Sold'),
('waseem@gmail.com',6,106,'2023-07-01',NULL,1,'New ownership'),
('daniel@gmail.com',7,107,'2022-08-01',NULL,1,'Tech-themed bar'),
('sergio@gmail.com',8,108,'2021-11-01',NULL,1,'VIP club');

/*
INSERT INTO users_access_bar (email, bar_id) VALUES
('alex@gmail.com','1'),
('alex@gmail.com','2'),
('alex@gmail.com','3'),
('alex@gmail.com','6'),
('alex@gmail.com','8');
*/

INSERT INTO sensors (sensor_id, bar_id, sensor_type, location, registered_at, is_active) VALUES
(1,1,'ldr','entrance',NOW(),1),
(2,1,'air quality','main hall',NOW(),1),
(3,1,'distance','door',NOW(),1),
(4,'1','camera','ceiling',NOW(),1),

('5','2','ldr','entrance',NOW(),1),
('6','2','air quality','hall',NOW(),1),
('7','2','distance','door',NOW(),1),
('8','2','camera','ceiling',NOW(),1),

('9','3','ldr','entrance',NOW(),1),
('10','3','air quality','hall',NOW(),1),
('11','3','distance','door',NOW(),1),
('12','3','camera','ceiling',NOW(),1);

INSERT INTO sensors_per_bar (sensor_id, bar_id, date) VALUES
('1','1',NOW()),('2','1',NOW()),
('3','1',NOW()),('4','1',NOW()),
('5','2',NOW()),('6','2',NOW());

INSERT INTO distance_readings (sensor_id, distance_cm, occupancy, timestamp) VALUES
-- 1
('3',120,'empty','2025-03-28 18:00:00'),
('3',80,'quiet','2025-03-28 20:00:00'),
('3',50,'moderate','2025-03-28 22:00:00'),
('3',20,'packed','2025-03-29 00:00:00'),
('3',60,'moderate','2025-03-29 02:00:00'),
-- 2026 sample data to test cc weekly report
('3',120,'empty','2026-04-21 18:00:00'),
('3',80,'quiet','2026-04-21 20:00:00'),
('3',50,'moderate','2026-04-22 22:00:00'),
('3',20,'packed','2026-04-22 00:00:00'),
('3',60,'moderate','2026-04-23 02:00:00'),

-- 2
('7',110,'empty','2025-03-28 18:00:00'),
('7',90,'quiet','2025-03-28 20:00:00'),
('7',65,'moderate','2025-03-28 22:00:00'),
('7',30,'busy','2025-03-29 00:00:00'),
('7',70,'quiet','2025-03-29 02:00:00'),

-- 2026 sample data to test cc weekly report
('7',110,'empty','2026-04-21 18:00:00'),
('7',90,'quiet','2026-04-21 20:00:00'),
('7',65,'moderate','2026-04-22 22:00:00'),
('7',30,'busy','2026-04-22 00:00:00'),
('7',70,'quiet','2026-04-23 02:00:00');

INSERT INTO camera_readings (sensor_id, image_blob, image_ref, timestamp) VALUES
-- 1
('4',NULL,'bar1_1800.jpg','2025-03-28 18:00:00'),
('4',NULL,'bar1_2000.jpg','2025-03-28 20:00:00'),
('4',NULL,'bar1_2200.jpg','2025-03-28 22:00:00'),
('4',NULL,'bar1_0000.jpg','2025-03-29 00:00:00'),

-- 2
('8',NULL,'bar2_1800.jpg','2025-03-28 18:00:00'),
('8',NULL,'bar2_2200.jpg','2025-03-28 22:00:00'),
('8',NULL,'bar2_0000.jpg','2025-03-29 00:00:00');

INSERT INTO aqi_readings (sensor_id, adc_value, timestamp) VALUES
-- 1 air quality
('2',50,'2025-03-28 18:00:00'),
('2',90,'2025-03-28 20:00:00'),
('2',130,'2025-03-28 22:00:00'),
('2',180,'2025-03-29 00:00:00'),
('2',120,'2025-03-29 02:00:00'),

-- 2 air quality
('6',45,'2025-03-28 18:00:00'),
('6',85,'2025-03-28 20:00:00'),
('6',110,'2025-03-28 22:00:00'),
('6',150,'2025-03-29 00:00:00');

INSERT INTO ldr_readings (sensor_id, adc_value, timestamp) VALUES
-- 1 lighting
('1',900,'2025-03-28 18:00:00'), -- bright (empty)
('1',600,'2025-03-28 20:00:00'),
('1',300,'2025-03-28 22:00:00'), -- dim club lighting
('1',200,'2025-03-29 00:00:00'),

-- 2 lighting
('5',850,'2025-03-28 18:00:00'),
('5',500,'2025-03-28 21:00:00'),
('5',250,'2025-03-29 00:00:00');

-- MAP FIXING: District and map zooming Thresholds ==============================0

-- Update District 1: Downtown (Top-Left)
UPDATE bars SET map_x = 15, map_y = 15 WHERE bar_id = 1; -- Neon Nights
UPDATE bars SET map_x = 35, map_y = 25 WHERE bar_id = 2; -- Pulse Club

-- Update District 2: Financial (Top-Right)
UPDATE bars SET map_x = 65, map_y = 15 WHERE bar_id = 3; -- Sky Lounge
UPDATE bars SET map_x = 85, map_y = 30 WHERE bar_id = 4; -- Elite Club

-- Update District 3: Riverside (Middle-Left)
UPDATE bars SET map_x = 15, map_y = 60 WHERE bar_id = 5; -- River Bar
UPDATE bars SET map_x = 30, map_y = 75 WHERE bar_id = 6; -- Panda Bar

-- Update District 4: Old Town (Center)
UPDATE bars SET map_x = 50, map_y = 50 WHERE bar_id = 7; -- Vintage Pub

-- Update District 5: University (Bottom-Left)
UPDATE bars SET map_x = 20, map_y = 90 WHERE bar_id = 8; -- Campus Bar

-- Update District 6: Tech Park (Bottom-Right)
UPDATE bars SET map_x = 85, map_y = 85 WHERE bar_id = 9; -- Tech Brew

-- Add coordinate bounds to Districts for "Zoom to District" logic
ALTER TABLE districts 
ADD COLUMN min_x INT, 
ADD COLUMN max_x INT, 
ADD COLUMN min_y INT, 
ADD COLUMN max_y INT;

-- Populate the thresholds for your code to reference
UPDATE districts SET min_x=0,  max_x=45, min_y=0,  max_y=45 WHERE district_id=1; -- Downtown
UPDATE districts SET min_x=55, max_x=100,min_y=0,  max_y=45 WHERE district_id=2; -- Financial
UPDATE districts SET min_x=0,  max_x=45, min_y=55, max_y=85 WHERE district_id=3; -- Riverside
UPDATE districts SET min_x=45, max_x=55, min_y=45, max_y=55 WHERE district_id=4; -- Old Town

-- ============================================================
-- 1. COMPLETE DISTRICT BOUNDING BOXES
--    (Districts 1-4 already exist; add 5 & 6 which were missing)
-- ============================================================
 
UPDATE districts SET min_x=0,   max_x=45,  min_y=0,   max_y=45  WHERE district_id=1; -- Downtown      (top-left)
UPDATE districts SET min_x=55,  max_x=100, min_y=0,   max_y=45  WHERE district_id=2; -- Financial     (top-right)
UPDATE districts SET min_x=0,   max_x=45,  min_y=55,  max_y=85  WHERE district_id=3; -- Riverside     (middle-left)
UPDATE districts SET min_x=42,  max_x=58,  min_y=42,  max_y=58  WHERE district_id=4; -- Old Town      (center)
UPDATE districts SET min_x=10,  max_x=35,  min_y=82,  max_y=100 WHERE district_id=5; -- University    (bottom-left)
UPDATE districts SET min_x=72,  max_x=100, min_y=75,  max_y=100 WHERE district_id=6; -- Tech Park     (bottom-right)
 
 
-- ============================================================
-- 2. MAP STREETS TABLE
--    Each street has a fixed axis value (x for vertical streets,
--    y for horizontal streets) and belongs to a district.
-- ============================================================
 
CREATE TABLE IF NOT EXISTS map_streets (
    street_id   INT AUTO_INCREMENT PRIMARY KEY,
    district_id INT          NOT NULL,
    name        VARCHAR(100) NOT NULL,
    orientation ENUM('horizontal','vertical') NOT NULL DEFAULT 'horizontal',
    -- For horizontal streets: fixed y value (0-100).
    -- For vertical   streets: fixed x value (0-100).
    axis_value  DECIMAL(5,2) NOT NULL,
    FOREIGN KEY (district_id) REFERENCES districts(district_id)
);
 
INSERT INTO map_streets (district_id, name, orientation, axis_value) VALUES
-- District 1 – Downtown
(1, 'Main St',     'horizontal', 15.0),
(1, 'King St',     'horizontal', 25.0),
-- District 2 – Financial
(2, 'Market St',   'horizontal', 15.0),
(2, 'Finance Ave', 'horizontal', 30.0),
-- District 3 – Riverside
(3, 'Water Rd',    'horizontal', 60.0),
(3, 'Birch Street','horizontal', 75.0),
-- District 4 – Old Town
(4, 'Old St',      'horizontal', 50.0),
-- District 5 – University
(5, 'College Ave', 'horizontal', 90.0),
-- District 6 – Tech Park
(6, 'Innovation Dr','horizontal',85.0);
 
 
-- ============================================================
-- 3. COORDINATE-VALIDATION TRIGGER
--    Prevents inserting or updating a bar with map_x / map_y
--    outside its district's bounding box (with 5-unit padding).
-- ============================================================
 
DELIMITER $$
 
DROP TRIGGER IF EXISTS trg_bar_coords_insert$$
CREATE TRIGGER trg_bar_coords_insert
BEFORE INSERT ON bars
FOR EACH ROW
BEGIN
    DECLARE d_min_x INT; DECLARE d_max_x INT;
    DECLARE d_min_y INT; DECLARE d_max_y INT;
    DECLARE pad INT DEFAULT 5;
 
    SELECT min_x, max_x, min_y, max_y
      INTO d_min_x, d_max_x, d_min_y, d_max_y
      FROM districts
     WHERE district_id = NEW.district_id;
 
    -- Only validate when the district has bounds defined
    IF d_min_x IS NOT NULL THEN
        IF NEW.map_x < (d_min_x + pad) OR NEW.map_x > (d_max_x - pad)
        OR NEW.map_y < (d_min_y + pad) OR NEW.map_y > (d_max_y - pad) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Bar map_x/map_y is outside its district bounding box (5-unit padding enforced).';
        END IF;
    END IF;
END$$
 
DROP TRIGGER IF EXISTS trg_bar_coords_update$$
CREATE TRIGGER trg_bar_coords_update
BEFORE UPDATE ON bars
FOR EACH ROW
BEGIN
    DECLARE d_min_x INT; DECLARE d_max_x INT;
    DECLARE d_min_y INT; DECLARE d_max_y INT;
    DECLARE pad INT DEFAULT 5;
 
    -- Only fire when coordinates actually changed
    IF NEW.map_x <> OLD.map_x OR NEW.map_y <> OLD.map_y THEN
        SELECT min_x, max_x, min_y, max_y
          INTO d_min_x, d_max_x, d_min_y, d_max_y
          FROM districts
         WHERE district_id = NEW.district_id;
 
        IF d_min_x IS NOT NULL THEN
            IF NEW.map_x < (d_min_x + pad) OR NEW.map_x > (d_max_x - pad)
            OR NEW.map_y < (d_min_y + pad) OR NEW.map_y > (d_max_y - pad) THEN
                SIGNAL SQLSTATE '45000'
                    SET MESSAGE_TEXT = 'Bar map_x/map_y is outside its district bounding box (5-unit padding enforced).';
            END IF;
        END IF;
    END IF;
END$$
 
DELIMITER ;
 
 
-- ============================================================
-- 4. FIX BAR COORDINATES TO RESPECT NEW PADDED BOUNDS
--    (Some existing bars sat too close to district edges;
--     nudge them inside the 5-unit safe zone before the
--     trigger is active so the DB stays consistent.)
-- ============================================================
 
-- District 1 – Downtown  (safe zone: x 5-40, y 5-40)
UPDATE bars SET map_x=15, map_y=15 WHERE bar_id=1; -- Neon Nights
UPDATE bars SET map_x=35, map_y=25 WHERE bar_id=2; -- Pulse Club
 
-- District 2 – Financial (safe zone: x 60-95, y 5-40)
UPDATE bars SET map_x=65, map_y=15 WHERE bar_id=3; -- Sky Lounge
UPDATE bars SET map_x=85, map_y=30 WHERE bar_id=4; -- Elite Club
 
-- District 3 – Riverside (safe zone: x 5-40, y 60-80)
UPDATE bars SET map_x=15, map_y=62 WHERE bar_id=5; -- River Bar
UPDATE bars SET map_x=30, map_y=75 WHERE bar_id=6; -- Panda Bar
 
-- District 4 – Old Town  (safe zone: x 47-53, y 47-53)
UPDATE bars SET map_x=50, map_y=50 WHERE bar_id=7; -- Vintage Pub
 
-- District 5 – University (safe zone: x 15-30, y 87-95)
UPDATE bars SET map_x=20, map_y=90 WHERE bar_id=8; -- Campus Bar
 
-- District 6 – Tech Park  (safe zone: x 77-95, y 80-95)
UPDATE bars SET map_x=85, map_y=85 WHERE bar_id=9; -- Tech Brew
 
-- ====================================================================================
-- DISTRICT BORDER THRESHOLDS FOR CROWDEDNESS MAP
-- ====================================================================================
-- ROW 1 (top): Downtown | Financial | Old Town
UPDATE districts SET min_x=0,  max_x=33, min_y=0,  max_y=50 WHERE district_id=1; -- Downtown
UPDATE districts SET min_x=34, max_x=66, min_y=0,  max_y=50 WHERE district_id=2; -- Financial
UPDATE districts SET min_x=67, max_x=100,min_y=0,  max_y=50 WHERE district_id=4; -- Old Town

-- ROW 2 (bottom): Riverside | University | Tech Park
UPDATE districts SET min_x=0,  max_x=33, min_y=51, max_y=100 WHERE district_id=3; -- Riverside
UPDATE districts SET min_x=34, max_x=66, min_y=51, max_y=100 WHERE district_id=5; -- University
UPDATE districts SET min_x=67, max_x=100,min_y=51, max_y=100 WHERE district_id=6; -- Tech Park