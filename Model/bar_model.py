from dataclasses import dataclass
from typing import Any

from mysql.connector import Error
from Model.db import Database


# ADC to AQI conversion table 
# Based on standard AQI breakpoints mapped to typical ADC sensor range 0-1023.
ADC_TO_AQI_TABLE = [
    (0,    0),    # ADC 0   → AQI 0   (Good)
    (100,  50),   # ADC 100 → AQI 50  (Good boundary)
    (200,  100),  # ADC 200 → AQI 100 (Moderate boundary)
    (350,  150),  # ADC 350 → AQI 150 (Unhealthy for sensitive)
    (500,  200),  # ADC 500 → AQI 200 (Unhealthy)
    (700,  300),  # ADC 700 → AQI 300 (Very Unhealthy)
    (1023, 500),  # ADC 1023→ AQI 500 (Hazardous)
]

AQI_CATEGORY_TABLE = [
    (50,  "Good",                   "#10b981"),
    (100, "Moderate",               "#fbbf24"),
    (150, "Unhealthy for Sensitive","#fb923c"),
    (200, "Unhealthy",              "#ef4444"),
    (300, "Very Unhealthy",         "#9b2c2c"),
    (500, "Hazardous",              "#6b21a8"),
]

# Operating hours: bars are considered open 18:00–03:00 (next day).
BAR_OPEN_HOURS = set(range(18, 24)) | {0, 1, 2, 3}

#Convert raw ADC reading to AQI via the breakpoint table.
def adc_to_aqi(adc_value) -> int:
    if adc_value is None:
        return 0
    v = int(adc_value)
    table = ADC_TO_AQI_TABLE
    if v <= table[0][0]:
        return table[0][1]
    if v >= table[-1][0]:
        return table[-1][1]
    for i in range(1, len(table)):
        x0, y0 = table[i - 1]
        x1, y1 = table[i]
        if x0 <= v <= x1:
            ratio = (v - x0) / (x1 - x0)
            return round(y0 + ratio * (y1 - y0))
    return 0


def aqi_category(aqi: int) -> tuple[str, str]:
    for threshold, label, colour in AQI_CATEGORY_TABLE:
        if aqi <= threshold:
            return label, colour
    return "Hazardous", "#6b21a8"


@dataclass
class Bar:
    id: Any
    name: str
    address: str
    district: str


