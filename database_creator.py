import mysql.connector
from mysql.connector import Error


DB_HOST = "localhost"
DB_USER = "root"
DB_PASSWORD = "Impxct2k"
DB_NAME = "WAMC"


def create_database_and_tables():
    connection = None
    cursor = None

    try:
        connection = mysql.connector.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD
        )
        cursor = connection.cursor()

        print("Connected to MySQL server")

        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
        print(f"Database '{DB_NAME}' created or already exists")

        cursor.execute(f"USE {DB_NAME}")

        tables = []

        tables.append("""
        CREATE TABLE IF NOT EXISTS districts (
            district_id VARCHAR(10) PRIMARY KEY,
            name VARCHAR(100) NOT NULL
        )
        """)

        tables.append("""
        CREATE TABLE IF NOT EXISTS police_stations (
            station_id VARCHAR(10) PRIMARY KEY,
            district_id VARCHAR(10) NOT NULL,
            name VARCHAR(100) NOT NULL,
            address VARCHAR(200),
            CONSTRAINT fk_police_station_district
                FOREIGN KEY (district_id) REFERENCES districts(district_id)
        )
        """)

        tables.append("""
        CREATE TABLE IF NOT EXISTS city_councils (
            council_id VARCHAR(10) PRIMARY KEY,
            district_id VARCHAR(10) NOT NULL,
            name VARCHAR(100) NOT NULL,
            address VARCHAR(100),
            CONSTRAINT fk_city_council_district
                FOREIGN KEY (district_id) REFERENCES districts(district_id)
        )
        """)

        tables.append("""
        CREATE TABLE IF NOT EXISTS bars (
            bar_id VARCHAR(10) PRIMARY KEY,
            district_id VARCHAR(10) NOT NULL,
            name VARCHAR(100) NOT NULL,
            address VARCHAR(100),
            capacity INT,
            approval_status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending',
            approved_at DATETIME,
            map_x DECIMAL(10,6),
            map_y DECIMAL(10,6),
            CONSTRAINT fk_bar_district
                FOREIGN KEY (district_id) REFERENCES districts(district_id)
        )
        """)

        tables.append("""
        CREATE TABLE IF NOT EXISTS users (
            email VARCHAR(100) PRIMARY KEY,
            username VARCHAR(100) NOT NULL,
            password VARCHAR(100) NOT NULL,
            role ENUM('customer', 'officer', 'city_council', 'bar_owner') NOT NULL,
            station_id VARCHAR(10),
            approval_status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending',
            created_at DATETIME,
            approved_at DATETIME,
            CONSTRAINT fk_user_station
                FOREIGN KEY (station_id) REFERENCES police_stations(station_id)
        )
        """)

        tables.append("""
        CREATE TABLE IF NOT EXISTS district_price (
            district_price_id VARCHAR(10) PRIMARY KEY,
            district_id VARCHAR(10) NOT NULL,
            station_id VARCHAR(10) NOT NULL,
            CONSTRAINT fk_district_price_district
                FOREIGN KEY (district_id) REFERENCES districts(district_id),
            CONSTRAINT fk_district_price_station
                FOREIGN KEY (station_id) REFERENCES police_stations(station_id)
        )
        """)

        tables.append("""
        CREATE TABLE IF NOT EXISTS bars_in_district (
            bar_district_id INT AUTO_INCREMENT PRIMARY KEY,
            district_id VARCHAR(10) NOT NULL,
            bar_id VARCHAR(10) NOT NULL,
            CONSTRAINT fk_bars_in_district_district
                FOREIGN KEY (district_id) REFERENCES districts(district_id),
            CONSTRAINT fk_bars_in_district_bar
                FOREIGN KEY (bar_id) REFERENCES bars(bar_id)
        )
        """)

        tables.append("""
        CREATE TABLE IF NOT EXISTS officers_in_station (
            OIS_id INT AUTO_INCREMENT PRIMARY KEY,
            email VARCHAR(100) NOT NULL,
            station_id VARCHAR(10) NOT NULL,
            CONSTRAINT fk_officers_in_station_user
                FOREIGN KEY (email) REFERENCES users(email),
            CONSTRAINT fk_officers_in_station_station
                FOREIGN KEY (station_id) REFERENCES police_stations(station_id)
        )
        """)

        tables.append("""
        CREATE TABLE IF NOT EXISTS members_per_council (
            MPCC_id INT AUTO_INCREMENT PRIMARY KEY,
            email VARCHAR(100) NOT NULL,
            council_id VARCHAR(10) NOT NULL,
            CONSTRAINT fk_members_per_council_user
                FOREIGN KEY (email) REFERENCES users(email),
            CONSTRAINT fk_members_per_council_council
                FOREIGN KEY (council_id) REFERENCES city_councils(council_id)
        )
        """)

        tables.append("""
        CREATE TABLE IF NOT EXISTS licenses (
            license_id INT AUTO_INCREMENT PRIMARY KEY,
            email VARCHAR(100) NOT NULL,
            bar_id VARCHAR(10) NOT NULL,
            approved_by_user_id VARCHAR(100),
            status ENUM('submitted', 'pending', 'approved', 'rejected', 'expired') DEFAULT 'submitted',
            submitted_at DATETIME,
            approved_at DATETIME,
            expires_at DATETIME,
            votes VARCHAR(500),
            CONSTRAINT fk_license_user
                FOREIGN KEY (email) REFERENCES users(email),
            CONSTRAINT fk_license_bar
                FOREIGN KEY (bar_id) REFERENCES bars(bar_id),
            CONSTRAINT fk_license_approved_by
                FOREIGN KEY (approved_by_user_id) REFERENCES users(email)
        )
        """)

        tables.append("""
        CREATE TABLE IF NOT EXISTS licenses_per_bar (
            LPB_id INT AUTO_INCREMENT PRIMARY KEY,
            bar_id VARCHAR(10) NOT NULL,
            email VARCHAR(100) NOT NULL,
            license_id INT NOT NULL,
            date DATETIME,
            CONSTRAINT fk_lpb_bar
                FOREIGN KEY (bar_id) REFERENCES bars(bar_id),
            CONSTRAINT fk_lpb_user
                FOREIGN KEY (email) REFERENCES users(email),
            CONSTRAINT fk_lpb_license
                FOREIGN KEY (license_id) REFERENCES licenses(license_id)
        )
        """)

        tables.append("""
        CREATE TABLE IF NOT EXISTS bar_ownership_history (
            history_id VARCHAR(20) PRIMARY KEY,
            bar_id VARCHAR(10) NOT NULL,
            council_id VARCHAR(10) ,
            license_id INT,
            start_date DATETIME,
            end_date DATETIME,
            is_owned BOOLEAN,
            notes TEXT,
            CONSTRAINT fk_bar_ownership_bar
                FOREIGN KEY (bar_id) REFERENCES bars(bar_id),
            CONSTRAINT fk_bar_ownership_council
                FOREIGN KEY (council_id) REFERENCES city_councils(council_id),
            CONSTRAINT fk_bar_ownership_license
                FOREIGN KEY (license_id) REFERENCES licenses(license_id)
        )
        """)

        tables.append("""
        CREATE TABLE IF NOT EXISTS sensors (
            sensor_id VARCHAR(10) PRIMARY KEY,
            bar_id VARCHAR(10) NOT NULL,
            sensor_type ENUM('distance', 'adc', 'camera') NOT NULL,
            location VARCHAR(50),
            registered_at DATETIME,
            is_active BOOLEAN DEFAULT TRUE,
            CONSTRAINT fk_sensor_bar
                FOREIGN KEY (bar_id) REFERENCES bars(bar_id)
        )
        """)

        tables.append("""
        CREATE TABLE IF NOT EXISTS sensors_per_bar (
            SPB_id INT AUTO_INCREMENT PRIMARY KEY,
            sensor_id VARCHAR(10) NOT NULL,
            bar_id VARCHAR(10) NOT NULL,
            date DATETIME,
            CONSTRAINT fk_spb_sensor
                FOREIGN KEY (sensor_id) REFERENCES sensors(sensor_id),
            CONSTRAINT fk_spb_bar
                FOREIGN KEY (bar_id) REFERENCES bars(bar_id)
        )
        """)

        tables.append("""
        CREATE TABLE IF NOT EXISTS distance_readings (
            reading_id INT AUTO_INCREMENT PRIMARY KEY,
            sensor_id VARCHAR(10) NOT NULL,
            distance_cm DECIMAL(10,2),
            occupancy ENUM('empty', 'low', 'medium', 'high', 'full'),
            timestamp DATETIME,
            CONSTRAINT fk_distance_reading_sensor
                FOREIGN KEY (sensor_id) REFERENCES sensors(sensor_id)
        )
        """)

        tables.append("""
        CREATE TABLE IF NOT EXISTS adc_readings (
            reading_id INT AUTO_INCREMENT PRIMARY KEY,
            sensor_id VARCHAR(10) NOT NULL,
            sensor_type ENUM('distance', 'adc', 'camera') NOT NULL,
            adc_value INT,
            timestamp DATETIME,
            CONSTRAINT fk_adc_reading_sensor
                FOREIGN KEY (sensor_id) REFERENCES sensors(sensor_id)
        )
        """)

        tables.append("""
        CREATE TABLE IF NOT EXISTS camera_readings (
            reading_id INT AUTO_INCREMENT PRIMARY KEY,
            sensor_id VARCHAR(10) NOT NULL,
            image_blob MEDIUMBLOB,
            image_ref VARCHAR(100),
            timestamp DATETIME,
            CONSTRAINT fk_camera_reading_sensor
                FOREIGN KEY (sensor_id) REFERENCES sensors(sensor_id)
        )
        """)

        tables.append("""
                CREATE TABLE IF NOT EXISTS bar_requests (
            request_id INT AUTO_INCREMENT PRIMARY KEY,
            customer_email VARCHAR(100) NOT NULL,
            bar_name VARCHAR(100) NOT NULL,
            bar_address VARCHAR(100) NOT NULL,
            license_type VARCHAR(100) NOT NULL,
            district_id VARCHAR(10) NOT NULL,
            status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending',
            submitted_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            reviewed_at DATETIME,
            reviewed_by VARCHAR(100),
            CONSTRAINT fk_bar_requests_user
                FOREIGN KEY (customer_email) REFERENCES users(email),
            CONSTRAINT fk_bar_requests_district
                FOREIGN KEY (district_id) REFERENCES districts(district_id),
            CONSTRAINT fk_bar_reviewed_by
                FOREIGN KEY (reviewed_by) REFERENCES users(email)
        )
            """)

        tables.append("""
                      CREATE TABLE IF NOT EXISTS bar_transfer_requests (
                          transfer_id INT AUTO_INCREMENT PRIMARY KEY,
                          bar_id VARCHAR(10) NOT NULL,
                          current_owner_email VARCHAR(100) NOT NULL,
                          new_owner_email VARCHAR(100) NOT NULL,
                          status ENUM('pending','approved','rejected') DEFAULT 'pending',
                          requested_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                          reviewed_at DATETIME,
                          reviewed_by VARCHAR(100),
                          notes TEXT,
                          CONSTRAINT fk_transfer_bar
                          FOREIGN KEY(bar_id) REFERENCES bars(bar_id),
                          CONSTRAINT fk_transfer_current_owner
                          FOREIGN KEY (current_owner_email) REFERENCES users(email),
                          CONSTRAINT fk_transfer_new_owner
                          FOREIGN KEY(new_owner_email) REFERENCES users (email),
                          CONSTRAINT fk_transfer_reviewed_by
                          FOREIGN KEY ( reviewed_by) REFERENCES users (email)
                          )
                      """)
        tables.append("""
        CREATE TABLE IF NOT EXISTS bar_update_requests (
            update_id INT AUTO_INCREMENT PRIMARY KEY,
            bar_id VARCHAR(10) NOT NULL,
            owner_email VARCHAR(100) NOT NULL,
            new_name VARCHAR(100),
            new_address VARCHAR(100),
            new_capacity INT,
            reason TEXT,
            status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending',
            requested_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            reviewed_at DATETIME,
            reviewed_by VARCHAR(100),
            CONSTRAINT fk_update_bar
                FOREIGN KEY (bar_id) REFERENCES bars(bar_id),
            CONSTRAINT fk_update_owner
                FOREIGN KEY (owner_email) REFERENCES users(email),
            CONSTRAINT fk_update_reviewed_by
                FOREIGN KEY (reviewed_by) REFERENCES users(email)
        )
        """)

        for i, table_sql in enumerate(tables, start=1):
            try:
                cursor.execute(table_sql)
                print(f"Created table {i}/{len(tables)}")
            except Error as e:
                print(f"\nError creating table {i}: {e}")
                print("SQL was:")
                print(table_sql)
                raise

        cursor.execute("SHOW TABLES LIKE 'bar_requests'")
        result = cursor.fetchone()
        print("bar_requests check:", result)

        connection.commit()
        print("All tables created successfully")

    except Error as e:
        print(f"Database error: {e}")

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()
            print("MySQL connection closed")


create_database_and_tables()

