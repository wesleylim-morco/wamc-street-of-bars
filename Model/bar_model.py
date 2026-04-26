from dataclasses import dataclass
from typing import Any
from mysql.connector import Error
from Model.db import Database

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

    def get_report_rows(self, district: str, days: int) -> list[dict]:
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            
            # Refactored to join with aqi_readings instead of adc_readings
            query = """
                SELECT b.bar_id, b.name AS bar_name, d.name AS district, 
                       dr.timestamp, dr.occupancy AS occupancy_label, aq.adc_value AS air_quality
                FROM bars b
                JOIN districts d ON b.district_id = d.district_id
                JOIN sensors s_dist ON s_dist.bar_id = b.bar_id AND s_dist.sensor_type = 'distance'
                JOIN distance_readings dr ON dr.sensor_id = s_dist.sensor_id
                LEFT JOIN sensors s_air ON s_air.bar_id = b.bar_id AND s_air.sensor_type = 'air quality'
                LEFT JOIN aqi_readings aq ON aq.sensor_id = s_air.sensor_id AND aq.timestamp = dr.timestamp
                WHERE d.name = %s
            """
            params = [district]
            if days > 0:
                query += " AND dr.timestamp >= NOW() - INTERVAL %s DAY"
                params.append(days)
            
            query += " ORDER BY b.name, dr.timestamp"
            cursor.execute(query, tuple(params))
            return cursor.fetchall()
        except Error as e:
            print(f"Error: {e}")
            return []
        finally:
            self._close(conn, cursor)

    def get_bar_sensor_data(self, bar_id: Any) -> dict:
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            # 1. LDR (Light) Reading
            cursor.execute("""
                SELECT lr.adc_value FROM ldr_readings lr
                JOIN sensors s ON lr.sensor_id = s.sensor_id
                WHERE s.bar_id = %s AND s.sensor_type = 'ldr'
                ORDER BY lr.timestamp DESC LIMIT 1
            """, (bar_id,))
            ldr_row = cursor.fetchone()

            # 2. AQI (Air) Reading
            cursor.execute("""
                SELECT aq.adc_value FROM aqi_readings aq
                JOIN sensors s ON aq.sensor_id = s.sensor_id
                WHERE s.bar_id = %s AND s.sensor_type = 'air quality'
                ORDER BY aq.timestamp DESC LIMIT 1
            """, (bar_id,))
            air_row = cursor.fetchone()

            # 3. Distance/Occupancy Reading
            cursor.execute("""
                SELECT dr.distance_cm, dr.occupancy FROM distance_readings dr
                JOIN sensors s ON dr.sensor_id = s.sensor_id
                WHERE s.bar_id = %s AND s.sensor_type = 'distance'
                ORDER BY dr.timestamp DESC LIMIT 1
            """, (bar_id,))
            dist_row = cursor.fetchone()

            # 4. Camera Reading
            cursor.execute("""
                SELECT cr.image_ref FROM camera_readings cr
                JOIN sensors s ON cr.sensor_id = s.sensor_id
                WHERE s.bar_id = %s AND s.sensor_type = 'camera'
                ORDER BY cr.timestamp DESC LIMIT 1
            """, (bar_id,))
            cam_row = cursor.fetchone()

            # Calculations
            occupancy = (dist_row.get("occupancy") if dist_row else "empty")
            occupancy_map = {"empty": 0.1, "quiet": 0.3, "moderate": 0.5, "busy": 0.75, "packed": 0.95}
            
            cursor.execute("SELECT capacity FROM bars WHERE bar_id = %s", (bar_id,))
            cap_res = cursor.fetchone()
            capacity = cap_res["capacity"] if cap_res else 100

            return {
                "lux_value": ldr_row["adc_value"] if ldr_row else 1000,
                "aqi_value": air_row["adc_value"] if air_row else 50,
                "distance_cm": float(dist_row["distance_cm"]) if dist_row else 100.0,
                "occupancy": occupancy,
                "people_count": int(occupancy_map.get(occupancy, 0) * capacity),
                "image_ref": cam_row["image_ref"] if cam_row else None,
            }
        except Error as e:
            print(f"Error: {e}")
            return {"occupancy": "empty", "people_count": 0}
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
                    dr.occupancy, 
                    (SELECT COALESCE(
                        CASE 
                            WHEN dr.occupancy = 'empty' THEN 10
                            WHEN dr.occupancy = 'quiet' THEN 30
                            WHEN dr.occupancy = 'moderate' THEN 55
                            WHEN dr.occupancy = 'busy' THEN 75
                            WHEN dr.occupancy = 'packed' THEN 95
                            ELSE 0
                        END, 0)
                    ) AS occupancy_pct
                FROM bars b
                JOIN districts d ON b.district_id = d.district_id
                LEFT JOIN sensors s ON s.bar_id = b.bar_id AND s.sensor_type = 'distance'
                LEFT JOIN (
                    SELECT sensor_id, occupancy 
                    FROM distance_readings 
                    WHERE (sensor_id, timestamp) IN (
                        SELECT sensor_id, MAX(timestamp) 
                        FROM distance_readings 
                        GROUP BY sensor_id
                    )
                ) dr ON dr.sensor_id = s.sensor_id
                ORDER BY b.name
            """
            cursor.execute(query)
            rows = cursor.fetchall()
            
            result = []
            occupancy_map = {"empty": 0.1, "quiet": 0.3, "moderate": 0.5, "busy": 0.75, "packed": 0.95}
            
            for row in rows:
                occupancy = row.get("occupancy") or "empty"
                capacity = row.get("capacity") or 100
                occupancy_pct = row.get("occupancy_pct") or 10
                people_count = int(occupancy_map.get(occupancy, 0) * capacity)
                
                result.append({
                    "bar_id": row["bar_id"],
                    "name": row["name"],
                    "address": row["address"],
                    "district": row["district"],
                    "capacity": capacity,
                    "occupancy": occupancy,
                    "occupancy_pct": occupancy_pct,
                    "people_count": people_count,
                    "map_x": row.get("map_x") or 0.5,
                    "map_y": row.get("map_y") or 0.5,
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
                JOIN users u ON b.owner_id = u.user_id
                WHERE u.email = %s
                ORDER BY b.name
            """
            cursor.execute(query, (email,))
            return cursor.fetchall()
        except Error as e:
            print(f"Error retrieving bars for owner: {e}")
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
                           WHEN dr.occupancy = 'empty' THEN 10
                           WHEN dr.occupancy = 'quiet' THEN 30
                           WHEN dr.occupancy = 'moderate' THEN 55
                           WHEN dr.occupancy = 'busy' THEN 75
                           WHEN dr.occupancy = 'packed' THEN 95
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

            # Count Active Cameras
            cursor.execute("SELECT COUNT(*) as count FROM sensors WHERE sensor_type='camera' AND is_active=1")
            cameras = cursor.fetchone()["count"]

            # Count Crowd Alerts (using subquery logic from your SQL)
            cursor.execute("""
                SELECT COUNT(*) as count FROM (
                    SELECT (SELECT occupancy FROM distance_readings dr 
                            WHERE dr.sensor_id = s.sensor_id ORDER BY timestamp DESC LIMIT 1) as latest_occ
                    FROM sensors s WHERE sensor_type = 'distance'
                ) t WHERE latest_occ IN ('busy', 'packed')
            """)
            crowds = cursor.fetchone()["count"]

            return {
                "active_cameras": cameras,
                "open_alerts": crowds,
                "units_nearby": 0,
                "reports_today": 0
            }
        except Error as e:
            print(f"Error: {e}")
            return {}
        finally:
            self._close(conn, cursor)

    def _close(self, conn, cursor):
        if cursor: cursor.close()
        if conn: conn.close()