class BarModel:
    def __init__(self):
        self.bars: list[Bar] = []
        self.last_error: str | None = None

    def _table_exists(self, cursor, table_name: str) -> bool:
        cursor.execute("SHOW TABLES LIKE %s", (table_name,))
        return cursor.fetchone() is not None

    def _column_exists(self, cursor, table_name: str, column_name: str) -> bool:
        cursor.execute(f"SHOW COLUMNS FROM {table_name} LIKE %s", (column_name,))
        return cursor.fetchone() is not None

    def load_bars(self) -> list[Bar]:
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            query = """
                SELECT b.bar_id, b.name, b.address, d.name AS district
                FROM bars b
                JOIN districts d ON b.district_id = d.district_id
                ORDER BY b.name
            """
            cursor.execute(query)
            rows = cursor.fetchall()

            bars: list[Bar] = []

            for row in rows:
                bar_id = row.get("bar_id")
                name = (row.get("name") or "").strip()
                address = (row.get("address") or "").strip()
                district = (row.get("district") or "").strip()

                if bar_id is None or not name:
                    continue

                bars.append(Bar(bar_id, name, address, district))

            self.bars = bars
            return bars

        except Error as e:
            print(f"Database error while loading bars: {e}")
            self.bars = []
            return self.bars

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_all_districts(self) -> list[str]:
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor()

            query = "SELECT name FROM districts ORDER BY name"
            cursor.execute(query)
            rows = cursor.fetchall()

            return [row[0] for row in rows if row and row[0]]

        except Error as e:
            print(f"Database error while loading districts: {e}")
            return []

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_district_id_by_name(self, district_name: str):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor()

            cursor.execute(
                "SELECT district_id FROM districts WHERE name = %s",
                (district_name,),
            )
            row = cursor.fetchone()
            return row[0] if row else None

        except Error as e:
            print(f"Database error while getting district_id: {e}")
            return None

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def create_bar_request(self, customer_email, bar_name, bar_address, license_type, district_id):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor()

            cursor.execute(
                """
                INSERT INTO bar_requests
                (customer_email, bar_name, bar_address, license_type, district_id, status)
                VALUES (%s, %s, %s, %s, %s, 'pending')
                """,
                (customer_email, bar_name, bar_address, license_type, district_id),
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

    def get_pending_bar_requests(self):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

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
                ORDER BY br.submitted_at DESC
                """
            )
            return cursor.fetchall()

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
                """,
                (reviewed_by, request_id),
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

            cursor.execute(
                """
                SELECT request_id, customer_email, bar_name, bar_address, district_id
                FROM bar_requests
                WHERE request_id = %s AND status = 'pending'
                """,
                (request_id,),
            )
            request_row = cursor.fetchone()

            if not request_row:
                return False

            cursor.execute(
                """
                SELECT COALESCE(MAX(CAST(SUBSTRING(bar_id, 4) AS UNSIGNED)), 0) AS max_bar_num
                FROM bars
                WHERE bar_id LIKE 'BAR%%'
                """
            )
            max_bar_num = (cursor.fetchone() or {}).get("max_bar_num", 0)
            next_bar_num = int(max_bar_num or 0) + 1
            new_bar_id = f"BAR{next_bar_num:02d}"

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
                    0,
                    0,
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
                SELECT email, role, approval_status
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

            if new_user["approval_status"] != "approved":
                return False, "Target user is not approved"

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

    def get_pending_transfer_requests(self):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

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
                ORDER BY tr.requested_at DESC
                """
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
                UPDATE bar_transfer_requests
                SET status = 'rejected',
                    reviewed_at = NOW(),
                    reviewed_by = %s
                WHERE transfer_id = %s
                  AND status = 'pending'
                """,
                (reviewed_by, transfer_id),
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

            cursor.execute(
                """
                SELECT transfer_id, bar_id, current_owner_email, new_owner_email
                FROM bar_transfer_requests
                WHERE transfer_id = %s
                  AND status = 'pending'
                """,
                (transfer_id,),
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

    def create_update_request(self, owner_email, new_name, new_address, new_capacity, reason):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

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

            if not new_name and not new_address and new_capacity in (None, ""):
                return False, "Please provide at least one field to update"

            capacity_value = None
            if new_capacity not in (None, ""):
                try:
                    capacity_value = int(new_capacity)
                except ValueError:
                    return False, "Capacity must be a number"

            cursor.execute(
                """
                INSERT INTO bar_update_requests
                (bar_id, owner_email, new_name, new_address, new_capacity, reason, status, requested_at)
                VALUES (%s, %s, %s, %s, %s, %s, 'pending', NOW())
                """,
                (
                    row["bar_id"],
                    owner_email,
                    new_name if new_name else None,
                    new_address if new_address else None,
                    capacity_value,
                    reason if reason else None,
                ),
            )

            conn.commit()
            return True, "Update request sent to City Council"

        except Error as e:
            print(f"Database error while creating update request: {e}")
            return False, "Failed to create update request"

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_pending_update_requests(self):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute(
                """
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
                FROM bar_update_requests ur
                JOIN bars b ON ur.bar_id = b.bar_id
                JOIN users u ON ur.owner_email = u.email
                WHERE ur.status = 'pending'
                ORDER BY ur.requested_at DESC
                """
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
                SELECT *
                FROM bar_update_requests
                WHERE update_id = %s
                  AND status = 'pending'
                """,
                (update_id,),
            )
            request_row = cursor.fetchone()

            if not request_row:
                return False

            cursor.execute(
                """
                UPDATE bars
                SET
                    name = COALESCE(%s, name),
                    address = COALESCE(%s, address),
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

            cursor.execute(
                """
                UPDATE bar_update_requests
                SET status = 'rejected',
                    reviewed_at = NOW(),
                    reviewed_by = %s
                WHERE update_id = %s
                  AND status = 'pending'
                """,
                (reviewed_by, update_id),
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

    def get_report_rows(self, district: str, days: int) -> list[dict]:
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            district_input = (district or "").strip()
            if not district_input:
                return []

            # Accept both "Downtown" and "Downtown District" style labels.
            district_key = district_input.lower().replace(" district", "").strip()
            cursor.execute(
                """
                SELECT district_id
                FROM districts
                WHERE REPLACE(LOWER(name), ' district', '') = %s
                LIMIT 1
                """,
                (district_key,),
            )
            district_row = cursor.fetchone()
            if not district_row:
                return []

            district_id = district_row["district_id"]

            base_query = """
                    SELECT
                        b.bar_id,
                        b.name AS bar_name,
                        d.name AS district,
                        dr.timestamp AS timestamp,
                        dr.occupancy AS occupancy_label,
                        (
                            SELECT aq.adc_value
                            FROM aqi_readings aq
                            JOIN sensors s_air
                                ON s_air.sensor_id = aq.sensor_id
                               AND s_air.bar_id = b.bar_id
                               AND s_air.sensor_type IN ('air quality', 'air_quality')
                               AND s_air.is_active = 1
                            WHERE aq.timestamp <= dr.timestamp
                            ORDER BY aq.timestamp DESC
                            LIMIT 1
                        ) AS air_quality
                    FROM bars b
                    JOIN districts d ON b.district_id = d.district_id
                    JOIN sensors s_dist
                        ON s_dist.bar_id = b.bar_id
                       AND s_dist.sensor_type = 'distance'
                       AND s_dist.is_active = 1
                    JOIN distance_readings dr
                        ON dr.sensor_id = s_dist.sensor_id
                    WHERE b.district_id = %s
            """

            if days == 0:
                query = base_query + " ORDER BY b.name, dr.timestamp"
                cursor.execute(query, (district_id,))
            else:
                # Anchor the rolling window to the newest reading available in DB.
                # This keeps "last 7 days" meaningful for seeded/static datasets.
                query = base_query + """
                      AND dr.timestamp >= DATE_SUB(
                          (
                              SELECT MAX(dr2.timestamp)
                              FROM distance_readings dr2
                              JOIN sensors s2
                                ON s2.sensor_id = dr2.sensor_id
                               AND s2.bar_id = b.bar_id
                               AND s2.sensor_type = 'distance'
                               AND s2.is_active = 1
                          ),
                          INTERVAL %s DAY
                      )
                    ORDER BY b.name, dr.timestamp
                """
                cursor.execute(query, (district_id, days))

            rows = cursor.fetchall()

            # --- operating-hours filter -----------------------------------
            # Discard readings from 04:00–17:59 (bars are closed).
            # This prevents early-morning "empty" readings from dragging
            # occupancy averages down and making busy bars look quiet.
            filtered = [
                r for r in rows
                if r.get("timestamp") is None
                or r["timestamp"].hour in BAR_OPEN_HOURS
            ]
            return filtered

        except Error as e:
            print(f"Database error while loading report rows: {e}")
            return []

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_all_sensors(self) -> list[str]:
        # ── LIVE DATA SECTION ─────────────────────────────────────────────────
        # Methods below (get_all_sensors, get_bar_sensor_data, get_bars_for_map,
        # get_active_alerts, get_police_*) always fetch the LATEST sensor row
        # via "ORDER BY timestamp DESC LIMIT 1".
        # They must NEVER be used to populate historical report pages.
        # ─────────────────────────────────────────────────────────────────────
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor()

            query = "SELECT sensor_id FROM sensors WHERE bar_id = 'BAR01'"
            cursor.execute(query)
            rows = cursor.fetchall()

            return [row[0] for row in rows if row and row[0]]

        except Error as e:
            print(f"Database error while loading sensors: {e}")
            return []

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_bar_by_owner(self, email: str) -> list[dict]:
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            query = """
                SELECT b.bar_id, b.name, b.address, b.capacity,
                       d.name AS district
                FROM bar_ownership_history boh
                JOIN bars b ON boh.bar_id = b.bar_id
                JOIN districts d ON b.district_id = d.district_id
                WHERE boh.email = %s AND boh.is_owned = 1
                ORDER BY boh.start_date DESC
            """
            cursor.execute(query, (email,))
            return cursor.fetchall()

        except Error as e:
            print(f"Database error while getting bars by owner: {e}")
            return []

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_bar_sensor_data(self, bar_id: str) -> dict:
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute("""
                SELECT lr.adc_value
                FROM ldr_readings lr
                JOIN sensors s ON lr.sensor_id = s.sensor_id
                WHERE s.bar_id = %s AND s.sensor_type = 'ldr'
                ORDER BY lr.timestamp DESC LIMIT 1
            """, (bar_id,))
            ldr_row = cursor.fetchone()

            cursor.execute("""
                SELECT aq.adc_value
                FROM aqi_readings aq
                JOIN sensors s ON aq.sensor_id = s.sensor_id
                WHERE s.bar_id = %s AND s.sensor_type IN ('air quality', 'air_quality')
                ORDER BY aq.timestamp DESC LIMIT 1
            """, (bar_id,))
            air_row = cursor.fetchone()

            cursor.execute("""
                SELECT dr.distance_cm, dr.occupancy
                FROM distance_readings dr
                JOIN sensors s ON dr.sensor_id = s.sensor_id
                WHERE s.bar_id = %s AND s.sensor_type = 'distance'
                ORDER BY dr.timestamp DESC LIMIT 1
            """, (bar_id,))
            dist_row = cursor.fetchone()

            # Fetch image_blob directly — no file path needed
            cursor.execute("""
                SELECT cr.image_blob
                FROM camera_readings cr
                JOIN sensors s ON cr.sensor_id = s.sensor_id
                WHERE s.bar_id = %s AND s.sensor_type = 'camera'
                ORDER BY cr.timestamp DESC LIMIT 1
            """, (bar_id,))
            cam_row = cursor.fetchone()

            occupancy_map = {
                "empty": 0.10,
                "quiet": 0.30,
                "moderate": 0.55,
                "busy": 0.75,
                "packed": 0.95,
            }
            occupancy = (dist_row.get("occupancy") if dist_row else None) or "empty"
            pct = occupancy_map.get(occupancy, 0)

            cursor.execute("SELECT capacity FROM bars WHERE bar_id = %s", (bar_id,))
            cap_row = cursor.fetchone()
            capacity = (cap_row.get("capacity") if cap_row else None) or 160
            people_count = int(pct * capacity)

            return {
                "lux_value": ldr_row.get("adc_value") if ldr_row else 1000,
                "aqi_raw":   air_row.get("adc_value") if air_row else 50,
                "aqi_value": adc_to_aqi(air_row.get("adc_value") if air_row else 50),
                "distance_cm": float(dist_row.get("distance_cm")) if dist_row else 100.0,
                "occupancy": occupancy,
                "occupancy_pct": round(pct * 100),
                "people_count": people_count,
                "capacity": capacity,
                "image_blob": cam_row.get("image_blob") if cam_row else None,
            }

        except Error as e:
            print(f"Database error while loading sensor data: {e}")
            return {
                "lux_value": 1000,
                "aqi_value": 50,
                "distance_cm": 100.0,
                "occupancy": "empty",
                "people_count": 0,
                "image_blob": None,
            }

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_active_alerts(self) -> list[dict]:
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            query = """
                SELECT b.name AS bar_name,
                       d.name AS district,
                       (SELECT dr.occupancy
                        FROM distance_readings dr
                        JOIN sensors s1 ON dr.sensor_id = s1.sensor_id
                        WHERE s1.bar_id = b.bar_id
                          AND s1.sensor_type = 'distance'
                        ORDER BY dr.timestamp DESC
                        LIMIT 1) AS occupancy,
                       (SELECT aq.adc_value
                        FROM aqi_readings aq
                        JOIN sensors s2 ON aq.sensor_id = s2.sensor_id
                        WHERE s2.bar_id = b.bar_id
                          AND s2.sensor_type IN ('air quality', 'air_quality')
                        ORDER BY aq.timestamp DESC
                        LIMIT 1) AS air_value
                FROM bars b
                JOIN districts d ON b.district_id = d.district_id
                ORDER BY b.name
            """
            cursor.execute(query)
            rows = cursor.fetchall()

            alerts = []
            for row in rows:
                bar_name = (row.get("bar_name") or "").strip()
                district = (row.get("district") or "").strip()
                occupancy = row.get("occupancy")
                air_value = row.get("air_value")

                if occupancy in ("busy", "packed"):
                    alerts.append({
                        "message": f"High crowd level detected at {bar_name}",
                        "source": district
                    })

                if air_value is not None and air_value > 100:
                    alerts.append({
                        "message": f"Poor air quality detected at {bar_name}",
                        "source": district
                    })

            return alerts

        except Error as e:
            print(f"Database error while loading active alerts: {e}")
            return []

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_bars_for_map(self) -> list[dict]:
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            query = """
                SELECT b.bar_id, b.name, b.capacity, b.map_x, b.map_y,
                       d.name AS district,
                       (SELECT dr.occupancy
                        FROM distance_readings dr
                        JOIN sensors s ON dr.sensor_id = s.sensor_id
                        WHERE s.bar_id = b.bar_id AND s.sensor_type = 'distance'
                        ORDER BY dr.timestamp DESC LIMIT 1) AS occupancy
                FROM bars b
                JOIN districts d ON b.district_id = d.district_id
                ORDER BY b.bar_id
            """
            cursor.execute(query)
            rows = cursor.fetchall()

            occupancy_map = {
                "empty": 0.10,
                "quiet": 0.30,
                "moderate": 0.55,
                "busy": 0.75,
                "packed": 0.95,
            }

            result = []
            for row in rows:
                occupancy = row.get("occupancy") or "empty"
                pct = occupancy_map.get(occupancy, 0)
                capacity = row.get("capacity") or 160
                people_count = int(pct * capacity)

                result.append({
                    "bar_id": row["bar_id"],
                    "name": row["name"],
                    "capacity": capacity,
                    "people_count": people_count,
                    "occupancy_pct": round(pct * 100),
                    "occupancy": occupancy,
                    "map_x": row.get("map_x") or 0,
                    "map_y": row.get("map_y") or 0,
                    "district": row.get("district") or "",
                })
            return result

        except Error as e:
            print(f"Database error while loading map bars: {e}")
            return []

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_police_stats(self) -> dict:
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute("""
                SELECT COUNT(*) AS total_cameras
                FROM sensors
                WHERE sensor_type = 'camera' AND is_active = 1
            """)
            camera_row = cursor.fetchone()

            cursor.execute("""
                SELECT COUNT(*) AS crowd_alerts
                FROM (
                    SELECT b.bar_id,
                           (SELECT dr.occupancy
                            FROM distance_readings dr
                            JOIN sensors s ON dr.sensor_id = s.sensor_id
                            WHERE s.bar_id = b.bar_id AND s.sensor_type = 'distance'
                            ORDER BY dr.timestamp DESC LIMIT 1) AS occupancy
                    FROM bars b
                ) latest_distance
                WHERE occupancy IN ('busy', 'packed')
            """)
            crowd_row = cursor.fetchone()

            cursor.execute("""
                SELECT COUNT(*) AS air_alerts
                FROM (
                    SELECT b.bar_id,
                           (SELECT aq.adc_value
                            FROM aqi_readings aq
                            JOIN sensors s ON aq.sensor_id = s.sensor_id
                            WHERE s.bar_id = b.bar_id
                              AND s.sensor_type IN ('air quality', 'air_quality')
                            ORDER BY aq.timestamp DESC
                            LIMIT 1) AS air_value
                    FROM bars b
                ) latest_air
                WHERE air_value > 100
            """)
            air_row = cursor.fetchone()

            active_cameras = camera_row.get("total_cameras", 0) if camera_row else 0
            crowd_alerts = crowd_row.get("crowd_alerts", 0) if crowd_row else 0
            air_alerts = air_row.get("air_alerts", 0) if air_row else 0

            return {
                "active_cameras": active_cameras,
                "open_alerts": crowd_alerts + air_alerts,
                "units_nearby": 0,
                "reports_today": 0
            }

        except Error as e:
            print(f"Database error while loading police stats: {e}")
            return {
                "active_cameras": 0,
                "open_alerts": 0,
                "units_nearby": 0,
                "reports_today": 0
            }

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_police_cameras(self) -> list[dict]:
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            query = """
                SELECT s.sensor_id,
                       b.bar_id,
                       b.name AS bar_name,
                       d.name AS district,
                       s.location,
                       s.is_active
                FROM sensors s
                JOIN bars b ON s.bar_id = b.bar_id
                JOIN districts d ON b.district_id = d.district_id
                WHERE s.sensor_type = 'camera'
                ORDER BY b.name
            """
            cursor.execute(query)
            rows = cursor.fetchall()

            cameras = []
            for row in rows:
                sensor_id = row.get("sensor_id")
                bar_name = (row.get("bar_name") or "").strip()
                district = (row.get("district") or "").strip()
                location = (row.get("location") or "").strip()
                is_active = row.get("is_active")

                cameras.append({
                    "sensor_id": sensor_id,
                    "name": f"Camera {sensor_id}",
                    "location": f"{bar_name} • {district} • {location}",
                    "status": "Live" if is_active else "Offline"
                })

            return cameras

        except Error as e:
            print(f"Database error while loading police cameras: {e}")
            return []

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()
