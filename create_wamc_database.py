import mysql.connector
from mysql.connector import Error


SQL_SCRIPT = """
DROP DATABASE IF EXISTS WAMC;
CREATE DATABASE WAMC;
USE WAMC;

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

CREATE TABLE districts (
    district_id INT PRIMARY KEY,
    name VARCHAR(100)
);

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

CREATE TABLE police_stations (
    station_id INT PRIMARY KEY,
    name VARCHAR(100),
    address VARCHAR(300),
    district_id INT,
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

CREATE TABLE bar_ownership_history(
    history_id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(100),
    bar_id INT,
    license_id VARCHAR(10),
    start_date DATETIME,
    end_date DATETIME,
    is_owned BOOLEAN,
    notes VARCHAR(500),
    FOREIGN KEY (email) REFERENCES users(email),
    FOREIGN KEY (bar_id) REFERENCES bars(bar_id)
);

CREATE TABLE users_access_bar(
    bar_user_id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(100),
    bar_id INT,
    FOREIGN KEY (email) REFERENCES users(email),
    FOREIGN KEY (bar_id) REFERENCES bars(bar_id)
);

CREATE TABLE sensors(
    sensor_id INT AUTO_INCREMENT PRIMARY KEY,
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

CREATE TABLE messages (
    message_id     INT AUTO_INCREMENT PRIMARY KEY,
    sender_email   VARCHAR(100) NOT NULL,
    receiver_email VARCHAR(100) NOT NULL,
    subject        VARCHAR(200),
    body           TEXT,
    is_read        BOOLEAN DEFAULT FALSE,
    timestamp      DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (sender_email)   REFERENCES users(email),
    FOREIGN KEY (receiver_email) REFERENCES users(email)
);

CREATE TABLE bar_requests (
    request_id INT AUTO_INCREMENT PRIMARY KEY,
    customer_email VARCHAR(100) NOT NULL,
    bar_name VARCHAR(100) NOT NULL,
    bar_address VARCHAR(255) NOT NULL,
    license_type VARCHAR(100) NOT NULL,
    district_id INT(10) NOT NULL,
    status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending',
    submitted_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    reviewed_at DATETIME,
    reviewed_by VARCHAR(100),
    FOREIGN KEY (customer_email) REFERENCES users(email),
    FOREIGN KEY (district_id) REFERENCES districts(district_id),
    FOREIGN KEY (reviewed_by) REFERENCES users(email)
);

CREATE TABLE bar_request_sensors (
    request_sensor_id INT AUTO_INCREMENT PRIMARY KEY,
    request_id INT NOT NULL,
    sensor_type ENUM('air quality','ldr','distance','camera') NOT NULL,
    location VARCHAR(50) NOT NULL,
    FOREIGN KEY (request_id) REFERENCES bar_requests(request_id)
);

CREATE TABLE bar_transfer_requests (
    transfer_id INT AUTO_INCREMENT PRIMARY KEY,
    bar_id INT NOT NULL,
    current_owner_email VARCHAR(100) NOT NULL,
    new_owner_email VARCHAR(100) NOT NULL,
    status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending',
    requested_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    reviewed_at DATETIME,
    reviewed_by VARCHAR(100),
    notes TEXT,
    FOREIGN KEY (bar_id) REFERENCES bars(bar_id),
    FOREIGN KEY (current_owner_email) REFERENCES users(email),
    FOREIGN KEY (new_owner_email) REFERENCES users(email),
    FOREIGN KEY (reviewed_by) REFERENCES users(email)
);

CREATE TABLE bar_update_requests (
    update_id INT AUTO_INCREMENT PRIMARY KEY,
    bar_id INT NOT NULL,
    owner_email VARCHAR(100) NOT NULL,
    new_name VARCHAR(100),
    new_address VARCHAR(255),
    new_capacity INT,
    reason TEXT,
    status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending',
    requested_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    reviewed_at DATETIME,
    reviewed_by VARCHAR(100),
    FOREIGN KEY (bar_id) REFERENCES bars(bar_id),
    FOREIGN KEY (owner_email) REFERENCES users(email),
    FOREIGN KEY (reviewed_by) REFERENCES users(email)
);

CREATE TABLE sensor_add_requests (
    sensor_request_id INT AUTO_INCREMENT PRIMARY KEY,
    bar_id INT NOT NULL,
    owner_email VARCHAR(100) NOT NULL,
    status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending',
    requested_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    reviewed_at DATETIME,
    reviewed_by VARCHAR(100),
    FOREIGN KEY (bar_id) REFERENCES bars(bar_id),
    FOREIGN KEY (owner_email) REFERENCES users(email),
    FOREIGN KEY (reviewed_by) REFERENCES users(email)
);

CREATE TABLE sensor_add_request_items (
    sensor_item_id INT AUTO_INCREMENT PRIMARY KEY,
    sensor_request_id INT NOT NULL,
    sensor_type ENUM('air quality','ldr','distance','camera') NOT NULL,
    location VARCHAR(50) NOT NULL,
    FOREIGN KEY (sensor_request_id) REFERENCES sensor_add_requests(sensor_request_id)
);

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
('1','Downtown'),
('2','Financial District'),
('3','Riverside'),
('4','Old Town'),
('5','University Area'),
('6','Tech Park');

INSERT INTO bars (bar_id, district_id, name, address, capacity, approval_status, approved_at, map_x, map_y) VALUES
('1','1','Neon Nights','12 Main St',120,'approved',NOW(),10,20),
('2','1','Pulse Club','45 King St',90,'approved',NOW(),20,30),
('3','2','Sky Lounge','88 Market St',200,'approved',NOW(),50,60),
('4','3','River Bar','3 Water Rd',110,'approved',NOW(),15,35),
('5','4','Vintage Pub','7 Old St',80,'approved',NOW(),25,45),
('6','5','Campus Bar','21 College Ave',140,'approved',NOW(),60,80),
('7','6','Tech Brew','9 Innovation Dr',130,'approved',NOW(),75,90),
('8','2','Elite Club','100 Finance Ave',180,'approved',NOW(),55,65);

INSERT INTO bars_in_district (district_id, bar_id) VALUES
('1','1'),('1','2'),
('2','3'),('2','8'),
('3','4'),
('4','5'),
('5','6'),
('6','7');

INSERT INTO city_councils (council_id, district_id, name, address) VALUES
('1','1','Downtown Council','1 Civic Plaza'),
('2','2','Finance Council','22 Wall Street'),
('3','3','Riverside Council','5 River Rd'),
('4','4','Old Town Council','9 Heritage St'),
('5','5','University Council','12 Campus Way'),
('6','6','Tech Council','99 Innovation Blvd');

INSERT INTO members_per_council (email, council_id) VALUES
('wesley@gmail.com','1'),
('james@gmail.com','2'),
('richard@gmail.com','3'),
('wesley@gmail.com','4'),
('james@gmail.com','5'),
('richard@gmail.com','6');

INSERT INTO police_stations (station_id, name, address, district_id) VALUES
('1','Central Station','10 Justice Ave','1'),
('2','Finance Station','50 Market St','2'),
('3','Riverside Station','2 River Rd','3'),
('4','Old Town Station','6 Heritage St','4'),
('5','Campus Station','15 College Ave','5'),
('6','Tech Station','120 Innovation Blvd','6');

INSERT INTO district_police (district_id, station_id) VALUES
('1','1'),('2','2'),('3','3'),('4','4'),('5','5'),('6','6');

INSERT INTO officers_in_station (email, station_id) VALUES
('albert@gmail.com','1'),
('miqueas@gmail.com','2'),
('robert@gmail.com','3'),
('albert@gmail.com','4'),
('miqueas@gmail.com','5'),
('robert@gmail.com','6');

INSERT INTO bar_ownership_history (email, bar_id, license_id, start_date, end_date, is_owned, notes) VALUES
('chris@gmail.com','1',101,'2022-01-01',NULL,1,'Active owner'),
('waseem@gmail.com','2',102,'2021-06-01',NULL,1,'Active owner'),
('daniel@gmail.com','3',103,'2020-03-15',NULL,1,'High-end bar'),
('sergio@gmail.com','4',104,'2019-05-10',NULL,1,'Live music venue'),
('chris@gmail.com','5',105,'2018-01-01','2022-12-31',0,'Sold'),
('waseem@gmail.com','6',106,'2023-07-01',NULL,1,'New ownership'),
('daniel@gmail.com','7',107,'2022-08-01',NULL,1,'Tech-themed bar'),
('sergio@gmail.com','8',108,'2021-11-01',NULL,1,'VIP club');

INSERT INTO users_access_bar (email, bar_id) VALUES
('alex@gmail.com','1'),
('alex@gmail.com','2'),
('alex@gmail.com','3'),
('alex@gmail.com','6'),
('alex@gmail.com','8');

-- ── SENSORS: bars 1-3 full set, bars 4-8 distance only (map needs it)
-- Full sensors: bar1=1-4, bar2=5-8, bar3=9-12
-- Distance only: bar4=13, bar5=14, bar6=15, bar7=16, bar8=17
INSERT INTO sensors (sensor_id, bar_id, sensor_type, location, registered_at, is_active) VALUES
('1','1','ldr','entrance',NOW(),1),
('2','1','air quality','main hall',NOW(),1),
('3','1','distance','door',NOW(),1),
('4','1','camera','ceiling',NOW(),1),
('5','2','ldr','entrance',NOW(),1),
('6','2','air quality','hall',NOW(),1),
('7','2','distance','door',NOW(),1),
('8','2','camera','ceiling',NOW(),1),
('9','3','ldr','entrance',NOW(),1),
('10','3','air quality','hall',NOW(),1),
('11','3','distance','door',NOW(),1),
('12','3','camera','ceiling',NOW(),1),
('13','4','distance','door',NOW(),1),
('14','5','distance','door',NOW(),1),
('15','6','distance','door',NOW(),1),
('16','7','distance','door',NOW(),1),
('17','8','distance','door',NOW(),1);

INSERT INTO sensors_per_bar (sensor_id, bar_id, date) VALUES
('1','1',NOW()),('2','1',NOW()),('3','1',NOW()),('4','1',NOW()),
('5','2',NOW()),('6','2',NOW()),('7','2',NOW()),('8','2',NOW()),
('9','3',NOW()),('10','3',NOW()),('11','3',NOW()),('12','3',NOW()),
('13','4',NOW()),
('14','5',NOW()),
('15','6',NOW()),
('16','7',NOW()),
('17','8',NOW());

INSERT INTO distance_readings (sensor_id, distance_cm, occupancy, timestamp) VALUES
('3',120,'empty','2025-03-28 18:00:00'),
('3',80,'quiet','2025-03-28 20:00:00'),
('3',50,'moderate','2025-03-28 22:00:00'),
('3',20,'packed','2025-03-29 00:00:00'),
('3',60,'moderate','2025-03-29 02:00:00'),
('7',110,'empty','2025-03-28 18:00:00'),
('7',90,'quiet','2025-03-28 20:00:00'),
('7',65,'moderate','2025-03-28 22:00:00'),
('7',30,'busy','2025-03-29 00:00:00'),
('7',70,'quiet','2025-03-29 02:00:00');

INSERT INTO camera_readings (sensor_id, image_blob, image_ref, timestamp) VALUES
('4',NULL,'bar1_1800.jpg','2025-03-28 18:00:00'),
('4',NULL,'bar1_2000.jpg','2025-03-28 20:00:00'),
('4',NULL,'bar1_2200.jpg','2025-03-28 22:00:00'),
('4',NULL,'bar1_0000.jpg','2025-03-29 00:00:00'),
('8',NULL,'bar2_1800.jpg','2025-03-28 18:00:00'),
('8',NULL,'bar2_2200.jpg','2025-03-28 22:00:00'),
('8',NULL,'bar2_0000.jpg','2025-03-29 00:00:00');

INSERT INTO aqi_readings (sensor_id, adc_value, timestamp) VALUES
('2',50,'2025-03-28 18:00:00'),
('2',90,'2025-03-28 20:00:00'),
('2',130,'2025-03-28 22:00:00'),
('2',180,'2025-03-29 00:00:00'),
('2',120,'2025-03-29 02:00:00'),
('6',45,'2025-03-28 18:00:00'),
('6',85,'2025-03-28 20:00:00'),
('6',110,'2025-03-28 22:00:00'),
('6',150,'2025-03-29 00:00:00');

INSERT INTO ldr_readings (sensor_id, adc_value, timestamp) VALUES
('1',900,'2025-03-28 18:00:00'),
('1',600,'2025-03-28 20:00:00'),
('1',300,'2025-03-28 22:00:00'),
('1',200,'2025-03-29 00:00:00'),
('5',850,'2025-03-28 18:00:00'),
('5',500,'2025-03-28 21:00:00'),
('5',250,'2025-03-29 00:00:00');
"""

