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
    district_id VARCHAR(10) PRIMARY KEY,
    name VARCHAR(100)
);

CREATE TABLE bars (
    bar_id VARCHAR(10) PRIMARY KEY,
    district_id VARCHAR(10),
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
    district_id VARCHAR(10),
    bar_id VARCHAR(10),
    FOREIGN KEY (district_id) REFERENCES districts(district_id),
    FOREIGN KEY (bar_id) REFERENCES bars(bar_id)
);

CREATE TABLE city_councils (
    council_id VARCHAR(10) PRIMARY KEY,
    district_id VARCHAR(10),
    name VARCHAR(100),
    address VARCHAR(100),
    FOREIGN KEY (district_id) REFERENCES districts(district_id)
);

CREATE TABLE members_per_council (
    MPCC_id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(100),
    council_id VARCHAR(10),
    FOREIGN KEY (email) REFERENCES users(email),
    FOREIGN KEY (council_id) REFERENCES city_councils(council_id)
);

CREATE TABLE police_stations (
    station_id VARCHAR(10) PRIMARY KEY,
    name VARCHAR(100),
    address VARCHAR(300),
    district_id VARCHAR(10),
    FOREIGN KEY (district_id) REFERENCES districts(district_id)
);

CREATE TABLE district_police (
    district_id VARCHAR(10),
    station_id VARCHAR(10),
    PRIMARY KEY (district_id, station_id),
    FOREIGN KEY (district_id) REFERENCES districts(district_id),
    FOREIGN KEY (station_id) REFERENCES police_stations(station_id)
);

CREATE TABLE officers_in_station(
    officers_in_station_id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(100),
    station_id VARCHAR(10),
    FOREIGN KEY (email) REFERENCES users(email),
    FOREIGN KEY (station_id) REFERENCES police_stations(station_id)
);

CREATE TABLE bar_ownership_history(
    history_id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(100),
    bar_id VARCHAR(10),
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
    bar_id VARCHAR(10),
    FOREIGN KEY (email) REFERENCES users(email),
    FOREIGN KEY (bar_id) REFERENCES bars(bar_id)
);

CREATE TABLE sensors(
    sensor_id VARCHAR(10) PRIMARY KEY,
    bar_id VARCHAR(10),
    sensor_type ENUM('air quality','ldr','distance','camera'),
    location VARCHAR(50),
    registered_at DATETIME,
    is_active BOOLEAN,
    FOREIGN KEY (bar_id) REFERENCES bars(bar_id)
);

CREATE TABLE sensors_per_bar(
    sensors_per_bar_id INT AUTO_INCREMENT PRIMARY KEY,
    sensor_id VARCHAR(10),
    bar_id VARCHAR(10),
    date DATETIME,
    FOREIGN KEY (sensor_id) REFERENCES sensors(sensor_id),
    FOREIGN KEY (bar_id) REFERENCES bars(bar_id)
);

CREATE TABLE distance_readings(
    reading_id INT AUTO_INCREMENT PRIMARY KEY,
    sensor_id VARCHAR(10),
    distance_cm DECIMAL(6,2),
    occupancy ENUM('empty','quiet','moderate','busy','packed'),
    timestamp DATETIME,
    FOREIGN KEY (sensor_id) REFERENCES sensors(sensor_id)
);

CREATE TABLE camera_readings(
    reading_id INT AUTO_INCREMENT PRIMARY KEY,
    sensor_id VARCHAR(10),
    image_blob MEDIUMBLOB,
    image_ref VARCHAR(100),
    timestamp DATETIME,
    FOREIGN KEY (sensor_id) REFERENCES sensors(sensor_id)
);

CREATE TABLE adc_readings(
    reading_id INT AUTO_INCREMENT PRIMARY KEY,
    sensor_id VARCHAR(10),
    sensor_type ENUM('ldr','air_quality'),
    adc_value INT,
    timestamp DATETIME,
    FOREIGN KEY (sensor_id) REFERENCES sensors(sensor_id)
);

CREATE TABLE bar_requests (
    request_id INT AUTO_INCREMENT PRIMARY KEY,
    customer_email VARCHAR(100) NOT NULL,
    bar_name VARCHAR(100) NOT NULL,
    bar_address VARCHAR(255) NOT NULL,
    license_type VARCHAR(100) NOT NULL,
    district_id VARCHAR(10) NOT NULL,
    status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending',
    submitted_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    reviewed_at DATETIME,
    reviewed_by VARCHAR(100),
    FOREIGN KEY (customer_email) REFERENCES users(email),
    FOREIGN KEY (district_id) REFERENCES districts(district_id),
    FOREIGN KEY (reviewed_by) REFERENCES users(email)
);

