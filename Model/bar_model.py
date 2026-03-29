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

    def get_all_sensors(self) -> list[str]:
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
        """Returns ALL bars currently owned by this email (is_owned = 1)."""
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
        """Gets latest sensor readings for a bar from all 4 sensor types."""
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            # LDR - latest reading from adc_readings
            cursor.execute("""
                SELECT ar.adc_value
                FROM adc_readings ar
                JOIN sensors s ON ar.sensor_id = s.sensor_id
                WHERE s.bar_id = %s AND ar.sensor_type = 'ldr'
                ORDER BY ar.timestamp DESC LIMIT 1
            """, (bar_id,))
            ldr_row = cursor.fetchone()

            # Air quality - latest reading from adc_readings
            cursor.execute("""
                SELECT ar.adc_value
                FROM adc_readings ar
                JOIN sensors s ON ar.sensor_id = s.sensor_id
                WHERE s.bar_id = %s AND ar.sensor_type = 'air_quality'
                ORDER BY ar.timestamp DESC LIMIT 1
            """, (bar_id,))
            air_row = cursor.fetchone()

            # Distance + occupancy - latest reading
            cursor.execute("""
                SELECT dr.distance_cm, dr.occupancy
                FROM distance_readings dr
                JOIN sensors s ON dr.sensor_id = s.sensor_id
                WHERE s.bar_id = %s
                ORDER BY dr.timestamp DESC LIMIT 1
            """, (bar_id,))
            dist_row = cursor.fetchone()

            # Camera - latest image reference
            cursor.execute("""
                SELECT cr.image_ref
                FROM camera_readings cr
                JOIN sensors s ON cr.sensor_id = s.sensor_id
                WHERE s.bar_id = %s
                ORDER BY cr.timestamp DESC LIMIT 1
            """, (bar_id,))
            cam_row = cursor.fetchone()

            # Convert occupancy label to estimated people count
            occupancy_map = {
                "empty": 10,
                "quiet": 30,
                "moderate": 55,
                "busy": 75,
                "packed": 95
            }
            occupancy = (dist_row.get("occupancy") if dist_row else None) or "empty"
            pct = occupancy_map.get(occupancy, 0)

            # Get capacity
            cursor.execute(
                "SELECT capacity FROM bars WHERE bar_id = %s", (bar_id,)
            )
            cap_row = cursor.fetchone()
            capacity = cap_row.get("capacity") if cap_row else 160
            capacity = capacity or 160
            people_count = int((pct / 100) * capacity)

            return {
                "lux_value": ldr_row.get("adc_value") if ldr_row else 1000,
                "aqi_value": air_row.get("adc_value") if air_row else 50,
                "distance_cm": float(dist_row.get("distance_cm")) if dist_row else 100,
                "occupancy": occupancy,
                "people_count": people_count,
                "image_ref": cam_row.get("image_ref") if cam_row else None,
            }

        except Error as e:
            print(f"Database error while loading sensor data: {e}")
            return {
                "lux_value": 1000,
                "aqi_value": 50,
                "distance_cm": 100,
                "occupancy": "empty",
                "people_count": 0,
                "image_ref": None,
            }

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_bars_for_map(self) -> list[dict]:
        """Gets all bars with their latest sensor data for the map view."""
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
                        WHERE s.bar_id = b.bar_id
                        ORDER BY dr.timestamp DESC LIMIT 1) AS occupancy,
                       (SELECT dr.distance_cm
                        FROM distance_readings dr
                        JOIN sensors s ON dr.sensor_id = s.sensor_id
                        WHERE s.bar_id = b.bar_id
                        ORDER BY dr.timestamp DESC LIMIT 1) AS distance_cm
                FROM bars b
                JOIN districts d ON b.district_id = d.district_id
                ORDER BY b.bar_id
            """
            cursor.execute(query)
            rows = cursor.fetchall()

            occupancy_map = {
                "empty": 10,
                "quiet": 30,
                "moderate": 55,
                "busy": 75,
                "packed": 95
            }

            result = []
            for row in rows:
                occupancy = row.get("occupancy") or "empty"
                pct = occupancy_map.get(occupancy, 0)
                capacity = row.get("capacity") or 160
                people_count = int((pct / 100) * capacity)

                result.append({
                    "bar_id": row["bar_id"],
                    "name": row["name"],
                    "capacity": capacity,
                    "people_count": people_count,
                    "occupancy_pct": pct,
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