CC_REPORT_DATA_SCRIPT = """
-- ============================================================
-- SEED: Apr 26 - May 7 2026  (lull then busy spike)
-- Lull  Apr 26-30 : quieter occupancy, better air quality
-- Busy  May 01-07 : packed nights, worse air (Weekly spike)
-- Tables: distance_readings, aqi_readings, ldr_readings
-- ============================================================

INSERT INTO distance_readings (sensor_id, distance_cm, occupancy, timestamp) VALUES
('3', 113.8, 'quiet', '2026-04-26 18:00:00'),
('7', 94.8, 'quiet', '2026-04-26 18:00:00'),
('3', 99.1, 'quiet', '2026-04-26 19:00:00'),
('7', 87.6, 'quiet', '2026-04-26 19:00:00'),
('3', 86.3, 'quiet', '2026-04-26 20:00:00'),
('7', 81.1, 'quiet', '2026-04-26 20:00:00'),
('3', 63.3, 'moderate', '2026-04-26 21:00:00'),
('7', 55.8, 'moderate', '2026-04-26 21:00:00'),
('3', 56.9, 'moderate', '2026-04-26 22:00:00'),
('7', 60.0, 'moderate', '2026-04-26 22:00:00'),
('3', 40.0, 'moderate', '2026-04-26 23:00:00'),
('7', 59.6, 'moderate', '2026-04-26 23:00:00'),
('3', 22.5, 'busy', '2026-04-27 00:00:00'),
('7', 25.6, 'busy', '2026-04-27 00:00:00'),
('3', 46.6, 'moderate', '2026-04-27 01:00:00'),
('7', 48.1, 'moderate', '2026-04-27 01:00:00'),
('3', 79.8, 'quiet', '2026-04-27 02:00:00'),
('7', 91.3, 'quiet', '2026-04-27 02:00:00'),
('3', 111.4, 'quiet', '2026-04-27 03:00:00'),
('7', 103.2, 'quiet', '2026-04-27 03:00:00'),
('3', 111.3, 'quiet', '2026-04-27 18:00:00'),
('7', 90.4, 'quiet', '2026-04-27 18:00:00'),
('3', 92.9, 'quiet', '2026-04-27 19:00:00'),
('7', 82.6, 'quiet', '2026-04-27 19:00:00'),
('3', 77.6, 'quiet', '2026-04-27 20:00:00'),
('7', 96.3, 'quiet', '2026-04-27 20:00:00'),
('3', 56.2, 'moderate', '2026-04-27 21:00:00'),
('7', 52.3, 'moderate', '2026-04-27 21:00:00'),
('3', 61.2, 'moderate', '2026-04-27 22:00:00'),
('7', 60.7, 'moderate', '2026-04-27 22:00:00'),
('3', 56.6, 'moderate', '2026-04-27 23:00:00'),
('7', 39.5, 'moderate', '2026-04-27 23:00:00'),
('3', 32.1, 'busy', '2026-04-28 00:00:00'),
('7', 21.9, 'busy', '2026-04-28 00:00:00'),
('3', 48.1, 'moderate', '2026-04-28 01:00:00'),
('7', 55.9, 'moderate', '2026-04-28 01:00:00'),
('3', 81.1, 'quiet', '2026-04-28 02:00:00'),
('7', 91.4, 'quiet', '2026-04-28 02:00:00'),
('3', 102.4, 'quiet', '2026-04-28 03:00:00'),
('7', 114.5, 'quiet', '2026-04-28 03:00:00'),
('3', 122.8, 'quiet', '2026-04-28 18:00:00'),
('7', 88.6, 'quiet', '2026-04-28 18:00:00'),
('3', 87.6, 'quiet', '2026-04-28 19:00:00'),
('7', 84.4, 'quiet', '2026-04-28 19:00:00'),
('3', 77.1, 'quiet', '2026-04-28 20:00:00'),
('7', 98.8, 'quiet', '2026-04-28 20:00:00'),
('3', 48.0, 'moderate', '2026-04-28 21:00:00'),
('7', 47.3, 'moderate', '2026-04-28 21:00:00'),
('3', 58.9, 'moderate', '2026-04-28 22:00:00'),
('7', 58.0, 'moderate', '2026-04-28 22:00:00');
INSERT INTO distance_readings (sensor_id, distance_cm, occupancy, timestamp) VALUES
('3', 47.1, 'moderate', '2026-04-28 23:00:00'),
('7', 50.3, 'moderate', '2026-04-28 23:00:00'),
('3', 21.3, 'busy', '2026-04-29 00:00:00'),
('7', 30.4, 'busy', '2026-04-29 00:00:00'),
('3', 54.9, 'moderate', '2026-04-29 01:00:00'),
('7', 56.7, 'moderate', '2026-04-29 01:00:00'),
('3', 75.3, 'quiet', '2026-04-29 02:00:00'),
('7', 89.4, 'quiet', '2026-04-29 02:00:00'),
('3', 116.3, 'quiet', '2026-04-29 03:00:00'),
('7', 90.6, 'quiet', '2026-04-29 03:00:00'),
('3', 109.8, 'quiet', '2026-04-29 18:00:00'),
('7', 95.5, 'quiet', '2026-04-29 18:00:00'),
('3', 91.9, 'quiet', '2026-04-29 19:00:00'),
('7', 92.0, 'quiet', '2026-04-29 19:00:00'),
('3', 88.0, 'quiet', '2026-04-29 20:00:00'),
('7', 77.6, 'quiet', '2026-04-29 20:00:00'),
('3', 61.5, 'moderate', '2026-04-29 21:00:00'),
('7', 50.3, 'moderate', '2026-04-29 21:00:00'),
('3', 47.3, 'moderate', '2026-04-29 22:00:00'),
('7', 54.1, 'moderate', '2026-04-29 22:00:00'),
('3', 53.2, 'moderate', '2026-04-29 23:00:00'),
('7', 58.3, 'moderate', '2026-04-29 23:00:00'),
('3', 22.3, 'busy', '2026-04-30 00:00:00'),
('7', 22.2, 'busy', '2026-04-30 00:00:00'),
('3', 57.7, 'moderate', '2026-04-30 01:00:00'),
('7', 55.2, 'moderate', '2026-04-30 01:00:00'),
('3', 79.2, 'quiet', '2026-04-30 02:00:00'),
('7', 75.2, 'quiet', '2026-04-30 02:00:00'),
('3', 84.3, 'quiet', '2026-04-30 03:00:00'),
('7', 111.1, 'quiet', '2026-04-30 03:00:00'),
('3', 125.6, 'quiet', '2026-04-30 18:00:00'),
('7', 91.2, 'quiet', '2026-04-30 18:00:00'),
('3', 97.5, 'quiet', '2026-04-30 19:00:00'),
('7', 96.1, 'quiet', '2026-04-30 19:00:00'),
('3', 86.4, 'quiet', '2026-04-30 20:00:00'),
('7', 89.0, 'quiet', '2026-04-30 20:00:00'),
('3', 62.7, 'moderate', '2026-04-30 21:00:00'),
('7', 47.0, 'moderate', '2026-04-30 21:00:00'),
('3', 50.5, 'moderate', '2026-04-30 22:00:00'),
('7', 64.8, 'moderate', '2026-04-30 22:00:00'),
('3', 48.5, 'moderate', '2026-04-30 23:00:00'),
('7', 38.2, 'moderate', '2026-04-30 23:00:00'),
('3', 24.5, 'busy', '2026-05-01 00:00:00'),
('7', 24.8, 'busy', '2026-05-01 00:00:00'),
('3', 51.0, 'moderate', '2026-05-01 01:00:00'),
('7', 45.1, 'moderate', '2026-05-01 01:00:00'),
('3', 91.8, 'quiet', '2026-05-01 02:00:00'),
('7', 87.7, 'quiet', '2026-05-01 02:00:00'),
('3', 107.0, 'quiet', '2026-05-01 03:00:00'),
('7', 87.3, 'quiet', '2026-05-01 03:00:00');
INSERT INTO distance_readings (sensor_id, distance_cm, occupancy, timestamp) VALUES
('3', 114.6, 'quiet', '2026-05-01 18:00:00'),
('7', 108.8, 'quiet', '2026-05-01 18:00:00'),
('3', 55.7, 'moderate', '2026-05-01 19:00:00'),
('7', 52.7, 'moderate', '2026-05-01 19:00:00'),
('3', 55.8, 'moderate', '2026-05-01 20:00:00'),
('7', 64.1, 'moderate', '2026-05-01 20:00:00'),
('3', 21.1, 'busy', '2026-05-01 21:00:00'),
('7', 23.8, 'busy', '2026-05-01 21:00:00'),
('3', 31.6, 'busy', '2026-05-01 22:00:00'),
('7', 18.5, 'busy', '2026-05-01 22:00:00'),
('3', 13.5, 'packed', '2026-05-01 23:00:00'),
('7', 7.2, 'packed', '2026-05-01 23:00:00'),
('3', 5.9, 'packed', '2026-05-02 00:00:00'),
('7', 6.8, 'packed', '2026-05-02 00:00:00'),
('3', 12.4, 'packed', '2026-05-02 01:00:00'),
('7', 9.9, 'packed', '2026-05-02 01:00:00'),
('3', 22.5, 'busy', '2026-05-02 02:00:00'),
('7', 23.3, 'busy', '2026-05-02 02:00:00'),
('3', 52.6, 'moderate', '2026-05-02 03:00:00'),
('7', 47.1, 'moderate', '2026-05-02 03:00:00'),
('3', 115.5, 'quiet', '2026-05-02 18:00:00'),
('7', 87.1, 'quiet', '2026-05-02 18:00:00'),
('3', 63.9, 'moderate', '2026-05-02 19:00:00'),
('7', 60.6, 'moderate', '2026-05-02 19:00:00'),
('3', 53.0, 'moderate', '2026-05-02 20:00:00'),
('7', 61.4, 'moderate', '2026-05-02 20:00:00'),
('3', 31.0, 'busy', '2026-05-02 21:00:00'),
('7', 32.2, 'busy', '2026-05-02 21:00:00'),
('3', 28.5, 'busy', '2026-05-02 22:00:00'),
('7', 30.5, 'busy', '2026-05-02 22:00:00'),
('3', 9.2, 'packed', '2026-05-02 23:00:00'),
('7', 9.6, 'packed', '2026-05-02 23:00:00'),
('3', 5.5, 'packed', '2026-05-03 00:00:00'),
('7', 14.9, 'packed', '2026-05-03 00:00:00'),
('3', 15.0, 'packed', '2026-05-03 01:00:00'),
('7', 11.8, 'packed', '2026-05-03 01:00:00'),
('3', 29.8, 'busy', '2026-05-03 02:00:00'),
('7', 18.8, 'busy', '2026-05-03 02:00:00'),
('3', 56.0, 'moderate', '2026-05-03 03:00:00'),
('7', 63.7, 'moderate', '2026-05-03 03:00:00'),
('3', 105.8, 'quiet', '2026-05-03 18:00:00'),
('7', 108.7, 'quiet', '2026-05-03 18:00:00'),
('3', 62.8, 'moderate', '2026-05-03 19:00:00'),
('7', 51.2, 'moderate', '2026-05-03 19:00:00'),
('3', 52.1, 'moderate', '2026-05-03 20:00:00'),
('7', 61.8, 'moderate', '2026-05-03 20:00:00'),
('3', 28.8, 'busy', '2026-05-03 21:00:00'),
('7', 24.0, 'busy', '2026-05-03 21:00:00'),
('3', 26.6, 'busy', '2026-05-03 22:00:00'),
('7', 18.6, 'busy', '2026-05-03 22:00:00');
INSERT INTO distance_readings (sensor_id, distance_cm, occupancy, timestamp) VALUES
('3', 9.4, 'packed', '2026-05-03 23:00:00'),
('7', 15.4, 'packed', '2026-05-03 23:00:00'),
('3', 5.4, 'packed', '2026-05-04 00:00:00'),
('7', 16.3, 'packed', '2026-05-04 00:00:00'),
('3', 12.2, 'packed', '2026-05-04 01:00:00'),
('7', 7.9, 'packed', '2026-05-04 01:00:00'),
('3', 29.5, 'busy', '2026-05-04 02:00:00'),
('7', 24.5, 'busy', '2026-05-04 02:00:00'),
('3', 58.6, 'moderate', '2026-05-04 03:00:00'),
('7', 50.7, 'moderate', '2026-05-04 03:00:00'),
('3', 88.6, 'quiet', '2026-05-04 18:00:00'),
('7', 124.9, 'quiet', '2026-05-04 18:00:00'),
('3', 59.9, 'moderate', '2026-05-04 19:00:00'),
('7', 64.7, 'moderate', '2026-05-04 19:00:00'),
('3', 53.5, 'moderate', '2026-05-04 20:00:00'),
('7', 59.8, 'moderate', '2026-05-04 20:00:00'),
('3', 34.4, 'busy', '2026-05-04 21:00:00'),
('7', 31.4, 'busy', '2026-05-04 21:00:00'),
('3', 30.0, 'busy', '2026-05-04 22:00:00'),
('7', 25.9, 'busy', '2026-05-04 22:00:00'),
('3', 5.9, 'packed', '2026-05-04 23:00:00'),
('7', 10.0, 'packed', '2026-05-04 23:00:00'),
('3', 17.7, 'packed', '2026-05-05 00:00:00'),
('7', 15.0, 'packed', '2026-05-05 00:00:00'),
('3', 7.3, 'packed', '2026-05-05 01:00:00'),
('7', 11.7, 'packed', '2026-05-05 01:00:00'),
('3', 29.7, 'busy', '2026-05-05 02:00:00'),
('7', 28.2, 'busy', '2026-05-05 02:00:00'),
('3', 46.8, 'moderate', '2026-05-05 03:00:00'),
('7', 56.2, 'moderate', '2026-05-05 03:00:00'),
('3', 98.3, 'quiet', '2026-05-05 18:00:00'),
('7', 93.2, 'quiet', '2026-05-05 18:00:00'),
('3', 54.1, 'moderate', '2026-05-05 19:00:00'),
('7', 53.9, 'moderate', '2026-05-05 19:00:00'),
('3', 60.2, 'moderate', '2026-05-05 20:00:00'),
('7', 61.0, 'moderate', '2026-05-05 20:00:00'),
('3', 30.8, 'busy', '2026-05-05 21:00:00'),
('7', 23.6, 'busy', '2026-05-05 21:00:00'),
('3', 27.1, 'busy', '2026-05-05 22:00:00'),
('7', 22.6, 'busy', '2026-05-05 22:00:00'),
('3', 17.1, 'packed', '2026-05-05 23:00:00'),
('7', 15.9, 'packed', '2026-05-05 23:00:00'),
('3', 17.4, 'packed', '2026-05-06 00:00:00'),
('7', 13.8, 'packed', '2026-05-06 00:00:00'),
('3', 8.1, 'packed', '2026-05-06 01:00:00'),
('7', 5.9, 'packed', '2026-05-06 01:00:00'),
('3', 19.7, 'busy', '2026-05-06 02:00:00'),
('7', 25.5, 'busy', '2026-05-06 02:00:00'),
('3', 64.5, 'moderate', '2026-05-06 03:00:00'),
('7', 54.8, 'moderate', '2026-05-06 03:00:00');
INSERT INTO distance_readings (sensor_id, distance_cm, occupancy, timestamp) VALUES
('3', 117.7, 'quiet', '2026-05-06 18:00:00'),
('7', 113.3, 'quiet', '2026-05-06 18:00:00'),
('3', 69.8, 'moderate', '2026-05-06 19:00:00'),
('7', 60.7, 'moderate', '2026-05-06 19:00:00'),
('3', 51.8, 'moderate', '2026-05-06 20:00:00'),
('7', 65.0, 'moderate', '2026-05-06 20:00:00'),
('3', 30.8, 'busy', '2026-05-06 21:00:00'),
('7', 31.1, 'busy', '2026-05-06 21:00:00'),
('3', 26.3, 'busy', '2026-05-06 22:00:00'),
('7', 22.6, 'busy', '2026-05-06 22:00:00'),
('3', 8.9, 'packed', '2026-05-06 23:00:00'),
('7', 6.8, 'packed', '2026-05-06 23:00:00'),
('3', 6.8, 'packed', '2026-05-07 00:00:00'),
('7', 5.4, 'packed', '2026-05-07 00:00:00'),
('3', 14.9, 'packed', '2026-05-07 01:00:00'),
('7', 13.7, 'packed', '2026-05-07 01:00:00'),
('3', 19.7, 'busy', '2026-05-07 02:00:00'),
('7', 21.2, 'busy', '2026-05-07 02:00:00'),
('3', 61.9, 'moderate', '2026-05-07 03:00:00'),
('7', 60.0, 'moderate', '2026-05-07 03:00:00'),
('3', 98.1, 'quiet', '2026-05-07 18:00:00'),
('7', 93.7, 'quiet', '2026-05-07 18:00:00'),
('3', 59.2, 'moderate', '2026-05-07 19:00:00'),
('7', 53.2, 'moderate', '2026-05-07 19:00:00'),
('3', 51.6, 'moderate', '2026-05-07 20:00:00'),
('7', 56.1, 'moderate', '2026-05-07 20:00:00'),
('3', 25.3, 'busy', '2026-05-07 21:00:00'),
('7', 31.0, 'busy', '2026-05-07 21:00:00'),
('3', 28.5, 'busy', '2026-05-07 22:00:00'),
('7', 31.7, 'busy', '2026-05-07 22:00:00'),
('3', 5.5, 'packed', '2026-05-07 23:00:00'),
('7', 13.0, 'packed', '2026-05-07 23:00:00'),
('3', 16.0, 'packed', '2026-05-08 00:00:00'),
('7', 14.2, 'packed', '2026-05-08 00:00:00'),
('3', 5.3, 'packed', '2026-05-08 01:00:00'),
('7', 10.7, 'packed', '2026-05-08 01:00:00'),
('3', 28.3, 'busy', '2026-05-08 02:00:00'),
('7', 22.5, 'busy', '2026-05-08 02:00:00'),
('3', 52.4, 'moderate', '2026-05-08 03:00:00'),
('7', 55.9, 'moderate', '2026-05-08 03:00:00');

INSERT INTO aqi_readings (sensor_id, adc_value, timestamp) VALUES
('2', 27, '2026-04-26 18:00:00'),
('6', 35, '2026-04-26 18:00:00'),
('2', 56, '2026-04-26 19:00:00'),
('6', 49, '2026-04-26 19:00:00'),
('2', 43, '2026-04-26 20:00:00'),
('6', 49, '2026-04-26 20:00:00'),
('2', 82, '2026-04-26 21:00:00'),
('6', 69, '2026-04-26 21:00:00'),
('2', 70, '2026-04-26 22:00:00'),
('6', 78, '2026-04-26 22:00:00'),
('2', 104, '2026-04-26 23:00:00'),
('6', 104, '2026-04-26 23:00:00'),
('2', 99, '2026-04-27 00:00:00'),
('6', 107, '2026-04-27 00:00:00'),
('2', 103, '2026-04-27 01:00:00'),
('6', 105, '2026-04-27 01:00:00'),
('2', 67, '2026-04-27 02:00:00'),
('6', 69, '2026-04-27 02:00:00'),
('2', 43, '2026-04-27 03:00:00'),
('6', 52, '2026-04-27 03:00:00'),
('2', 32, '2026-04-27 18:00:00'),
('6', 29, '2026-04-27 18:00:00'),
('2', 63, '2026-04-27 19:00:00'),
('6', 47, '2026-04-27 19:00:00'),
('2', 52, '2026-04-27 20:00:00'),
('6', 46, '2026-04-27 20:00:00'),
('2', 78, '2026-04-27 21:00:00'),
('6', 80, '2026-04-27 21:00:00'),
('2', 76, '2026-04-27 22:00:00'),
('6', 73, '2026-04-27 22:00:00'),
('2', 112, '2026-04-27 23:00:00'),
('6', 115, '2026-04-27 23:00:00'),
('2', 107, '2026-04-28 00:00:00'),
('6', 109, '2026-04-28 00:00:00'),
('2', 94, '2026-04-28 01:00:00'),
('6', 101, '2026-04-28 01:00:00'),
('2', 70, '2026-04-28 02:00:00'),
('6', 80, '2026-04-28 02:00:00'),
('2', 56, '2026-04-28 03:00:00'),
('6', 50, '2026-04-28 03:00:00'),
('2', 34, '2026-04-28 18:00:00'),
('6', 22, '2026-04-28 18:00:00'),
('2', 51, '2026-04-28 19:00:00'),
('6', 47, '2026-04-28 19:00:00'),
('2', 44, '2026-04-28 20:00:00'),
('6', 43, '2026-04-28 20:00:00'),
('2', 79, '2026-04-28 21:00:00'),
('6', 79, '2026-04-28 21:00:00'),
('2', 76, '2026-04-28 22:00:00'),
('6', 66, '2026-04-28 22:00:00');
INSERT INTO aqi_readings (sensor_id, adc_value, timestamp) VALUES
('2', 108, '2026-04-28 23:00:00'),
('6', 113, '2026-04-28 23:00:00'),
('2', 113, '2026-04-29 00:00:00'),
('6', 108, '2026-04-29 00:00:00'),
('2', 101, '2026-04-29 01:00:00'),
('6', 92, '2026-04-29 01:00:00'),
('2', 71, '2026-04-29 02:00:00'),
('6', 71, '2026-04-29 02:00:00'),
('2', 44, '2026-04-29 03:00:00'),
('6', 47, '2026-04-29 03:00:00'),
('2', 26, '2026-04-29 18:00:00'),
('6', 24, '2026-04-29 18:00:00'),
('2', 47, '2026-04-29 19:00:00'),
('6', 55, '2026-04-29 19:00:00'),
('2', 44, '2026-04-29 20:00:00'),
('6', 52, '2026-04-29 20:00:00'),
('2', 74, '2026-04-29 21:00:00'),
('6', 72, '2026-04-29 21:00:00'),
('2', 64, '2026-04-29 22:00:00'),
('6', 70, '2026-04-29 22:00:00'),
('2', 115, '2026-04-29 23:00:00'),
('6', 103, '2026-04-29 23:00:00'),
('2', 105, '2026-04-30 00:00:00'),
('6', 107, '2026-04-30 00:00:00'),
('2', 97, '2026-04-30 01:00:00'),
('6', 101, '2026-04-30 01:00:00'),
('2', 76, '2026-04-30 02:00:00'),
('6', 72, '2026-04-30 02:00:00'),
('2', 43, '2026-04-30 03:00:00'),
('6', 57, '2026-04-30 03:00:00'),
('2', 35, '2026-04-30 18:00:00'),
('6', 27, '2026-04-30 18:00:00'),
('2', 58, '2026-04-30 19:00:00'),
('6', 49, '2026-04-30 19:00:00'),
('2', 46, '2026-04-30 20:00:00'),
('6', 43, '2026-04-30 20:00:00'),
('2', 74, '2026-04-30 21:00:00'),
('6', 78, '2026-04-30 21:00:00'),
('2', 69, '2026-04-30 22:00:00'),
('6', 72, '2026-04-30 22:00:00'),
('2', 113, '2026-04-30 23:00:00'),
('6', 118, '2026-04-30 23:00:00'),
('2', 107, '2026-05-01 00:00:00'),
('6', 109, '2026-05-01 00:00:00'),
('2', 107, '2026-05-01 01:00:00'),
('6', 94, '2026-05-01 01:00:00'),
('2', 82, '2026-05-01 02:00:00'),
('6', 74, '2026-05-01 02:00:00'),
('2', 46, '2026-05-01 03:00:00'),
('6', 54, '2026-05-01 03:00:00');
INSERT INTO aqi_readings (sensor_id, adc_value, timestamp) VALUES
('2', 43, '2026-05-01 18:00:00'),
('6', 53, '2026-05-01 18:00:00'),
('2', 83, '2026-05-01 19:00:00'),
('6', 74, '2026-05-01 19:00:00'),
('2', 79, '2026-05-01 20:00:00'),
('6', 89, '2026-05-01 20:00:00'),
('2', 126, '2026-05-01 21:00:00'),
('6', 126, '2026-05-01 21:00:00'),
('2', 138, '2026-05-01 22:00:00'),
('6', 134, '2026-05-01 22:00:00'),
('2', 167, '2026-05-01 23:00:00'),
('6', 173, '2026-05-01 23:00:00'),
('2', 179, '2026-05-02 00:00:00'),
('6', 171, '2026-05-02 00:00:00'),
('2', 174, '2026-05-02 01:00:00'),
('6', 181, '2026-05-02 01:00:00'),
('2', 136, '2026-05-02 02:00:00'),
('6', 129, '2026-05-02 02:00:00'),
('2', 98, '2026-05-02 03:00:00'),
('6', 85, '2026-05-02 03:00:00'),
('2', 41, '2026-05-02 18:00:00'),
('6', 38, '2026-05-02 18:00:00'),
('2', 87, '2026-05-02 19:00:00'),
('6', 72, '2026-05-02 19:00:00'),
('2', 88, '2026-05-02 20:00:00'),
('6', 79, '2026-05-02 20:00:00'),
('2', 113, '2026-05-02 21:00:00'),
('6', 122, '2026-05-02 21:00:00'),
('2', 138, '2026-05-02 22:00:00'),
('6', 130, '2026-05-02 22:00:00'),
('2', 164, '2026-05-02 23:00:00'),
('6', 174, '2026-05-02 23:00:00'),
('2', 175, '2026-05-03 00:00:00'),
('6', 174, '2026-05-03 00:00:00'),
('2', 183, '2026-05-03 01:00:00'),
('6', 174, '2026-05-03 01:00:00'),
('2', 137, '2026-05-03 02:00:00'),
('6', 138, '2026-05-03 02:00:00'),
('2', 89, '2026-05-03 03:00:00'),
('6', 93, '2026-05-03 03:00:00'),
('2', 45, '2026-05-03 18:00:00'),
('6', 43, '2026-05-03 18:00:00'),
('2', 84, '2026-05-03 19:00:00'),
('6', 76, '2026-05-03 19:00:00'),
('2', 92, '2026-05-03 20:00:00'),
('6', 77, '2026-05-03 20:00:00'),
('2', 121, '2026-05-03 21:00:00'),
('6', 114, '2026-05-03 21:00:00'),
('2', 138, '2026-05-03 22:00:00'),
('6', 126, '2026-05-03 22:00:00');
INSERT INTO aqi_readings (sensor_id, adc_value, timestamp) VALUES
('2', 169, '2026-05-03 23:00:00'),
('6', 163, '2026-05-03 23:00:00'),
('2', 173, '2026-05-04 00:00:00'),
('6', 177, '2026-05-04 00:00:00'),
('2', 182, '2026-05-04 01:00:00'),
('6', 187, '2026-05-04 01:00:00'),
('2', 130, '2026-05-04 02:00:00'),
('6', 126, '2026-05-04 02:00:00'),
('2', 91, '2026-05-04 03:00:00'),
('6', 83, '2026-05-04 03:00:00'),
('2', 47, '2026-05-04 18:00:00'),
('6', 46, '2026-05-04 18:00:00'),
('2', 74, '2026-05-04 19:00:00'),
('6', 84, '2026-05-04 19:00:00'),
('2', 86, '2026-05-04 20:00:00'),
('6', 80, '2026-05-04 20:00:00'),
('2', 115, '2026-05-04 21:00:00'),
('6', 113, '2026-05-04 21:00:00'),
('2', 122, '2026-05-04 22:00:00'),
('6', 128, '2026-05-04 22:00:00'),
('2', 166, '2026-05-04 23:00:00'),
('6', 173, '2026-05-04 23:00:00'),
('2', 167, '2026-05-05 00:00:00'),
('6', 174, '2026-05-05 00:00:00'),
('2', 176, '2026-05-05 01:00:00'),
('6', 188, '2026-05-05 01:00:00'),
('2', 126, '2026-05-05 02:00:00'),
('6', 136, '2026-05-05 02:00:00'),
('2', 97, '2026-05-05 03:00:00'),
('6', 88, '2026-05-05 03:00:00'),
('2', 40, '2026-05-05 18:00:00'),
('6', 52, '2026-05-05 18:00:00'),
('2', 87, '2026-05-05 19:00:00'),
('6', 86, '2026-05-05 19:00:00'),
('2', 92, '2026-05-05 20:00:00'),
('6', 92, '2026-05-05 20:00:00'),
('2', 126, '2026-05-05 21:00:00'),
('6', 119, '2026-05-05 21:00:00'),
('2', 137, '2026-05-05 22:00:00'),
('6', 130, '2026-05-05 22:00:00'),
('2', 166, '2026-05-05 23:00:00'),
('6', 164, '2026-05-05 23:00:00'),
('2', 174, '2026-05-06 00:00:00'),
('6', 169, '2026-05-06 00:00:00'),
('2', 184, '2026-05-06 01:00:00'),
('6', 172, '2026-05-06 01:00:00'),
('2', 128, '2026-05-06 02:00:00'),
('6', 136, '2026-05-06 02:00:00'),
('2', 89, '2026-05-06 03:00:00'),
('6', 92, '2026-05-06 03:00:00');
INSERT INTO aqi_readings (sensor_id, adc_value, timestamp) VALUES
('2', 41, '2026-05-06 18:00:00'),
('6', 50, '2026-05-06 18:00:00'),
('2', 84, '2026-05-06 19:00:00'),
('6', 82, '2026-05-06 19:00:00'),
('2', 87, '2026-05-06 20:00:00'),
('6', 91, '2026-05-06 20:00:00'),
('2', 117, '2026-05-06 21:00:00'),
('6', 117, '2026-05-06 21:00:00'),
('2', 134, '2026-05-06 22:00:00'),
('6', 134, '2026-05-06 22:00:00'),
('2', 167, '2026-05-06 23:00:00'),
('6', 167, '2026-05-06 23:00:00'),
('2', 176, '2026-05-07 00:00:00'),
('6', 172, '2026-05-07 00:00:00'),
('2', 174, '2026-05-07 01:00:00'),
('6', 186, '2026-05-07 01:00:00'),
('2', 125, '2026-05-07 02:00:00'),
('6', 126, '2026-05-07 02:00:00'),
('2', 93, '2026-05-07 03:00:00'),
('6', 96, '2026-05-07 03:00:00'),
('2', 38, '2026-05-07 18:00:00'),
('6', 38, '2026-05-07 18:00:00'),
('2', 81, '2026-05-07 19:00:00'),
('6', 79, '2026-05-07 19:00:00'),
('2', 81, '2026-05-07 20:00:00'),
('6', 81, '2026-05-07 20:00:00'),
('2', 121, '2026-05-07 21:00:00'),
('6', 112, '2026-05-07 21:00:00'),
('2', 133, '2026-05-07 22:00:00'),
('6', 127, '2026-05-07 22:00:00'),
('2', 166, '2026-05-07 23:00:00'),
('6', 172, '2026-05-07 23:00:00'),
('2', 183, '2026-05-08 00:00:00'),
('6', 183, '2026-05-08 00:00:00'),
('2', 175, '2026-05-08 01:00:00'),
('6', 175, '2026-05-08 01:00:00'),
('2', 123, '2026-05-08 02:00:00'),
('6', 127, '2026-05-08 02:00:00'),
('2', 89, '2026-05-08 03:00:00'),
('6', 86, '2026-05-08 03:00:00');

INSERT INTO ldr_readings (sensor_id, adc_value, timestamp) VALUES
('1', 791, '2026-04-26 18:00:00'),
('5', 787, '2026-04-26 18:00:00'),
('1', 624, '2026-04-26 19:00:00'),
('5', 584, '2026-04-26 19:00:00'),
('1', 572, '2026-04-26 20:00:00'),
('5', 522, '2026-04-26 20:00:00'),
('1', 398, '2026-04-26 21:00:00'),
('5', 353, '2026-04-26 21:00:00'),
('1', 368, '2026-04-26 22:00:00'),
('5', 331, '2026-04-26 22:00:00'),
('1', 216, '2026-04-26 23:00:00'),
('5', 201, '2026-04-26 23:00:00'),
('1', 151, '2026-04-27 00:00:00'),
('5', 187, '2026-04-27 00:00:00'),
('1', 216, '2026-04-27 01:00:00'),
('5', 219, '2026-04-27 01:00:00'),
('1', 429, '2026-04-27 02:00:00'),
('5', 418, '2026-04-27 02:00:00'),
('1', 573, '2026-04-27 03:00:00'),
('5', 573, '2026-04-27 03:00:00'),
('1', 786, '2026-04-27 18:00:00'),
('5', 795, '2026-04-27 18:00:00'),
('1', 612, '2026-04-27 19:00:00'),
('5', 622, '2026-04-27 19:00:00'),
('1', 560, '2026-04-27 20:00:00'),
('5', 536, '2026-04-27 20:00:00'),
('1', 389, '2026-04-27 21:00:00'),
('5', 397, '2026-04-27 21:00:00'),
('1', 339, '2026-04-27 22:00:00'),
('5', 372, '2026-04-27 22:00:00'),
('1', 208, '2026-04-27 23:00:00'),
('5', 202, '2026-04-27 23:00:00'),
('1', 194, '2026-04-28 00:00:00'),
('5', 168, '2026-04-28 00:00:00'),
('1', 222, '2026-04-28 01:00:00'),
('5', 232, '2026-04-28 01:00:00'),
('1', 384, '2026-04-28 02:00:00'),
('5', 381, '2026-04-28 02:00:00'),
('1', 618, '2026-04-28 03:00:00'),
('5', 585, '2026-04-28 03:00:00'),
('1', 824, '2026-04-28 18:00:00'),
('5', 826, '2026-04-28 18:00:00'),
('1', 628, '2026-04-28 19:00:00'),
('5', 595, '2026-04-28 19:00:00'),
('1', 568, '2026-04-28 20:00:00'),
('5', 521, '2026-04-28 20:00:00'),
('1', 410, '2026-04-28 21:00:00'),
('5', 395, '2026-04-28 21:00:00'),
('1', 347, '2026-04-28 22:00:00'),
('5', 331, '2026-04-28 22:00:00');
INSERT INTO ldr_readings (sensor_id, adc_value, timestamp) VALUES
('1', 221, '2026-04-28 23:00:00'),
('5', 186, '2026-04-28 23:00:00'),
('1', 177, '2026-04-29 00:00:00'),
('5', 197, '2026-04-29 00:00:00'),
('1', 235, '2026-04-29 01:00:00'),
('5', 224, '2026-04-29 01:00:00'),
('1', 421, '2026-04-29 02:00:00'),
('5', 406, '2026-04-29 02:00:00'),
('1', 585, '2026-04-29 03:00:00'),
('5', 581, '2026-04-29 03:00:00'),
('1', 773, '2026-04-29 18:00:00'),
('5', 780, '2026-04-29 18:00:00'),
('1', 606, '2026-04-29 19:00:00'),
('5', 572, '2026-04-29 19:00:00'),
('1', 536, '2026-04-29 20:00:00'),
('5', 540, '2026-04-29 20:00:00'),
('1', 369, '2026-04-29 21:00:00'),
('5', 385, '2026-04-29 21:00:00'),
('1', 369, '2026-04-29 22:00:00'),
('5', 370, '2026-04-29 22:00:00'),
('1', 190, '2026-04-29 23:00:00'),
('5', 217, '2026-04-29 23:00:00'),
('1', 189, '2026-04-30 00:00:00'),
('5', 194, '2026-04-30 00:00:00'),
('1', 247, '2026-04-30 01:00:00'),
('5', 191, '2026-04-30 01:00:00'),
('1', 374, '2026-04-30 02:00:00'),
('5', 398, '2026-04-30 02:00:00'),
('1', 623, '2026-04-30 03:00:00'),
('5', 627, '2026-04-30 03:00:00'),
('1', 782, '2026-04-30 18:00:00'),
('5', 778, '2026-04-30 18:00:00'),
('1', 620, '2026-04-30 19:00:00'),
('5', 595, '2026-04-30 19:00:00'),
('1', 580, '2026-04-30 20:00:00'),
('5', 522, '2026-04-30 20:00:00'),
('1', 356, '2026-04-30 21:00:00'),
('5', 393, '2026-04-30 21:00:00'),
('1', 369, '2026-04-30 22:00:00'),
('5', 329, '2026-04-30 22:00:00'),
('1', 207, '2026-04-30 23:00:00'),
('5', 176, '2026-04-30 23:00:00'),
('1', 188, '2026-05-01 00:00:00'),
('5', 183, '2026-05-01 00:00:00'),
('1', 195, '2026-05-01 01:00:00'),
('5', 243, '2026-05-01 01:00:00'),
('1', 424, '2026-05-01 02:00:00'),
('5', 376, '2026-05-01 02:00:00'),
('1', 574, '2026-05-01 03:00:00'),
('5', 579, '2026-05-01 03:00:00');
INSERT INTO ldr_readings (sensor_id, adc_value, timestamp) VALUES
('1', 827, '2026-05-01 18:00:00'),
('5', 842, '2026-05-01 18:00:00'),
('1', 645, '2026-05-01 19:00:00'),
('5', 675, '2026-05-01 19:00:00'),
('1', 625, '2026-05-01 20:00:00'),
('5', 589, '2026-05-01 20:00:00'),
('1', 363, '2026-05-01 21:00:00'),
('5', 379, '2026-05-01 21:00:00'),
('1', 319, '2026-05-01 22:00:00'),
('5', 327, '2026-05-01 22:00:00'),
('1', 143, '2026-05-01 23:00:00'),
('5', 178, '2026-05-01 23:00:00'),
('1', 148, '2026-05-02 00:00:00'),
('5', 155, '2026-05-02 00:00:00'),
('1', 184, '2026-05-02 01:00:00'),
('5', 180, '2026-05-02 01:00:00'),
('1', 334, '2026-05-02 02:00:00'),
('5', 315, '2026-05-02 02:00:00'),
('1', 508, '2026-05-02 03:00:00'),
('5', 495, '2026-05-02 03:00:00'),
('1', 838, '2026-05-02 18:00:00'),
('5', 878, '2026-05-02 18:00:00'),
('1', 660, '2026-05-02 19:00:00'),
('5', 652, '2026-05-02 19:00:00'),
('1', 592, '2026-05-02 20:00:00'),
('5', 585, '2026-05-02 20:00:00'),
('1', 379, '2026-05-02 21:00:00'),
('5', 339, '2026-05-02 21:00:00'),
('1', 341, '2026-05-02 22:00:00'),
('5', 295, '2026-05-02 22:00:00'),
('1', 143, '2026-05-02 23:00:00'),
('5', 152, '2026-05-02 23:00:00'),
('1', 117, '2026-05-03 00:00:00'),
('5', 111, '2026-05-03 00:00:00'),
('1', 165, '2026-05-03 01:00:00'),
('5', 164, '2026-05-03 01:00:00'),
('1', 326, '2026-05-03 02:00:00'),
('5', 349, '2026-05-03 02:00:00'),
('1', 550, '2026-05-03 03:00:00'),
('5', 550, '2026-05-03 03:00:00'),
('1', 869, '2026-05-03 18:00:00'),
('5', 856, '2026-05-03 18:00:00'),
('1', 668, '2026-05-03 19:00:00'),
('5', 643, '2026-05-03 19:00:00'),
('1', 575, '2026-05-03 20:00:00'),
('5', 630, '2026-05-03 20:00:00'),
('1', 344, '2026-05-03 21:00:00'),
('5', 352, '2026-05-03 21:00:00'),
('1', 310, '2026-05-03 22:00:00'),
('5', 349, '2026-05-03 22:00:00');
INSERT INTO ldr_readings (sensor_id, adc_value, timestamp) VALUES
('1', 157, '2026-05-03 23:00:00'),
('5', 150, '2026-05-03 23:00:00'),
('1', 152, '2026-05-04 00:00:00'),
('5', 140, '2026-05-04 00:00:00'),
('1', 152, '2026-05-04 01:00:00'),
('5', 165, '2026-05-04 01:00:00'),
('1', 306, '2026-05-04 02:00:00'),
('5', 339, '2026-05-04 02:00:00'),
('1', 548, '2026-05-04 03:00:00'),
('5', 539, '2026-05-04 03:00:00'),
('1', 849, '2026-05-04 18:00:00'),
('5', 861, '2026-05-04 18:00:00'),
('1', 662, '2026-05-04 19:00:00'),
('5', 626, '2026-05-04 19:00:00'),
('1', 610, '2026-05-04 20:00:00'),
('5', 628, '2026-05-04 20:00:00'),
('1', 373, '2026-05-04 21:00:00'),
('5', 355, '2026-05-04 21:00:00'),
('1', 327, '2026-05-04 22:00:00'),
('5', 294, '2026-05-04 22:00:00'),
('1', 127, '2026-05-04 23:00:00'),
('5', 131, '2026-05-04 23:00:00'),
('1', 123, '2026-05-05 00:00:00'),
('5', 114, '2026-05-05 00:00:00'),
('1', 144, '2026-05-05 01:00:00'),
('5', 156, '2026-05-05 01:00:00'),
('1', 358, '2026-05-05 02:00:00'),
('5', 303, '2026-05-05 02:00:00'),
('1', 545, '2026-05-05 03:00:00'),
('5', 548, '2026-05-05 03:00:00'),
('1', 868, '2026-05-05 18:00:00'),
('5', 873, '2026-05-05 18:00:00'),
('1', 630, '2026-05-05 19:00:00'),
('5', 666, '2026-05-05 19:00:00'),
('1', 571, '2026-05-05 20:00:00'),
('5', 570, '2026-05-05 20:00:00'),
('1', 364, '2026-05-05 21:00:00'),
('5', 334, '2026-05-05 21:00:00'),
('1', 292, '2026-05-05 22:00:00'),
('5', 349, '2026-05-05 22:00:00'),
('1', 152, '2026-05-05 23:00:00'),
('5', 167, '2026-05-05 23:00:00'),
('1', 115, '2026-05-06 00:00:00'),
('5', 127, '2026-05-06 00:00:00'),
('1', 148, '2026-05-06 01:00:00'),
('5', 156, '2026-05-06 01:00:00'),
('1', 306, '2026-05-06 02:00:00'),
('5', 308, '2026-05-06 02:00:00'),
('1', 514, '2026-05-06 03:00:00'),
('5', 507, '2026-05-06 03:00:00');
INSERT INTO ldr_readings (sensor_id, adc_value, timestamp) VALUES
('1', 870, '2026-05-06 18:00:00'),
('5', 844, '2026-05-06 18:00:00'),
('1', 670, '2026-05-06 19:00:00'),
('5', 647, '2026-05-06 19:00:00'),
('1', 620, '2026-05-06 20:00:00'),
('5', 583, '2026-05-06 20:00:00'),
('1', 360, '2026-05-06 21:00:00'),
('5', 362, '2026-05-06 21:00:00'),
('1', 327, '2026-05-06 22:00:00'),
('5', 297, '2026-05-06 22:00:00'),
('1', 151, '2026-05-06 23:00:00'),
('5', 138, '2026-05-06 23:00:00'),
('1', 159, '2026-05-07 00:00:00'),
('5', 139, '2026-05-07 00:00:00'),
('1', 185, '2026-05-07 01:00:00'),
('5', 137, '2026-05-07 01:00:00'),
('1', 348, '2026-05-07 02:00:00'),
('5', 350, '2026-05-07 02:00:00'),
('1', 550, '2026-05-07 03:00:00'),
('5', 521, '2026-05-07 03:00:00'),
('1', 826, '2026-05-07 18:00:00'),
('5', 860, '2026-05-07 18:00:00'),
('1', 647, '2026-05-07 19:00:00'),
('5', 661, '2026-05-07 19:00:00'),
('1', 574, '2026-05-07 20:00:00'),
('5', 603, '2026-05-07 20:00:00'),
('1', 374, '2026-05-07 21:00:00'),
('5', 374, '2026-05-07 21:00:00'),
('1', 338, '2026-05-07 22:00:00'),
('5', 320, '2026-05-07 22:00:00'),
('1', 145, '2026-05-07 23:00:00'),
('5', 157, '2026-05-07 23:00:00'),
('1', 160, '2026-05-08 00:00:00'),
('5', 162, '2026-05-08 00:00:00'),
('1', 144, '2026-05-08 01:00:00'),
('5', 177, '2026-05-08 01:00:00'),
('1', 314, '2026-05-08 02:00:00'),
('5', 351, '2026-05-08 02:00:00'),
('1', 490, '2026-05-08 03:00:00'),
('5', 549, '2026-05-08 03:00:00');
"""

