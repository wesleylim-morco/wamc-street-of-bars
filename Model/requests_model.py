from mysql.connector import Error

from Model.db import Database


VALID_SENSOR_TYPES = {"air quality", "ldr", "distance", "camera"}


class RequestsModel:
    def __init__(self):
        self.last_error: str | None = None

    def _table_exists(self, cursor, table_name: str) -> bool:
        cursor.execute("SHOW TABLES LIKE %s", (table_name,))
        return cursor.fetchone() is not None

    def _column_exists(self, cursor, table_name: str, column_name: str) -> bool:
        cursor.execute(f"SHOW COLUMNS FROM {table_name} LIKE %s", (column_name,))
        return cursor.fetchone() is not None

    def _ensure_sensor_request_tables(self, cursor):
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS bar_request_sensors (
                request_sensor_id INT AUTO_INCREMENT PRIMARY KEY,
                request_id INT NOT NULL,
                sensor_type ENUM('air quality','ldr','distance','camera') NOT NULL,
                location VARCHAR(50) NOT NULL,
                FOREIGN KEY (request_id) REFERENCES bar_requests(request_id)
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS sensor_add_requests (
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
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS sensor_add_request_items (
                sensor_item_id INT AUTO_INCREMENT PRIMARY KEY,
                sensor_request_id INT NOT NULL,
                sensor_type ENUM('air quality','ldr','distance','camera') NOT NULL,
                location VARCHAR(50) NOT NULL,
                FOREIGN KEY (sensor_request_id) REFERENCES sensor_add_requests(sensor_request_id)
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS bar_delete_requests (
                delete_id INT AUTO_INCREMENT PRIMARY KEY,
                bar_id INT NOT NULL,
                bar_name_snapshot VARCHAR(100) DEFAULT NULL,
                bar_address_snapshot VARCHAR(255) DEFAULT NULL,
                district_id INT DEFAULT NULL,
                owner_email VARCHAR(100) NOT NULL,
                reason TEXT DEFAULT NULL,
                status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending',
                requested_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                reviewed_at DATETIME DEFAULT NULL,
                reviewed_by VARCHAR(100) DEFAULT NULL,
                INDEX (bar_id),
                INDEX (district_id),
                INDEX (owner_email),
                INDEX (reviewed_by),
                FOREIGN KEY (district_id) REFERENCES districts(district_id),
                FOREIGN KEY (owner_email) REFERENCES users(email),
                FOREIGN KEY (reviewed_by) REFERENCES users(email)
            )
            """
        )

    def _column_extra_contains(self, cursor, table_name: str, column_name: str, value: str) -> bool:
        cursor.execute(f"SHOW COLUMNS FROM {table_name} LIKE %s", (column_name,))
        row = cursor.fetchone()
        if not row:
            return False

        extra = row.get("Extra") if isinstance(row, dict) else row[5]
        return value.lower() in (extra or "").lower()

    def _next_bar_id(self, cursor):
        cursor.execute("SELECT COALESCE(MAX(bar_id), 0) + 1 AS next_bar_id FROM bars")
        row = cursor.fetchone() or {}
        return row.get("next_bar_id") if isinstance(row, dict) else row[0]

    def _next_sensor_id(self, cursor):
        cursor.execute("SELECT COALESCE(MAX(sensor_id), 0) + 1 AS next_sensor_id FROM sensors")
        row = cursor.fetchone() or {}
        return row.get("next_sensor_id") if isinstance(row, dict) else row[0]

    def _default_bar_coordinates(self, cursor, district_id):
        required_columns = ("min_x", "max_x", "min_y", "max_y")
        if not all(self._column_exists(cursor, "districts", col) for col in required_columns):
            return 0, 0

        cursor.execute(
            """
            SELECT min_x, max_x, min_y, max_y
            FROM districts
            WHERE district_id = %s
            """,
            (district_id,),
        )
        row = cursor.fetchone()
        if not row:
            return 0, 0

        min_x = row.get("min_x") if isinstance(row, dict) else row[0]
        max_x = row.get("max_x") if isinstance(row, dict) else row[1]
        min_y = row.get("min_y") if isinstance(row, dict) else row[2]
        max_y = row.get("max_y") if isinstance(row, dict) else row[3]

        if None in (min_x, max_x, min_y, max_y):
            return 0, 0

        pad = 5
        safe_min_x = min_x + pad
        safe_max_x = max_x - pad
        safe_min_y = min_y + pad
        safe_max_y = max_y - pad

        if safe_min_x > safe_max_x or safe_min_y > safe_max_y:
            return round((min_x + max_x) / 2), round((min_y + max_y) / 2)

        cursor.execute(
            """
            SELECT map_x, map_y
            FROM bars
            WHERE district_id = %s
              AND map_x IS NOT NULL
              AND map_y IS NOT NULL
            """,
            (district_id,),
        )
        existing = [
            (
                row.get("map_x") if isinstance(row, dict) else row[0],
                row.get("map_y") if isinstance(row, dict) else row[1],
            )
            for row in cursor.fetchall()
        ]

        center_x = (safe_min_x + safe_max_x) / 2
        center_y = (safe_min_y + safe_max_y) / 2

        x_values = [
            round(safe_min_x + ((safe_max_x - safe_min_x) * i / 4))
            for i in range(5)
        ]
        y_values = [
            round(safe_min_y + ((safe_max_y - safe_min_y) * i / 4))
            for i in range(5)
        ]
        candidates = sorted(set((x, y) for x in x_values for y in y_values))

        if not existing:
            return round(center_x), round(center_y)

        occupied = set(existing)
        best_candidate = None
        best_score = None

        for candidate in candidates:
            if candidate in occupied:
                continue

            distance_score = min(
                (candidate[0] - x) ** 2 + (candidate[1] - y) ** 2
                for x, y in existing
            )
            center_score = (
                (candidate[0] - center_x) ** 2
                + (candidate[1] - center_y) ** 2
            )
            score = (distance_score, -center_score, -candidate[0], -candidate[1])

            if best_score is None or score > best_score:
                best_score = score
                best_candidate = candidate

        return best_candidate if best_candidate else (round(center_x), round(center_y))

    def _normalize_sensor_items(self, sensors):
        cleaned = []
        for sensor in sensors or []:
            sensor_type = (sensor.get("sensor_type") or "").strip().lower()
            location = (sensor.get("location") or "").strip()

            if sensor_type == "air_quality":
                sensor_type = "air quality"

            if sensor_type not in VALID_SENSOR_TYPES:
                return [], f"Invalid sensor type: {sensor_type or '-'}"

            if not location:
                return [], "Each sensor needs a location"

            cleaned.append({
                "sensor_type": sensor_type,
                "location": location,
            })

        if not cleaned:
            return [], "Please add at least one sensor"

        return cleaned, None

    def _insert_active_sensors(self, cursor, bar_id, sensors):
        for sensor in sensors:
            if self._column_extra_contains(cursor, "sensors", "sensor_id", "auto_increment"):
                cursor.execute(
                    """
                    INSERT INTO sensors (bar_id, sensor_type, location, registered_at, is_active)
                    VALUES (%s, %s, %s, NOW(), 1)
                    """,
                    (bar_id, sensor["sensor_type"], sensor["location"]),
                )
                sensor_id = cursor.lastrowid
            else:
                sensor_id = self._next_sensor_id(cursor)
                cursor.execute(
                    """
                    INSERT INTO sensors (sensor_id, bar_id, sensor_type, location, registered_at, is_active)
                    VALUES (%s, %s, %s, %s, NOW(), 1)
                    """,
                    (sensor_id, bar_id, sensor["sensor_type"], sensor["location"]),
                )

            cursor.execute(
                """
                INSERT INTO sensors_per_bar (sensor_id, bar_id, date)
                VALUES (%s, %s, NOW())
                """,
                (sensor_id, bar_id),
            )

    def create_bar_request(self, customer_email, bar_name, bar_address, license_type, district_id, sensors=None):
        conn = None
        cursor = None

        try:
            sensor_items, validation_error = self._normalize_sensor_items(sensors)
            if validation_error:
                return False

            conn = Database.get_connection()
            cursor = conn.cursor()
            self._ensure_sensor_request_tables(cursor)

            cursor.execute(
                """
                INSERT INTO bar_requests
                (customer_email, bar_name, bar_address, license_type, district_id, status)
                VALUES (%s, %s, %s, %s, %s, 'pending')
                """,
                (customer_email, bar_name, bar_address, license_type, district_id),
            )
            request_id = cursor.lastrowid

            for sensor in sensor_items:
                cursor.execute(
                    """
                    INSERT INTO bar_request_sensors (request_id, sensor_type, location)
                    VALUES (%s, %s, %s)
                    """,
                    (request_id, sensor["sensor_type"], sensor["location"]),
                )

            conn.commit()
            return True

        except Error as e:
            print(f"Database error while creating bar request: {e}")
            return False

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_pending_bar_requests(self, council_email):
        if not council_email:
            return []

        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            self._ensure_sensor_request_tables(cursor)

            cursor.execute(
                """
                SELECT
                    br.request_id,
                    br.customer_email,
                    br.bar_name,
                    br.bar_address,
                    br.license_type,
                    br.district_id,
                    d.name AS district_name,
                    br.status,
                    br.submitted_at
                FROM bar_requests br
                JOIN districts d ON br.district_id = d.district_id
                WHERE br.status = 'pending'
                  AND br.district_id IN (
                      SELECT cc.district_id
                      FROM members_per_council mpc
                      JOIN city_councils cc ON cc.council_id = mpc.council_id
                      WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                  )
                ORDER BY br.submitted_at DESC
                """,
                (council_email,),
            )
            requests = cursor.fetchall()
            if not requests:
                return []

            request_ids = [row["request_id"] for row in requests]
            placeholders = ", ".join(["%s"] * len(request_ids))
            cursor.execute(
                f"""
                SELECT request_id, sensor_type, location
                FROM bar_request_sensors
                WHERE request_id IN ({placeholders})
                ORDER BY request_sensor_id
                """,
                tuple(request_ids),
            )
            sensors_by_request = {}
            for row in cursor.fetchall():
                sensors_by_request.setdefault(row["request_id"], []).append({
                    "sensor_type": row["sensor_type"],
                    "location": row["location"],
                })

            for request in requests:
                request["sensors"] = sensors_by_request.get(request["request_id"], [])

            return requests

        except Error as e:
            print(f"Database error while loading bar requests: {e}")
            return []

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def reject_bar_request(self, request_id, reviewed_by):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor()

            cursor.execute(
                """
                UPDATE bar_requests
                SET status = 'rejected',
                    reviewed_at = NOW(),
                    reviewed_by = %s
                WHERE request_id = %s
                  AND status = 'pending'
                  AND district_id IN (
                      SELECT cc.district_id
                      FROM members_per_council mpc
                      JOIN city_councils cc ON cc.council_id = mpc.council_id
                      WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                  )
                """,
                (reviewed_by, request_id, reviewed_by),
            )
            conn.commit()
            return cursor.rowcount > 0

        except Error as e:
            print(f"Database error while rejecting request: {e}")
            return False

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def approve_bar_request(self, request_id, reviewed_by):
        conn = None
        cursor = None

        try:
            self.last_error = None
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            self._ensure_sensor_request_tables(cursor)

            cursor.execute(
                """
                SELECT request_id, customer_email, bar_name, bar_address, district_id
                FROM bar_requests
                WHERE request_id = %s AND status = 'pending'
                  AND district_id IN (
                      SELECT cc.district_id
                      FROM members_per_council mpc
                      JOIN city_councils cc ON cc.council_id = mpc.council_id
                      WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                  )
                """,
                (request_id, reviewed_by),
            )
            request_row = cursor.fetchone()

            if not request_row:
                return False

            cursor.execute(
                """
                SELECT sensor_type, location
                FROM bar_request_sensors
                WHERE request_id = %s
                ORDER BY request_sensor_id
                """,
                (request_id,),
            )
            requested_sensors = cursor.fetchall()
            if not requested_sensors:
                self.last_error = "The bar request has no sensors to create."
                return False

            new_bar_id = self._next_bar_id(cursor)
            map_x, map_y = self._default_bar_coordinates(cursor, request_row["district_id"])

            cursor.execute(
                """
                INSERT INTO bars
                (bar_id, district_id, name, address, capacity, approval_status, approved_at, map_x, map_y)
                VALUES (%s, %s, %s, %s, %s, 'approved', NOW(), %s, %s)
                """,
                (
                    new_bar_id,
                    request_row["district_id"],
                    request_row["bar_name"],
                    request_row["bar_address"],
                    120,
                    map_x,
                    map_y,
                ),
            )

            cursor.execute(
                """
                INSERT INTO bars_in_district (district_id, bar_id)
                VALUES (%s, %s)
                """,
                (request_row["district_id"], new_bar_id),
            )

            license_id_value = None
            if self._table_exists(cursor, "licenses"):
                approved_by_col = self._column_exists(cursor, "licenses", "approved_by_user_id")
                license_sql = (
                    """
                    INSERT INTO licenses
                    (email, bar_id, approved_by_user_id, status, submitted_at, approved_at)
                    VALUES (%s, %s, %s, 'approved', NOW(), NOW())
                    """
                    if approved_by_col else
                    """
                    INSERT INTO licenses
                    (email, bar_id, status, submitted_at, approved_at)
                    VALUES (%s, %s, 'approved', NOW(), NOW())
                    """
                )
                license_params = (
                    (request_row["customer_email"], new_bar_id, reviewed_by)
                    if approved_by_col else
                    (request_row["customer_email"], new_bar_id)
                )
                cursor.execute(license_sql, license_params)
                license_id_value = cursor.lastrowid

                if self._table_exists(cursor, "licenses_per_bar"):
                    cursor.execute(
                        """
                        INSERT INTO licenses_per_bar (bar_id, email, license_id, date)
                        VALUES (%s, %s, %s, NOW())
                        """,
                        (new_bar_id, request_row["customer_email"], license_id_value),
                    )
            else:
                cursor.execute(
                    """
                    SELECT COALESCE(MAX(CAST(license_id AS UNSIGNED)), 100) AS max_license_num
                    FROM bar_ownership_history
                    WHERE license_id REGEXP '^[0-9]+$'
                    """
                )
                max_license_num = (cursor.fetchone() or {}).get("max_license_num", 100)
                next_license_num = int(max_license_num or 100) + 1
                license_id_value = str(next_license_num)

            cursor.execute(
                """
                UPDATE users
                SET role = 'bar_owner'
                WHERE email = %s
                """,
                (request_row["customer_email"],),
            )

            if self._column_exists(cursor, "bar_ownership_history", "email"):
                cursor.execute(
                    """
                    INSERT INTO bar_ownership_history
                    (email, bar_id, license_id, start_date, end_date, is_owned, notes)
                    VALUES (%s, %s, %s, NOW(), NULL, 1, 'Initial ownership after bar approval')
                    """,
                    (
                        request_row["customer_email"],
                        new_bar_id,
                        str(license_id_value) if license_id_value is not None else None,
                    ),
                )

            if self._table_exists(cursor, "users_access_bar"):
                cursor.execute(
                    """
                    INSERT INTO users_access_bar (email, bar_id)
                    VALUES (%s, %s)
                    """,
                    (request_row["customer_email"], new_bar_id),
                )

            self._insert_active_sensors(cursor, new_bar_id, requested_sensors)

            cursor.execute(
                """
                UPDATE bar_requests
                SET status = 'approved',
                    reviewed_at = NOW(),
                    reviewed_by = %s
                WHERE request_id = %s
                """,
                (reviewed_by, request_id),
            )

            conn.commit()
            return True

        except Error as e:
            self.last_error = str(e)
            print(f"Database error while approving request: {e}")
            if conn:
                conn.rollback()
            return False

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def create_transfer_request(self, current_owner_email, new_owner_email):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            self._ensure_sensor_request_tables(cursor)

            cursor.execute(
                """
                SELECT bar_id
                FROM bar_ownership_history
                WHERE email = %s
                  AND is_owned = 1
                  AND end_date IS NULL
                ORDER BY start_date DESC
                LIMIT 1
                """,
                (current_owner_email,),
            )
            bar_row = cursor.fetchone()

            if not bar_row:
                return False, "No owned bar found"

            bar_id = bar_row["bar_id"]

            cursor.execute(
                """
                SELECT email, role
                FROM users
                WHERE email = %s
                """,
                (new_owner_email,),
            )
            new_user = cursor.fetchone()

            if not new_user:
                return False, "User not found"

            if new_owner_email == current_owner_email:
                return False, "You cannot transfer the bar to yourself"

            if new_user["role"] != "customer":
                return False, "Target user must be a customer"

            cursor.execute(
                """
                SELECT 1
                FROM bar_ownership_history
                WHERE email = %s
                  AND is_owned = 1
                  AND end_date IS NULL
                LIMIT 1
                """,
                (new_owner_email,),
            )
            if cursor.fetchone():
                return False, "Target user already owns a bar"

            cursor.execute(
                """
                SELECT 1
                FROM bar_transfer_requests
                WHERE bar_id = %s
                  AND status = 'pending'
                LIMIT 1
                """,
                (bar_id,),
            )
            if cursor.fetchone():
                return False, "This bar already has a pending transfer request"

            cursor.execute(
                """
                INSERT INTO bar_transfer_requests
                (bar_id, current_owner_email, new_owner_email, status, requested_at)
                VALUES (%s, %s, %s, 'pending', NOW())
                """,
                (bar_id, current_owner_email, new_owner_email),
            )

            conn.commit()
            return True, "Transfer request sent to City Council"

        except Error as e:
            print(f"Database error while creating transfer request: {e}")
            return False, "Failed to create transfer request"

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_pending_transfer_requests(self, council_email):
        if not council_email:
            return []

        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            self._ensure_sensor_request_tables(cursor)

            cursor.execute(
                """
                SELECT
                    tr.transfer_id,
                    tr.bar_id,
                    b.name AS bar_name,
                    tr.current_owner_email,
                    u1.username AS current_owner_name,
                    tr.new_owner_email,
                    u2.username AS new_owner_name,
                    tr.status,
                    tr.requested_at
                FROM bar_transfer_requests tr
                JOIN bars b ON tr.bar_id = b.bar_id
                JOIN users u1 ON tr.current_owner_email = u1.email
                JOIN users u2 ON tr.new_owner_email = u2.email
                WHERE tr.status = 'pending'
                  AND b.district_id IN (
                      SELECT cc.district_id
                      FROM members_per_council mpc
                      JOIN city_councils cc ON cc.council_id = mpc.council_id
                      WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                  )
                ORDER BY tr.requested_at DESC
                """,
                (council_email,),
            )
            return cursor.fetchall()

        except Error as e:
            print(f"Database error while loading transfer requests: {e}")
            return []

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def reject_transfer_request(self, transfer_id, reviewed_by):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor()

            cursor.execute(
                """
                UPDATE bar_transfer_requests tr
                JOIN bars b ON tr.bar_id = b.bar_id
                SET tr.status = 'rejected',
                    tr.reviewed_at = NOW(),
                    tr.reviewed_by = %s
                WHERE tr.transfer_id = %s
                  AND tr.status = 'pending'
                  AND b.district_id IN (
                      SELECT cc.district_id
                      FROM members_per_council mpc
                      JOIN city_councils cc ON cc.council_id = mpc.council_id
                      WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                  )
                """,
                (reviewed_by, transfer_id, reviewed_by),
            )

            conn.commit()
            return cursor.rowcount > 0

        except Error as e:
            print(f"Database error while rejecting transfer request: {e}")
            return False

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def approve_transfer_request(self, transfer_id, reviewed_by):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            self._ensure_sensor_request_tables(cursor)

            cursor.execute(
                """
                SELECT tr.transfer_id, tr.bar_id, tr.current_owner_email, tr.new_owner_email
                FROM bar_transfer_requests tr
                JOIN bars b ON tr.bar_id = b.bar_id
                WHERE tr.transfer_id = %s
                  AND tr.status = 'pending'
                  AND b.district_id IN (
                      SELECT cc.district_id
                      FROM members_per_council mpc
                      JOIN city_councils cc ON cc.council_id = mpc.council_id
                      WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                  )
                """,
                (transfer_id, reviewed_by),
            )
            request_row = cursor.fetchone()

            if not request_row:
                return False

            bar_id = request_row["bar_id"]
            current_owner_email = request_row["current_owner_email"]
            new_owner_email = request_row["new_owner_email"]

            cursor.execute(
                """
                SELECT 1
                FROM bar_ownership_history
                WHERE email = %s
                  AND is_owned = 1
                  AND end_date IS NULL
                LIMIT 1
                """,
                (new_owner_email,),
            )
            if cursor.fetchone():
                return False

            cursor.execute(
                """
                UPDATE bar_ownership_history
                SET end_date = NOW(),
                    is_owned = 0,
                    notes = 'Ownership transferred'
                WHERE bar_id = %s
                  AND is_owned = 1
                  AND end_date IS NULL
                """,
                (bar_id,),
            )

            cursor.execute(
                """
                INSERT INTO bar_ownership_history
                (email, bar_id, license_id, start_date, end_date, is_owned, notes)
                VALUES (%s, %s, NULL, NOW(), NULL, 1, 'Approved ownership transfer')
                """,
                (new_owner_email, bar_id),
            )

            cursor.execute(
                """
                UPDATE users
                SET role = 'customer'
                WHERE email = %s
                """,
                (current_owner_email,),
            )

            cursor.execute(
                """
                UPDATE users
                SET role = 'bar_owner'
                WHERE email = %s
                """,
                (new_owner_email,),
            )

            cursor.execute(
                """
                UPDATE bar_transfer_requests
                SET status = 'approved',
                    reviewed_at = NOW(),
                    reviewed_by = %s
                WHERE transfer_id = %s
                """,
                (reviewed_by, transfer_id),
            )

            conn.commit()
            return True

        except Error as e:
            print(f"Database error while approving transfer request: {e}")
            if conn:
                conn.rollback()
            return False

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def _ensure_update_sensor_tables(self, cursor):
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS bar_update_request_sensors_add (
                id INT AUTO_INCREMENT PRIMARY KEY,
                update_id INT NOT NULL,
                sensor_type ENUM('air quality','ldr','distance','camera') NOT NULL,
                location VARCHAR(50) NOT NULL,
                FOREIGN KEY (update_id) REFERENCES bar_update_requests(update_id)
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS bar_update_request_sensors_remove (
                id INT AUTO_INCREMENT PRIMARY KEY,
                update_id INT NOT NULL,
                sensor_id INT NOT NULL,
                FOREIGN KEY (update_id) REFERENCES bar_update_requests(update_id)
            )
            """
        )

    def create_update_request(self, owner_email, bar_id=None, new_name=None, new_address=None,
                              new_capacity=None, reason=None,
                              license_type=None, sensors_to_add=None, sensors_to_remove=None):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            self._ensure_update_sensor_tables(cursor)

            if bar_id is not None:
                # validate owner actually owns this specific bar
                cursor.execute(
                    """
                    SELECT bar_id
                    FROM bar_ownership_history
                    WHERE email = %s
                      AND bar_id = %s
                      AND is_owned = 1
                      AND end_date IS NULL
                    LIMIT 1
                    """,
                    (owner_email, bar_id),
                )
                row = cursor.fetchone()
                if not row:
                    return False, "You don't own this bar"
            else:
                cursor.execute(
                    """
                    SELECT bar_id
                    FROM bar_ownership_history
                    WHERE email = %s
                      AND is_owned = 1
                      AND end_date IS NULL
                    ORDER BY start_date DESC
                    LIMIT 1
                    """,
                    (owner_email,),
                )
                row = cursor.fetchone()
                if not row:
                    return False, "No owned bar found"

            has_field_change = any([
                new_name, new_address,
                new_capacity not in (None, ""),
                license_type,
            ])
            has_sensor_change = bool(sensors_to_add or sensors_to_remove)
            if not has_field_change and not has_sensor_change:
                return False, "No changes detected"

            capacity_value = None
            if new_capacity not in (None, ""):
                try:
                    capacity_value = int(new_capacity)
                except ValueError:
                    return False, "Capacity must be a number"

            if not self._column_exists(cursor, "bar_update_requests", "new_license_type"):
                cursor.execute(
                    "ALTER TABLE bar_update_requests ADD COLUMN new_license_type VARCHAR(100) DEFAULT NULL"
                )

            cursor.execute(
                """
                INSERT INTO bar_update_requests
                (bar_id, owner_email, new_name, new_address, new_capacity, new_license_type, reason, status, requested_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, 'pending', NOW())
                """,
                (
                    row["bar_id"],
                    owner_email,
                    new_name if new_name else None,
                    new_address if new_address else None,
                    capacity_value,
                    license_type if license_type else None,
                    reason if reason else None,
                ),
            )
            update_id = cursor.lastrowid

            for s in (sensors_to_add or []):
                cursor.execute(
                    """
                    INSERT INTO bar_update_request_sensors_add (update_id, sensor_type, location)
                    VALUES (%s, %s, %s)
                    """,
                    (update_id, s["sensor_type"], s["location"]),
                )

            for sensor_id in (sensors_to_remove or []):
                cursor.execute(
                    """
                    INSERT INTO bar_update_request_sensors_remove (update_id, sensor_id)
                    VALUES (%s, %s)
                    """,
                    (update_id, sensor_id),
                )

            conn.commit()
            return True, "Request sent to City Council"

        except Error as e:
            print(f"Database error while creating update request: {e}")
            if conn:
                conn.rollback()
            return False, "Failed to create update request"

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_pending_update_requests(self, council_email):
        if not council_email:
            return []

        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            has_license_col = self._column_exists(cursor, "bar_update_requests", "new_license_type")
            license_select = ", ur.new_license_type" if has_license_col else ""

            cursor.execute(
                f"""
                SELECT
                    ur.update_id,
                    ur.bar_id,
                    b.name AS current_bar_name,
                    ur.owner_email,
                    u.username AS owner_name,
                    ur.new_name,
                    ur.new_address,
                    ur.new_capacity,
                    ur.reason,
                    ur.status,
                    ur.requested_at
                    {license_select}
                FROM bar_update_requests ur
                JOIN bars b ON ur.bar_id = b.bar_id
                JOIN users u ON ur.owner_email = u.email
                WHERE ur.status = 'pending'
                  AND b.district_id IN (
                      SELECT cc.district_id
                      FROM members_per_council mpc
                      JOIN city_councils cc ON cc.council_id = mpc.council_id
                      WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                  )
                ORDER BY ur.requested_at DESC
                """,
                (council_email,),
            )
            return cursor.fetchall()

        except Error as e:
            print(f"Database error while loading update requests: {e}")
            return []

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def approve_update_request(self, update_id, reviewed_by):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute(
                """
                SELECT ur.*
                FROM bar_update_requests ur
                JOIN bars b ON ur.bar_id = b.bar_id
                WHERE ur.update_id = %s
                  AND ur.status = 'pending'
                  AND b.district_id IN (
                      SELECT cc.district_id
                      FROM members_per_council mpc
                      JOIN city_councils cc ON cc.council_id = mpc.council_id
                      WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                  )
                """,
                (update_id, reviewed_by),
            )
            request_row = cursor.fetchone()

            if not request_row:
                return False

            cursor.execute(
                """
                UPDATE bars
                SET
                    name     = COALESCE(%s, name),
                    address  = COALESCE(%s, address),
                    capacity = COALESCE(%s, capacity)
                WHERE bar_id = %s
                """,
                (
                    request_row["new_name"],
                    request_row["new_address"],
                    request_row["new_capacity"],
                    request_row["bar_id"],
                ),
            )

            # Apply license type if column exists and value provided
            if self._column_exists(cursor, "bar_update_requests", "new_license_type"):
                new_lic = request_row.get("new_license_type")
                if new_lic:
                    if self._column_exists(cursor, "bars", "license_type"):
                        cursor.execute(
                            "UPDATE bars SET license_type = %s WHERE bar_id = %s",
                            (new_lic, request_row["bar_id"]),
                        )
                    elif self._table_exists(cursor, "bar_ownership_history"):
                        cursor.execute(
                            """
                            UPDATE bar_ownership_history
                            SET license_id = %s
                            WHERE bar_id = %s AND is_owned = 1 AND end_date IS NULL
                            """,
                            (new_lic, request_row["bar_id"]),
                        )

            # Deactivate sensors marked for removal
            cursor.execute(
                "SHOW TABLES LIKE 'bar_update_request_sensors_remove'"
            )
            if cursor.fetchone():
                cursor.execute(
                    """
                    SELECT sensor_id FROM bar_update_request_sensors_remove
                    WHERE update_id = %s
                    """,
                    (update_id,),
                )
                for r in cursor.fetchall():
                    cursor.execute(
                        "UPDATE sensors SET is_active = 0 WHERE sensor_id = %s",
                        (r["sensor_id"],),
                    )

            # Insert new sensors from add list
            cursor.execute(
                "SHOW TABLES LIKE 'bar_update_request_sensors_add'"
            )
            if cursor.fetchone():
                cursor.execute(
                    """
                    SELECT sensor_type, location FROM bar_update_request_sensors_add
                    WHERE update_id = %s
                    """,
                    (update_id,),
                )
                for s in cursor.fetchall():
                    self._insert_active_sensors(cursor, request_row["bar_id"], [s])

            cursor.execute(
                """
                UPDATE bar_update_requests
                SET status = 'approved',
                    reviewed_at = NOW(),
                    reviewed_by = %s
                WHERE update_id = %s
                """,
                (reviewed_by, update_id),
            )

            conn.commit()
            return True

        except Error as e:
            print(f"Database error while approving update request: {e}")
            if conn:
                conn.rollback()
            return False

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def reject_update_request(self, update_id, reviewed_by):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor()
            self._ensure_sensor_request_tables(cursor)

            cursor.execute(
                """
                UPDATE bar_update_requests ur
                JOIN bars b ON ur.bar_id = b.bar_id
                SET ur.status = 'rejected',
                    ur.reviewed_at = NOW(),
                    ur.reviewed_by = %s
                WHERE ur.update_id = %s
                  AND ur.status = 'pending'
                  AND b.district_id IN (
                      SELECT cc.district_id
                      FROM members_per_council mpc
                      JOIN city_councils cc ON cc.council_id = mpc.council_id
                      WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                  )
                """,
                (reviewed_by, update_id, reviewed_by),
            )

            conn.commit()
            return cursor.rowcount > 0

        except Error as e:
            print(f"Database error while rejecting update request: {e}")
            return False

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_owned_bars_for_delete(self, owner_email):
        if not owner_email:
            return []

        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            self._ensure_sensor_request_tables(cursor)

            cursor.execute(
                """
                SELECT DISTINCT
                    b.bar_id,
                    b.name,
                    b.address,
                    b.district_id,
                    d.name AS district_name
                FROM bars b
                JOIN districts d ON b.district_id = d.district_id
                JOIN bar_ownership_history boh ON boh.bar_id = b.bar_id
                WHERE LOWER(boh.email) = LOWER(%s)
                  AND boh.is_owned = 1
                  AND boh.end_date IS NULL
                  AND NOT EXISTS (
                      SELECT 1
                      FROM bar_delete_requests bdr
                      WHERE bdr.bar_id = b.bar_id
                        AND bdr.status = 'pending'
                  )
                ORDER BY b.name
                """,
                (owner_email,),
            )
            return cursor.fetchall()

        except Error as e:
            print(f"Database error while loading owned bars for delete: {e}")
            return []

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def create_delete_request(self, owner_email, bar_id, reason):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            self._ensure_sensor_request_tables(cursor)

            cursor.execute(
                """
                SELECT
                    b.bar_id,
                    b.name,
                    b.address,
                    b.district_id
                FROM bars b
                JOIN bar_ownership_history boh ON boh.bar_id = b.bar_id
                WHERE b.bar_id = %s
                  AND LOWER(boh.email) = LOWER(%s)
                  AND boh.is_owned = 1
                  AND boh.end_date IS NULL
                LIMIT 1
                """,
                (bar_id, owner_email),
            )
            bar_row = cursor.fetchone()

            if not bar_row:
                return False, "No matching owned bar found"

            cursor.execute(
                """
                SELECT 1
                FROM bar_delete_requests
                WHERE bar_id = %s
                  AND status = 'pending'
                LIMIT 1
                """,
                (bar_id,),
            )
            if cursor.fetchone():
                return False, "This bar already has a pending delete request"

            cursor.execute(
                """
                INSERT INTO bar_delete_requests
                (bar_id, bar_name_snapshot, bar_address_snapshot, district_id,
                 owner_email, reason, status, requested_at)
                VALUES (%s, %s, %s, %s, %s, %s, 'pending', NOW())
                """,
                (
                    bar_row["bar_id"],
                    bar_row["name"],
                    bar_row["address"],
                    bar_row["district_id"],
                    owner_email,
                    reason if reason else None,
                ),
            )

            conn.commit()
            return True, "Delete request sent to City Council"

        except Error as e:
            print(f"Database error while creating delete request: {e}")
            if conn:
                conn.rollback()
            return False, "Failed to create delete request"

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_pending_delete_requests(self, council_email):
        if not council_email:
            return []

        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            self._ensure_sensor_request_tables(cursor)

            cursor.execute(
                """
                SELECT
                    dr.delete_id,
                    dr.bar_id,
                    dr.bar_name_snapshot AS bar_name,
                    dr.bar_address_snapshot AS bar_address,
                    dr.district_id,
                    d.name AS district_name,
                    dr.owner_email,
                    u.username AS owner_name,
                    dr.reason,
                    dr.status,
                    dr.requested_at
                FROM bar_delete_requests dr
                JOIN districts d ON dr.district_id = d.district_id
                JOIN users u ON dr.owner_email = u.email
                WHERE dr.status = 'pending'
                  AND dr.district_id IN (
                      SELECT cc.district_id
                      FROM members_per_council mpc
                      JOIN city_councils cc ON cc.council_id = mpc.council_id
                      WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                  )
                ORDER BY dr.requested_at DESC
                """,
                (council_email,),
            )
            return cursor.fetchall()

        except Error as e:
            print(f"Database error while loading delete requests: {e}")
            return []

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def _delete_rows_by_ids(self, cursor, table_name, id_column, ids):
        if not ids:
            return

        placeholders = ", ".join(["%s"] * len(ids))
        cursor.execute(
            f"DELETE FROM {table_name} WHERE {id_column} IN ({placeholders})",
            tuple(ids),
        )

    def approve_delete_request(self, delete_id, reviewed_by):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            self._ensure_sensor_request_tables(cursor)

            cursor.execute(
                """
                SELECT
                    dr.delete_id,
                    dr.bar_id,
                    dr.owner_email
                FROM bar_delete_requests dr
                JOIN bars b ON dr.bar_id = b.bar_id
                WHERE dr.delete_id = %s
                  AND dr.status = 'pending'
                  AND b.district_id IN (
                      SELECT cc.district_id
                      FROM members_per_council mpc
                      JOIN city_councils cc ON cc.council_id = mpc.council_id
                      WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                  )
                """,
                (delete_id, reviewed_by),
            )
            request_row = cursor.fetchone()

            if not request_row:
                return False

            bar_id = request_row["bar_id"]
            owner_email = request_row["owner_email"]

            cursor.execute(
                """
                SELECT sensor_id
                FROM sensors
                WHERE bar_id = %s
                """,
                (bar_id,),
            )
            sensor_ids = [row["sensor_id"] for row in cursor.fetchall()]

            self._delete_rows_by_ids(cursor, "sensors_per_bar", "sensor_id", sensor_ids)

            if sensor_ids:
                placeholders = ", ".join(["%s"] * len(sensor_ids))
                if self._column_exists(cursor, "sensors", "assigned_until"):
                    cursor.execute(
                        f"""
                        UPDATE sensors
                        SET bar_id = NULL,
                            assigned_until = COALESCE(assigned_until, NOW())
                        WHERE sensor_id IN ({placeholders})
                        """,
                        tuple(sensor_ids),
                    )
                else:
                    cursor.execute(
                        f"""
                        UPDATE sensors
                        SET bar_id = NULL
                        WHERE sensor_id IN ({placeholders})
                        """,
                        tuple(sensor_ids),
                    )

            cursor.execute(
                """
                SELECT sensor_request_id
                FROM sensor_add_requests
                WHERE bar_id = %s
                """,
                (bar_id,),
            )
            sensor_request_ids = [
                row["sensor_request_id"] for row in cursor.fetchall()
            ]
            self._delete_rows_by_ids(
                cursor,
                "sensor_add_request_items",
                "sensor_request_id",
                sensor_request_ids,
            )

            cursor.execute("DELETE FROM sensor_add_requests WHERE bar_id = %s", (bar_id,))
            cursor.execute("DELETE FROM users_access_bar WHERE bar_id = %s", (bar_id,))
            cursor.execute("DELETE FROM bars_in_district WHERE bar_id = %s", (bar_id,))

            if self._table_exists(cursor, "licenses_per_bar") and self._column_exists(cursor, "licenses_per_bar", "bar_id"):
                cursor.execute("DELETE FROM licenses_per_bar WHERE bar_id = %s", (bar_id,))

            if self._table_exists(cursor, "licenses") and self._column_exists(cursor, "licenses", "bar_id"):
                cursor.execute("DELETE FROM licenses WHERE bar_id = %s", (bar_id,))

            cursor.execute("DELETE FROM bar_transfer_requests WHERE bar_id = %s", (bar_id,))
            cursor.execute("DELETE FROM bar_update_requests WHERE bar_id = %s", (bar_id,))
            cursor.execute("DELETE FROM bar_ownership_history WHERE bar_id = %s", (bar_id,))
            cursor.execute("DELETE FROM sensors_per_bar WHERE bar_id = %s", (bar_id,))
            cursor.execute("DELETE FROM bars WHERE bar_id = %s", (bar_id,))

            if cursor.rowcount == 0:
                conn.rollback()
                return False

            cursor.execute(
                """
                UPDATE bar_delete_requests
                SET status = 'approved',
                    reviewed_at = NOW(),
                    reviewed_by = %s
                WHERE delete_id = %s
                """,
                (reviewed_by, delete_id),
            )

            cursor.execute(
                """
                SELECT 1
                FROM bar_ownership_history
                WHERE LOWER(email) = LOWER(%s)
                  AND is_owned = 1
                  AND end_date IS NULL
                LIMIT 1
                """,
                (owner_email,),
            )
            if not cursor.fetchone():
                cursor.execute(
                    """
                    UPDATE users
                    SET role = 'customer'
                    WHERE LOWER(email) = LOWER(%s)
                    """,
                    (owner_email,),
                )

            conn.commit()
            return True

        except Error as e:
            print(f"Database error while approving delete request: {e}")
            if conn:
                conn.rollback()
            return False

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def reject_delete_request(self, delete_id, reviewed_by):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor()
            self._ensure_sensor_request_tables(cursor)

            cursor.execute(
                """
                UPDATE bar_delete_requests dr
                SET dr.status = 'rejected',
                    dr.reviewed_at = NOW(),
                    dr.reviewed_by = %s
                WHERE dr.delete_id = %s
                  AND dr.status = 'pending'
                  AND dr.district_id IN (
                      SELECT cc.district_id
                      FROM members_per_council mpc
                      JOIN city_councils cc ON cc.council_id = mpc.council_id
                      WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                  )
                """,
                (reviewed_by, delete_id, reviewed_by),
            )

            conn.commit()
            return cursor.rowcount > 0

        except Error as e:
            print(f"Database error while rejecting delete request: {e}")
            return False

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def create_sensor_add_request(self, owner_email, sensors):
        conn = None
        cursor = None

        try:
            sensor_items, validation_error = self._normalize_sensor_items(sensors)
            if validation_error:
                return False, validation_error

            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            self._ensure_sensor_request_tables(cursor)

            cursor.execute(
                """
                SELECT bar_id
                FROM bar_ownership_history
                WHERE email = %s
                  AND is_owned = 1
                  AND end_date IS NULL
                ORDER BY start_date DESC
                LIMIT 1
                """,
                (owner_email,),
            )
            row = cursor.fetchone()

            if not row:
                return False, "No owned bar found"

            cursor.execute(
                """
                INSERT INTO sensor_add_requests
                (bar_id, owner_email, status, requested_at)
                VALUES (%s, %s, 'pending', NOW())
                """,
                (row["bar_id"], owner_email),
            )
            sensor_request_id = cursor.lastrowid

            for sensor in sensor_items:
                cursor.execute(
                    """
                    INSERT INTO sensor_add_request_items
                    (sensor_request_id, sensor_type, location)
                    VALUES (%s, %s, %s)
                    """,
                    (sensor_request_id, sensor["sensor_type"], sensor["location"]),
                )

            conn.commit()
            return True, "Sensor request sent to City Council"

        except Error as e:
            print(f"Database error while creating sensor request: {e}")
            if conn:
                conn.rollback()
            return False, "Failed to create sensor request"

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_pending_sensor_add_requests(self, council_email):
        if not council_email:
            return []

        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            self._ensure_sensor_request_tables(cursor)

            cursor.execute(
                """
                SELECT
                    sr.sensor_request_id,
                    sr.bar_id,
                    b.name AS bar_name,
                    sr.owner_email,
                    u.username AS owner_name,
                    sr.status,
                    sr.requested_at
                FROM sensor_add_requests sr
                JOIN bars b ON sr.bar_id = b.bar_id
                JOIN users u ON sr.owner_email = u.email
                WHERE sr.status = 'pending'
                  AND b.district_id IN (
                      SELECT cc.district_id
                      FROM members_per_council mpc
                      JOIN city_councils cc ON cc.council_id = mpc.council_id
                      WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                  )
                ORDER BY sr.requested_at DESC
                """,
                (council_email,),
            )
            requests = cursor.fetchall()
            if not requests:
                return []

            request_ids = [row["sensor_request_id"] for row in requests]
            placeholders = ", ".join(["%s"] * len(request_ids))
            cursor.execute(
                f"""
                SELECT sensor_request_id, sensor_type, location
                FROM sensor_add_request_items
                WHERE sensor_request_id IN ({placeholders})
                ORDER BY sensor_item_id
                """,
                tuple(request_ids),
            )
            sensors_by_request = {}
            for row in cursor.fetchall():
                sensors_by_request.setdefault(row["sensor_request_id"], []).append({
                    "sensor_type": row["sensor_type"],
                    "location": row["location"],
                })

            for request in requests:
                request["sensors"] = sensors_by_request.get(request["sensor_request_id"], [])

            return requests

        except Error as e:
            print(f"Database error while loading sensor requests: {e}")
            return []

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def approve_sensor_add_request(self, sensor_request_id, reviewed_by):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            self._ensure_sensor_request_tables(cursor)

            cursor.execute(
                """
                SELECT sr.sensor_request_id, sr.bar_id
                FROM sensor_add_requests sr
                JOIN bars b ON sr.bar_id = b.bar_id
                WHERE sr.sensor_request_id = %s
                  AND sr.status = 'pending'
                  AND b.district_id IN (
                      SELECT cc.district_id
                      FROM members_per_council mpc
                      JOIN city_councils cc ON cc.council_id = mpc.council_id
                      WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                  )
                """,
                (sensor_request_id, reviewed_by),
            )
            request_row = cursor.fetchone()

            if not request_row:
                return False

            cursor.execute(
                """
                SELECT sensor_type, location
                FROM sensor_add_request_items
                WHERE sensor_request_id = %s
                ORDER BY sensor_item_id
                """,
                (sensor_request_id,),
            )
            requested_sensors = cursor.fetchall()
            if not requested_sensors:
                return False

            self._insert_active_sensors(cursor, request_row["bar_id"], requested_sensors)

            cursor.execute(
                """
                UPDATE sensor_add_requests
                SET status = 'approved',
                    reviewed_at = NOW(),
                    reviewed_by = %s
                WHERE sensor_request_id = %s
                """,
                (reviewed_by, sensor_request_id),
            )

            conn.commit()
            return True

        except Error as e:
            print(f"Database error while approving sensor request: {e}")
            if conn:
                conn.rollback()
            return False

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def reject_sensor_add_request(self, sensor_request_id, reviewed_by):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor()
            self._ensure_sensor_request_tables(cursor)

            cursor.execute(
                """
                UPDATE sensor_add_requests sr
                JOIN bars b ON sr.bar_id = b.bar_id
                SET sr.status = 'rejected',
                    sr.reviewed_at = NOW(),
                    sr.reviewed_by = %s
                WHERE sr.sensor_request_id = %s
                  AND sr.status = 'pending'
                  AND b.district_id IN (
                      SELECT cc.district_id
                      FROM members_per_council mpc
                      JOIN city_councils cc ON cc.council_id = mpc.council_id
                      WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                  )
                """,
                (reviewed_by, sensor_request_id, reviewed_by),
            )

            conn.commit()
            return cursor.rowcount > 0

        except Error as e:
            print(f"Database error while rejecting sensor request: {e}")
            return False

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()