CREATE TABLE bar_transfer_requests (
    transfer_id INT AUTO_INCREMENT PRIMARY KEY,
    bar_id VARCHAR(10) NOT NULL,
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
    bar_id VARCHAR(10) NOT NULL,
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
('DIS01','Downtown'),
('DIS02','Financial District'),
('DIS03','Riverside'),
('DIS04','Old Town'),
('DIS05','University Area'),
('DIS06','Tech Park');

INSERT INTO bars (bar_id, district_id, name, address, capacity, approval_status, approved_at, map_x, map_y) VALUES
('BAR01','DIS01','Neon Nights','12 Main St',120,'approved',NOW(),10,20),
('BAR02','DIS01','Pulse Club','45 King St',90,'approved',NOW(),20,30),
('BAR03','DIS02','Sky Lounge','88 Market St',200,'approved',NOW(),50,60),
('BAR04','DIS03','River Bar','3 Water Rd',110,'approved',NOW(),15,35),
('BAR05','DIS04','Vintage Pub','7 Old St',80,'approved',NOW(),25,45),
('BAR06','DIS05','Campus Bar','21 College Ave',140,'approved',NOW(),60,80),
('BAR07','DIS06','Tech Brew','9 Innovation Dr',130,'approved',NOW(),75,90),
('BAR08','DIS02','Elite Club','100 Finance Ave',180,'approved',NOW(),55,65);

INSERT INTO bars_in_district (district_id, bar_id) VALUES
('DIS01','BAR01'),('DIS01','BAR02'),
('DIS02','BAR03'),('DIS02','BAR08'),
('DIS03','BAR04'),
('DIS04','BAR05'),
('DIS05','BAR06'),
('DIS06','BAR07');

INSERT INTO city_councils (council_id, district_id, name, address) VALUES
('COU01','DIS01','Downtown Council','1 Civic Plaza'),
('COU02','DIS02','Finance Council','22 Wall Street'),
('COU03','DIS03','Riverside Council','5 River Rd'),
('COU04','DIS04','Old Town Council','9 Heritage St'),
('COU05','DIS05','University Council','12 Campus Way'),
('COU06','DIS06','Tech Council','99 Innovation Blvd');

INSERT INTO members_per_council (email, council_id) VALUES
('wesley@gmail.com','COU01'),
('james@gmail.com','COU02'),
('richard@gmail.com','COU03'),
('wesley@gmail.com','COU04'),
('james@gmail.com','COU05'),
('richard@gmail.com','COU06');

INSERT INTO police_stations (station_id, name, address, district_id) VALUES
('STA01','Central Station','10 Justice Ave','DIS01'),
('STA02','Finance Station','50 Market St','DIS02'),
('STA03','Riverside Station','2 River Rd','DIS03'),
('STA04','Old Town Station','6 Heritage St','DIS04'),
('STA05','Campus Station','15 College Ave','DIS05'),
('STA06','Tech Station','120 Innovation Blvd','DIS06');

INSERT INTO district_police (district_id, station_id) VALUES
('DIS01','STA01'),
('DIS02','STA02'),
('DIS03','STA03'),
('DIS04','STA04'),
('DIS05','STA05'),
('DIS06','STA06');

INSERT INTO officers_in_station (email, station_id) VALUES
('albert@gmail.com','STA01'),
('miqueas@gmail.com','STA02'),
('robert@gmail.com','STA03'),
('albert@gmail.com','STA04'),
('miqueas@gmail.com','STA05'),
('robert@gmail.com','STA06');

INSERT INTO bar_ownership_history (email, bar_id, license_id, start_date, end_date, is_owned, notes) VALUES
('chris@gmail.com','BAR01',101,'2022-01-01',NULL,1,'Active owner'),
('waseem@gmail.com','BAR02',102,'2021-06-01',NULL,1,'Active owner'),
('daniel@gmail.com','BAR03',103,'2020-03-15',NULL,1,'High-end bar'),
('sergio@gmail.com','BAR04',104,'2019-05-10',NULL,1,'Live music venue'),
('chris@gmail.com','BAR05',105,'2018-01-01','2022-12-31',0,'Sold'),
('waseem@gmail.com','BAR06',106,'2023-07-01',NULL,1,'New ownership'),
('daniel@gmail.com','BAR07',107,'2022-08-01',NULL,1,'Tech-themed bar'),
('sergio@gmail.com','BAR08',108,'2021-11-01',NULL,1,'VIP club');

INSERT INTO users_access_bar (email, bar_id) VALUES
('alex@gmail.com','BAR01'),
('alex@gmail.com','BAR02'),
('alex@gmail.com','BAR03'),
('alex@gmail.com','BAR06'),
('alex@gmail.com','BAR08');

INSERT INTO sensors (sensor_id, bar_id, sensor_type, location, registered_at, is_active) VALUES
('SEN01','BAR01','ldr','entrance',NOW(),1),
('SEN02','BAR01','air quality','main hall',NOW(),1),
('SEN03','BAR01','distance','door',NOW(),1),
('SEN04','BAR01','camera','ceiling',NOW(),1),

('SEN05','BAR02','ldr','entrance',NOW(),1),
('SEN06','BAR02','air quality','hall',NOW(),1),
('SEN07','BAR02','distance','door',NOW(),1),
('SEN08','BAR02','camera','ceiling',NOW(),1),

('SEN09','BAR03','ldr','entrance',NOW(),1),
('SEN10','BAR03','air quality','hall',NOW(),1),
('SEN11','BAR03','distance','door',NOW(),1),
('SEN12','BAR03','camera','ceiling',NOW(),1);

INSERT INTO sensors_per_bar (sensor_id, bar_id, date) VALUES
('SEN01','BAR01',NOW()),('SEN02','BAR01',NOW()),
('SEN03','BAR01',NOW()),('SEN04','BAR01',NOW()),
('SEN05','BAR02',NOW()),('SEN06','BAR02',NOW());

INSERT INTO distance_readings (sensor_id, distance_cm, occupancy, timestamp) VALUES
('SEN03',120,'empty','2025-03-28 18:00:00'),
('SEN03',80,'quiet','2025-03-28 20:00:00'),
('SEN03',50,'moderate','2025-03-28 22:00:00'),
('SEN03',20,'packed','2025-03-29 00:00:00'),
('SEN03',60,'moderate','2025-03-29 02:00:00'),
('SEN07',110,'empty','2025-03-28 18:00:00'),
('SEN07',90,'quiet','2025-03-28 20:00:00'),
('SEN07',65,'moderate','2025-03-28 22:00:00'),
('SEN07',30,'busy','2025-03-29 00:00:00'),
('SEN07',70,'quiet','2025-03-29 02:00:00');

INSERT INTO camera_readings (sensor_id, image_blob, image_ref, timestamp) VALUES
('SEN04',NULL,'bar1_1800.jpg','2025-03-28 18:00:00'),
('SEN04',NULL,'bar1_2000.jpg','2025-03-28 20:00:00'),
('SEN04',NULL,'bar1_2200.jpg','2025-03-28 22:00:00'),
('SEN04',NULL,'bar1_0000.jpg','2025-03-29 00:00:00'),
('SEN08',NULL,'bar2_1800.jpg','2025-03-28 18:00:00'),
('SEN08',NULL,'bar2_2200.jpg','2025-03-28 22:00:00'),
('SEN08',NULL,'bar2_0000.jpg','2025-03-29 00:00:00');

INSERT INTO adc_readings (sensor_id, sensor_type, adc_value, timestamp) VALUES
('SEN02','air_quality',50,'2025-03-28 18:00:00'),
('SEN02','air_quality',90,'2025-03-28 20:00:00'),
('SEN02','air_quality',130,'2025-03-28 22:00:00'),
('SEN02','air_quality',180,'2025-03-29 00:00:00'),
('SEN02','air_quality',120,'2025-03-29 02:00:00'),
('SEN06','air_quality',45,'2025-03-28 18:00:00'),
('SEN06','air_quality',85,'2025-03-28 20:00:00'),
('SEN06','air_quality',110,'2025-03-28 22:00:00'),
('SEN06','air_quality',150,'2025-03-29 00:00:00'),
('SEN01','ldr',900,'2025-03-28 18:00:00'),
('SEN01','ldr',600,'2025-03-28 20:00:00'),
('SEN01','ldr',300,'2025-03-28 22:00:00'),
('SEN01','ldr',200,'2025-03-29 00:00:00'),
('SEN05','ldr',850,'2025-03-28 18:00:00'),
('SEN05','ldr',500,'2025-03-28 21:00:00'),
('SEN05','ldr',250,'2025-03-29 00:00:00');
"""


def create_database():
    connection = None
    cursor = None

    try:
        connection = mysql.connector.connect(
            host="localhost",
            user="root",
            password="12345678",
        )

        cursor = connection.cursor()

        queries = SQL_SCRIPT.split(";")

        for query in queries:
            query = query.strip()

            if query:
                cursor.execute(query)

        connection.commit()
        print("WAMC database created successfully.")

    except Error as e:
        print(f"MySQL error: {e}")

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()



create_database()