WAMC_MAP_SETUP = """
USE WAMC;

ALTER TABLE districts
    ADD COLUMN min_x INT,
    ADD COLUMN max_x INT,
    ADD COLUMN min_y INT,
    ADD COLUMN max_y INT;

UPDATE districts SET min_x=0,  max_x=33, min_y=0,  max_y=50  WHERE district_id=1;
UPDATE districts SET min_x=33, max_x=67, min_y=0,  max_y=50  WHERE district_id=2;
UPDATE districts SET min_x=0,  max_x=33, min_y=50, max_y=100 WHERE district_id=3;
UPDATE districts SET min_x=67, max_x=100,min_y=0,  max_y=50  WHERE district_id=4;
UPDATE districts SET min_x=33, max_x=67, min_y=50, max_y=100 WHERE district_id=5;
UPDATE districts SET min_x=67, max_x=100,min_y=50, max_y=100 WHERE district_id=6;

UPDATE bars SET map_x=13, map_y=16 WHERE bar_id=1;
UPDATE bars SET map_x=21, map_y=39 WHERE bar_id=2;
UPDATE bars SET map_x=45, map_y=22 WHERE bar_id=3;
UPDATE bars SET map_x=13, map_y=66 WHERE bar_id=4;
UPDATE bars SET map_x=79, map_y=32 WHERE bar_id=5;
UPDATE bars SET map_x=45, map_y=68 WHERE bar_id=6;
UPDATE bars SET map_x=79, map_y=68 WHERE bar_id=7;
UPDATE bars SET map_x=56, map_y=30 WHERE bar_id=8;

CREATE TABLE IF NOT EXISTS map_streets (
    street_id   INT AUTO_INCREMENT PRIMARY KEY,
    district_id INT          NOT NULL,
    name        VARCHAR(100) NOT NULL,
    orientation ENUM('horizontal','vertical') NOT NULL DEFAULT 'horizontal',
    axis_value  DECIMAL(5,2) NOT NULL,
    FOREIGN KEY (district_id) REFERENCES districts(district_id)
);

DELETE FROM map_streets WHERE street_id > 0;

INSERT INTO map_streets (district_id, name, orientation, axis_value) VALUES
(1, 'Main St',         'horizontal', 20.0),
(1, 'King St',         'horizontal', 35.0),
(2, 'Market St',       'horizontal', 18.0),
(2, 'Finance Ave',     'horizontal', 34.0),
(4, 'Heritage Rd',     'horizontal', 20.0),
(4, 'Old St',          'horizontal', 36.0),
(3, 'Water Rd',        'horizontal', 62.0),
(3, 'Birch St',        'horizontal', 78.0),
(5, 'College Ave',     'horizontal', 64.0),
(5, 'Campus Rd',       'horizontal', 82.0),
(6, 'Innovation Dr',   'horizontal', 64.0),
(6, 'Silicon Rd',      'horizontal', 82.0),
(1, 'Civic Ave',       'vertical',  9.0),
(1, 'Central Blvd',    'vertical', 25.0),
(2, 'Exchange Blvd',   'vertical', 41.0),
(2, 'Broker Ln',       'vertical', 60.0),
(4, 'Cobblestone Ave', 'vertical', 75.0),
(4, 'Manor Ln',        'vertical', 93.0),
(3, 'Riverside Dr',    'vertical',  9.0),
(3, 'Quay Blvd',       'vertical', 25.0),
(5, 'Scholar Blvd',    'vertical', 41.0),
(5, 'Library Ln',      'vertical', 60.0),
(6, 'Data Blvd',       'vertical', 75.0),
(6, 'Circuit Ave',     'vertical', 93.0);
"""

