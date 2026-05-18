from dataclasses import dataclass
from typing import Any
from Model.db import Database

Error = Exception


# ADC to AQI conversion table.
# Based on standard AQI breakpoints mapped to a 12-bit ADC sensor range 0-4095.
ADC_TO_AQI_TABLE = [
    (0,    0),    # ADC 0    -> AQI 0   (Good)
    (2200, 50),   # ADC 0-2200 -> Good
    (3000, 100),  # ADC 2201-3000 -> Moderate
    (4095, 500),  # ADC 4095 -> AQI 500 (Hazardous)
]

AQI_CATEGORY_TABLE = [
    (50,  "Good",                    "#10b981"),
    (100, "Moderate",                "#fbbf24"),
    (150, "Unhealthy for Sensitive", "#fb923c"),
    (200, "Unhealthy",               "#ef4444"),
    (300, "Very Unhealthy",          "#9b2c2c"),
    (500, "Hazardous",               "#6b21a8"),
]

# Operating hours: bars are considered open 18:00–03:00 (next day).
BAR_OPEN_HOURS = set(range(18, 24)) | {0, 1, 2, 3}


def adc_to_aqi(adc_value) -> int:
    """Convert raw ADC reading to AQI via the breakpoint table."""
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
            bars = [Bar(row["bar_id"], row["name"], row["address"], row["district"]) for row in rows]
            self.bars = bars
            return bars
        except Error as e:
            print(f"Database error while loading bars: {e}")
            return []
        finally:
            self._close(conn, cursor)

    def get_all_districts(self) -> list[str]:
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM districts ORDER BY name")
            return [row[0] for row in cursor.fetchall()]
        except Error as e:
            print(f"Error: {e}")
            return []
        finally:
            self._close(conn, cursor)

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
            self._close(conn, cursor)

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
            self._close(conn, cursor)

    def get_bar_sensor_data(self, bar_id: Any) -> dict:
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute(
                "SELECT capacity FROM bars WHERE bar_id = %s",
                (bar_id,),
            )
            bar_row = cursor.fetchone()
            capacity = (bar_row or {}).get("capacity") or 100

            cursor.execute("""
                SELECT lr.adc_value
                FROM ldr_readings lr
                JOIN sensors s ON lr.sensor_id = s.sensor_id
                WHERE s.sensor_type = 'ldr'
                  AND s.bar_id = %s
                  AND s.is_active = 1
                  AND (s.device_uid IS NOT NULL OR s.stream_url IS NOT NULL)
                ORDER BY lr.timestamp DESC LIMIT 1
            """, (bar_id,))
            ldr_row = cursor.fetchone()

            cursor.execute("""
                SELECT aq.adc_value
                FROM aqi_readings aq
                JOIN sensors s ON aq.sensor_id = s.sensor_id
                WHERE s.sensor_type IN ('air quality', 'air_quality')
                  AND s.bar_id = %s
                  AND s.is_active = 1
                  AND (s.device_uid IS NOT NULL OR s.stream_url IS NOT NULL)
                ORDER BY aq.timestamp DESC LIMIT 1
            """, (bar_id,))
            air_row = cursor.fetchone()

            cursor.execute("""
                SELECT dr.distance_cm, dr.occupancy FROM distance_readings dr
                JOIN sensors s ON dr.sensor_id = s.sensor_id
                WHERE s.sensor_type = 'distance'
                  AND s.bar_id = %s
                  AND s.is_active = 1
                  AND (s.device_uid IS NOT NULL OR s.stream_url IS NOT NULL)
                ORDER BY dr.timestamp DESC LIMIT 1
            """, (bar_id,))
            dist_row = cursor.fetchone()

            cursor.execute("""
                SELECT cr.image_blob, s.stream_url
                FROM sensors s
                LEFT JOIN camera_readings cr ON cr.sensor_id = s.sensor_id
                WHERE s.sensor_type = 'camera'
                  AND s.bar_id = %s
                  AND s.is_active = 1
                  AND (s.device_uid IS NOT NULL OR s.stream_url IS NOT NULL)
                ORDER BY
                    CASE
                        WHEN s.stream_url IS NOT NULL AND s.stream_url <> '' THEN 0
                        ELSE 1
                    END,
                    cr.timestamp DESC
                LIMIT 1
            """, (bar_id,))
            cam_row = cursor.fetchone()

            # Calculations
            has_sensors = any([ldr_row, air_row, dist_row, cam_row])
            occupancy = (dist_row.get("occupancy") if dist_row else "empty")
            occupancy_map = {"empty": 0.1, "quiet": 0.3, "moderate": 0.5, "busy": 0.70, "packed": 0.90}
            pct = occupancy_map.get(occupancy, 0.1) if dist_row else 0
            people_count = int(pct * capacity)
            aqi_raw = air_row.get("adc_value") if air_row else 50

            return {
                "ldr_raw":       ldr_row.get("adc_value") if ldr_row else 1000,
                "lux_value":     ldr_row.get("adc_value") if ldr_row else 1000,
                "aqi_raw":       aqi_raw,
                "aqi_value":     adc_to_aqi(aqi_raw),
                "distance_cm":   float(dist_row.get("distance_cm")) if dist_row else 100.0,
                "occupancy":     occupancy,
                "occupancy_pct": round(pct * 100),
                "people_count":  people_count if dist_row else 0,
                "capacity":      capacity,
                "image_blob":    cam_row.get("image_blob") if cam_row else None,
                "camera_stream_url": cam_row.get("stream_url") if cam_row else "",
                "has_sensors":   has_sensors,
            }
        except Error as e:
            print(f"Database error while loading sensor data: {e}")
            return {
                "ldr_raw":      1000,
                "lux_value":    1000,
                "aqi_raw":      50,
                "aqi_value":    50,
                "distance_cm":  100.0,
                "occupancy":    "empty",
                "people_count": 0,
                "image_blob":   None,
                "camera_stream_url": "",
            }
        finally:
            self._close(conn, cursor)

    def get_bars_for_map(self) -> list[dict]:
        """Get all bars with map data: basic info + latest sensor readings + occupancy."""
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            query = """
                SELECT
                    b.bar_id, b.name, b.address, d.name AS district,
                    b.capacity, b.map_x, b.map_y,
                    (
                        SELECT dr.occupancy
                        FROM distance_readings dr
                        JOIN sensors s ON s.sensor_id = dr.sensor_id
                        WHERE s.bar_id = b.bar_id
                          AND s.sensor_type = 'distance'
                          AND s.is_active = 1
                          AND (s.device_uid IS NOT NULL OR s.stream_url IS NOT NULL)
                        ORDER BY dr.timestamp DESC
                        LIMIT 1
                    ) AS occupancy
                FROM bars b
                JOIN districts d ON b.district_id = d.district_id
                ORDER BY b.name
            """
            cursor.execute(query)
            rows = cursor.fetchall()

            result = []
            occupancy_map = {"empty": 0.1, "quiet": 0.3, "moderate": 0.5, "busy": 0.70, "packed": 0.90}

            for row in rows:
                has_distance = row.get("occupancy") is not None
                occupancy = row.get("occupancy") or "empty"
                capacity = row.get("capacity") or 100
                pct = occupancy_map.get(occupancy, 0) if has_distance else 0
                occupancy_pct = round(pct * 100)
                people_count = int(pct * capacity)

                result.append({
                    "bar_id":        row["bar_id"],
                    "name":          row["name"],
                    "address":       row["address"],
                    "district":      row["district"],
                    "capacity":      capacity,
                    "occupancy":     occupancy,
                    "occupancy_pct": occupancy_pct,
                    "people_count":  people_count,
                    "map_x":         row.get("map_x") or 0.5,
                    "map_y":         row.get("map_y") or 0.5,
                })
            return result
        except Error as e:
            print(f"Error loading bars for map: {e}")
            return []
        finally:
            self._close(conn, cursor)

    def get_bar_by_owner(self, email: str) -> list[dict]:
        """Get bars owned by a specific user (by email)."""
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            query = """
                    SELECT b.bar_id, b.name, b.address, d.name AS district,
                        b.capacity, b.map_x, b.map_y
                    FROM bars b
                    JOIN districts d ON b.district_id = d.district_id
                    JOIN bar_ownership_history boh ON boh.bar_id = b.bar_id
                    WHERE boh.email = %s AND boh.is_owned = 1
                    ORDER BY b.name
                """
            cursor.execute(query, (email,))
            return cursor.fetchall()
        except Error as e:
            print(f"Error retrieving bars for owner: {e}")
            return []
        finally:
            self._close(conn, cursor)

    def get_sensors_by_bar(self, bar_id: int) -> list[dict]:
        """Get active sensors for a specific bar."""
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT sensor_id, sensor_type, location
                FROM sensors
                WHERE bar_id = %s AND is_active = 1
                ORDER BY sensor_type, location
                """,
                (bar_id,),
            )
            return cursor.fetchall()
        except Error as e:
            print(f"Error retrieving sensors for bar: {e}")
            return []
        finally:
            self._close(conn, cursor)

    def get_all_sensors(self) -> list[dict]:
        """Get all active sensors in the system."""
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            query = """
                SELECT s.sensor_id, s.bar_id, s.sensor_type, s.is_active,
                       b.name AS bar_name
                FROM sensors s
                JOIN bars b ON s.bar_id = b.bar_id
                ORDER BY b.name, s.sensor_type
            """
            cursor.execute(query)
            return cursor.fetchall()
        except Error as e:
            print(f"Error retrieving sensors: {e}")
            return []
        finally:
            self._close(conn, cursor)

    def get_police_cameras(self) -> list[dict]:
        """Get all active camera sensors for police monitoring."""
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            query = """
                SELECT s.sensor_id, s.bar_id, b.name AS bar_name, d.name AS district,
                       b.address, s.is_active
                FROM sensors s
                JOIN bars b ON s.bar_id = b.bar_id
                JOIN districts d ON b.district_id = d.district_id
                WHERE s.sensor_type = 'camera' AND s.is_active = 1
                ORDER BY d.name, b.name
            """
            cursor.execute(query)
            return cursor.fetchall()
        except Error as e:
            print(f"Error retrieving police cameras: {e}")
            return []
        finally:
            self._close(conn, cursor)

    def get_active_alerts(self) -> list[dict]:
        """Get active crowdedness alerts (busy/packed venues)."""
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            query = """
                SELECT b.bar_id, b.name, d.name AS district,
                       dr.occupancy, dr.timestamp,
                       (CASE
                           WHEN dr.occupancy = 'empty'    THEN 10
                           WHEN dr.occupancy = 'quiet'    THEN 30
                           WHEN dr.occupancy = 'moderate' THEN 55
                           WHEN dr.occupancy = 'busy'     THEN 75
                           WHEN dr.occupancy = 'packed'   THEN 95
                           ELSE 0
                       END) AS occupancy_pct
                FROM bars b
                JOIN districts d ON b.district_id = d.district_id
                JOIN sensors s ON s.bar_id = b.bar_id AND s.sensor_type = 'distance'
                JOIN (
                    SELECT sensor_id, occupancy, timestamp
                    FROM distance_readings
                    WHERE (sensor_id, timestamp) IN (
                        SELECT sensor_id, MAX(timestamp)
                        FROM distance_readings
                        GROUP BY sensor_id
                    )
                ) dr ON dr.sensor_id = s.sensor_id
                WHERE dr.occupancy IN ('busy', 'packed')
                ORDER BY d.name, b.name
            """
            cursor.execute(query)
            return cursor.fetchall()
        except Error as e:
            print(f"Error retrieving active alerts: {e}")
            return []
        finally:
            self._close(conn, cursor)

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
            crowd_alerts   = crowd_row.get("crowd_alerts", 0)   if crowd_row   else 0
            air_alerts     = air_row.get("air_alerts", 0)        if air_row     else 0

            return {
                "active_cameras": active_cameras,
                "open_alerts":    crowd_alerts + air_alerts,
                "units_nearby":   0,
                "reports_today":  0,
            }
        except Error as e:
            print(f"Error: {e}")
            return {}
        finally:
            self._close(conn, cursor)

    def get_districts_detailed(self) -> list[dict]:
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("""
                SELECT d.district_id, d.name,
                       d.min_x, d.max_x, d.min_y, d.max_y,
                       COUNT(b.bar_id) AS bar_count
                FROM districts d
                LEFT JOIN bars b ON b.district_id = d.district_id
                GROUP BY d.district_id, d.name, d.min_x, d.max_x, d.min_y, d.max_y
                ORDER BY d.name
            """)
            return cursor.fetchall()
        except Error as e:
            print(f"Error loading districts: {e}")
            return []
        finally:
            self._close(conn, cursor)

    def create_district(self, name: str, min_x: int, max_x: int, min_y: int, max_y: int) -> dict:
        # Returns {'ok': True} or {'ok': False, 'error': str}.
        conn = None
        cursor = None
        name = (name or "").strip()
        if not name:
            return {"ok": False, "error": "District name is required."}
        if len(name) > 50:
            return {"ok": False, "error": "Name must be 50 characters or fewer."}
        if not (0 <= min_x < max_x and 0 <= min_y < max_y):
            return {"ok": False, "error": "Coordinates must be ≥ 0 and min < max."}
        if (max_x - min_x) < 5 or (max_y - min_y) < 5:
            return {"ok": False, "error": "District must be at least 5 units wide and tall."}
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT 1 FROM districts WHERE LOWER(name) = LOWER(%s)", (name,))
            if cursor.fetchone():
                return {"ok": False, "error": f"A district named '{name}' already exists."}
            cursor.execute("""
                SELECT name FROM districts
                WHERE min_x < %s AND max_x > %s AND min_y < %s AND max_y > %s
            """, (max_x, min_x, max_y, min_y))
            overlap = cursor.fetchone()
            if overlap:
                return {"ok": False, "error": f"Bounds overlap with district '{overlap['name']}'."}
            cursor.execute("SELECT COALESCE(MAX(district_id), 0) + 1 AS next_id FROM districts")
            next_id = cursor.fetchone()["next_id"]
            cursor.execute(
                "INSERT INTO districts (district_id, name, min_x, max_x, min_y, max_y) VALUES (%s, %s, %s, %s, %s, %s)",
                (next_id, name, min_x, max_x, min_y, max_y),
            )
            conn.commit()
            return {"ok": True}
        except Error as e:
            return {"ok": False, "error": str(e)}
        finally:
            self._close(conn, cursor)

    def get_all_bars_for_council(self) -> list[dict]:
        """Return all bars with license and owner info for council management."""
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("""
                SELECT
                    b.bar_id,
                    b.name,
                    b.address,
                    b.capacity,
                    b.approval_status,
                    d.name AS district,
                    boh.license_id,
                    br.license_type,
                    u.username AS owner_name,
                    u.email AS owner_email
                FROM bars b
                JOIN districts d ON b.district_id = d.district_id
                LEFT JOIN bar_ownership_history boh
                    ON boh.bar_id = b.bar_id AND boh.is_owned = 1 AND boh.end_date IS NULL
                LEFT JOIN bar_requests br
                    ON br.request_id = boh.license_id
                LEFT JOIN users u ON u.email = boh.email
                ORDER BY d.name, b.name
            """)
            return cursor.fetchall()
        except Error as e:
            print(f"Error loading bars for council: {e}")
            return []
        finally:
            self._close(conn, cursor)

    def council_revoke_license(self, bar_id: int, reviewed_by: str) -> dict:
        """Revoke a bar's license by clearing its license_id and marking bar unapproved."""
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT bar_id, name FROM bars WHERE bar_id = %s", (bar_id,))
            bar = cursor.fetchone()
            if not bar:
                return {"ok": False, "error": "Bar not found."}
            # Clear license_id from ownership history
            cursor.execute(
                "UPDATE bar_ownership_history SET license_id = NULL WHERE bar_id = %s",
                (bar_id,),
            )
            # Mark bar as no longer approved
            cursor.execute(
                "UPDATE bars SET approval_status = 'revoked' WHERE bar_id = %s",
                (bar_id,),
            )
            conn.commit()
            return {"ok": True}
        except Error as e:
            if conn:
                conn.rollback()
            return {"ok": False, "error": str(e)}
        finally:
            self._close(conn, cursor)

    def council_delete_bar(self, bar_id: int, reviewed_by: str) -> dict:
        """Directly delete a bar and all related data (council power action)."""
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT bar_id FROM bars WHERE bar_id = %s", (bar_id,))
            if not cursor.fetchone():
                return {"ok": False, "error": "Bar not found."}

            # Collect sensor IDs
            cursor.execute("SELECT sensor_id FROM sensors WHERE bar_id = %s", (bar_id,))
            sensor_ids = [r["sensor_id"] for r in cursor.fetchall()]

            if sensor_ids:
                placeholders = ", ".join(["%s"] * len(sensor_ids))
                for tbl in ("aqi_readings", "camera_readings", "distance_readings", "ldr_readings"):
                    cursor.execute(f"DELETE FROM {tbl} WHERE sensor_id IN ({placeholders})", tuple(sensor_ids))

            # Collect sensor_add_request IDs
            cursor.execute("SELECT sensor_request_id FROM sensor_add_requests WHERE bar_id = %s", (bar_id,))
            sr_ids = [r["sensor_request_id"] for r in cursor.fetchall()]
            if sr_ids:
                ph = ", ".join(["%s"] * len(sr_ids))
                cursor.execute(f"DELETE FROM sensor_add_request_items WHERE sensor_request_id IN ({ph})", tuple(sr_ids))

            cursor.execute("DELETE FROM sensor_add_requests WHERE bar_id = %s", (bar_id,))

            # Optional junction tables
            for tbl in ("sensors_per_bar", "users_access_bar", "bars_in_district"):
                cursor.execute(f"SHOW TABLES LIKE '{tbl}'")
                if cursor.fetchone():
                    cursor.execute(f"DELETE FROM {tbl} WHERE bar_id = %s", (bar_id,))

            cursor.execute("DELETE FROM sensors WHERE bar_id = %s", (bar_id,))
            cursor.execute("DELETE FROM bar_transfer_requests WHERE bar_id = %s", (bar_id,))
            cursor.execute("DELETE FROM bar_update_requests WHERE bar_id = %s", (bar_id,))

            # Get owner before deleting history
            cursor.execute(
                "SELECT email FROM bar_ownership_history WHERE bar_id = %s AND is_owned = 1 AND end_date IS NULL LIMIT 1",
                (bar_id,),
            )
            owner_row = cursor.fetchone()
            owner_email = owner_row["email"] if owner_row else None

            cursor.execute("DELETE FROM bar_ownership_history WHERE bar_id = %s", (bar_id,))
            cursor.execute("DELETE FROM bar_delete_requests WHERE bar_id = %s", (bar_id,))
            cursor.execute("DELETE FROM bars WHERE bar_id = %s", (bar_id,))

            # Demote owner to customer if they have no remaining bars
            if owner_email:
                cursor.execute(
                    "SELECT 1 FROM bar_ownership_history WHERE email = %s AND is_owned = 1 AND end_date IS NULL LIMIT 1",
                    (owner_email,),
                )
                if not cursor.fetchone():
                    cursor.execute("UPDATE users SET role = 'customer' WHERE email = %s", (owner_email,))

            conn.commit()
            return {"ok": True}
        except Error as e:
            if conn:
                conn.rollback()
            return {"ok": False, "error": str(e)}
        finally:
            self._close(conn, cursor)

    def _close(self, conn, cursor):
        if cursor: cursor.close()
        if conn:   conn.close()
