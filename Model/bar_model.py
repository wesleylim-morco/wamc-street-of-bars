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

# Method maybe not needed
    def get_all_sensors(self) -> list[str]: 
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor()

            query = "SELECT SPB_id FROM sensors_per_bar WHERE bar_id = '1'"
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

    def get_bar_by_owner(self, email: str) -> dict | None:
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            query = """
                SELECT b.bar_id, b.name, b.address, b.capacity,
                    d.name AS district
                FROM bar_ownership bo
                JOIN bars b ON bo.bar_id = b.bar_id
                JOIN districts d ON b.district_id = d.district_id
                WHERE bo.user_email = %s
                ORDER BY bo.owned_since DESC
                LIMIT 1
            """
            cursor.execute(query, (email,))
            return cursor.fetchone()

        except Error as e:
            print(f"Database error while getting bar by owner: {e}")
            return None

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_bar_sensor_data(self, bar_id: int) -> dict:
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            # LDR
            cursor.execute("""
                SELECT lr.lux_value
                FROM ldr_readings lr
                JOIN sensors_per_bar spb ON lr.sensor_id = spb.sensor_id
                WHERE spb.bar_id = %s AND spb.sensor_type = 'LDR'
                ORDER BY lr.timestamp DESC LIMIT 1
            """, (bar_id,))
            ldr_row = cursor.fetchone()

            # Air quality
            cursor.execute("""
                SELECT aqr.aqi_value
                FROM air_quality_readings aqr
                JOIN sensors_per_bar spb ON aqr.sensor_id = spb.sensor_id
                WHERE spb.bar_id = %s AND spb.sensor_type = 'air_quality'
                ORDER BY aqr.timestamp DESC LIMIT 1
            """, (bar_id,))
            air_row = cursor.fetchone()

            # Distance
            cursor.execute("""
                SELECT dr.distance_cm
                FROM distance_readings dr
                JOIN sensors_per_bar spb ON dr.sensor_id = spb.sensor_id
                WHERE spb.bar_id = %s AND spb.sensor_type = 'ultrasonic'
                ORDER BY dr.timestamp DESC LIMIT 1
            """, (bar_id,))
            dist_row = cursor.fetchone()

            # Camera
            cursor.execute("""
                SELECT cr.people_count
                FROM camera_readings cr
                JOIN sensors_per_bar spb ON cr.sensor_id = spb.sensor_id
                WHERE spb.bar_id = %s AND spb.sensor_type = 'camera'
                ORDER BY cr.timestamp DESC LIMIT 1
            """, (bar_id,))
            cam_row = cursor.fetchone()

            return {
                "lux_value": ldr_row.get("lux_value") if ldr_row else 1000,
                "aqi_value": air_row.get("aqi_value") if air_row else 50,
                "distance_cm": dist_row.get("distance_cm") if dist_row else 100,
                "people_count": cam_row.get("people_count") if cam_row else 0,
            }

        except Error as e:
            print(f"Database error while loading sensor data: {e}")
            return {
                "lux_value": 1000,
                "aqi_value": 50,
                "distance_cm": 100,
                "people_count": 0
            }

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
                    (SELECT cr.people_count 
                        FROM camera_readings cr
                        JOIN sensors_per_bar spb ON cr.sensor_id = spb.sensor_id
                        WHERE spb.bar_id = b.bar_id AND spb.sensor_type = 'camera'
                        ORDER BY cr.timestamp DESC LIMIT 1) AS people_count
                FROM bars b
                JOIN districts d ON b.district_id = d.district_id
                ORDER BY b.bar_id
            """
            cursor.execute(query)
            rows = cursor.fetchall()

            result = []
            for row in rows:
                people = row.get("people_count") or 0
                capacity = row.get("capacity") or 1
                pct = round((people / capacity) * 100)
                result.append({
                    "bar_id": row["bar_id"],
                    "name": row["name"],
                    "capacity": capacity,
                    "people_count": people,
                    "occupancy_pct": pct,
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