WAMC_MAP_SETUP_TRIGGER_INSERT = """
CREATE TRIGGER trg_bar_coords_insert
BEFORE INSERT ON bars
FOR EACH ROW
BEGIN
    DECLARE d_min_x INT;
    DECLARE d_max_x INT;
    DECLARE d_min_y INT;
    DECLARE d_max_y INT;
    DECLARE pad     INT DEFAULT 5;

    SELECT min_x, max_x, min_y, max_y
      INTO d_min_x, d_max_x, d_min_y, d_max_y
      FROM districts
     WHERE district_id = NEW.district_id;

    IF d_min_x IS NOT NULL THEN
        IF NEW.map_x < (d_min_x + pad) OR NEW.map_x > (d_max_x - pad)
        OR NEW.map_y < (d_min_y + pad) OR NEW.map_y > (d_max_y - pad) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Bar coordinates are outside the district safe zone (5-unit padding enforced).';
        END IF;
    END IF;
END
"""

WAMC_MAP_SETUP_TRIGGER_UPDATE = """
CREATE TRIGGER trg_bar_coords_update
BEFORE UPDATE ON bars
FOR EACH ROW
BEGIN
    DECLARE d_min_x INT;
    DECLARE d_max_x INT;
    DECLARE d_min_y INT;
    DECLARE d_max_y INT;
    DECLARE pad     INT DEFAULT 5;

    IF NEW.map_x <> OLD.map_x OR NEW.map_y <> OLD.map_y THEN
        SELECT min_x, max_x, min_y, max_y
          INTO d_min_x, d_max_x, d_min_y, d_max_y
          FROM districts
         WHERE district_id = NEW.district_id;

        IF d_min_x IS NOT NULL THEN
            IF NEW.map_x < (d_min_x + pad) OR NEW.map_x > (d_max_x - pad)
            OR NEW.map_y < (d_min_y + pad) OR NEW.map_y > (d_max_y - pad) THEN
                SIGNAL SQLSTATE '45000'
                    SET MESSAGE_TEXT = 'Bar coordinates are outside the district safe zone (5-unit padding enforced).';
            END IF;
        END IF;
    END IF;
END
"""

WAMC_MAP_SEED = """
USE WAMC;

INSERT INTO distance_readings (sensor_id, distance_cm, occupancy, timestamp) VALUES
( 3, 150.00, 'empty',    '2026-05-13 22:00:00'),
( 7, 100.00, 'quiet',    '2026-05-13 22:00:00'),
(11,  70.00, 'moderate', '2026-05-13 22:00:00'),
(13,  40.00, 'busy',     '2026-05-13 22:00:00'),
(14,  10.00, 'packed',   '2026-05-13 22:00:00'),
(15, 150.00, 'empty',    '2026-05-13 22:00:00'),
(16, 100.00, 'quiet',    '2026-05-13 22:00:00'),
(17,  70.00, 'moderate', '2026-05-13 22:00:00');
"""


def _run_script(cursor, sql: str, label: str) -> None:
    for stmt in sql.split(";"):
        stmt = stmt.strip()
        if stmt:
            cursor.execute(stmt)
    print(f"  ✓ {label}")


def _drop_trigger(cursor, name: str) -> None:
    cursor.execute(f"DROP TRIGGER IF EXISTS {name}")


def _create_trigger(cursor, sql: str, name: str) -> None:
    _drop_trigger(cursor, name)
    cursor.execute(sql)
    print(f"  ✓ Trigger {name} created")


def create_database():
    connection = None
    cursor = None

    try:
        connection = mysql.connector.connect(
            host="localhost",
            user="root",
            password="Impxct2k",
        )
        cursor = connection.cursor()

        # Phase 1: Core schema + seed data
        print("Phase 1: Core schema + seed data...")
        for query in SQL_SCRIPT.split(";"):
            query = query.strip()
            if query:
                cursor.execute(query)
        print("  ✓ schema + base seed")

        # Phase 2: City Council report seed data
        print("Phase 2: City Council report seed data...")
        for query in CC_REPORT_DATA_SCRIPT.split(";"):
            query = query.strip()
            if query:
                cursor.execute(query)
        print("  ✓ CC report seed (Apr 26 - May 8 2026)")

        # Phase 3: Map feature setup
        print("Phase 3: Map feature setup...")
        _run_script(cursor, WAMC_MAP_SETUP, "district bounds + bar coords + map_streets")
        _create_trigger(cursor, WAMC_MAP_SETUP_TRIGGER_INSERT, "trg_bar_coords_insert")
        _create_trigger(cursor, WAMC_MAP_SETUP_TRIGGER_UPDATE, "trg_bar_coords_update")

        # Phase 4: Map test seed
        print("Phase 4: Map test seed data...")
        _run_script(cursor, WAMC_MAP_SEED, "WAMC_MAP_SEED (one occupancy per bar)")

        connection.commit()
        print("\nWAMC database created successfully.")

    except Error as e:
        print(f"\nMySQL error: {e}")

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()


create_database()
