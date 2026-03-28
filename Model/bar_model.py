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

    def get_bar_sensor_data(self, bar_id):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            query = """
                SELECT 
                    spb.sensor_id,
                    ar.adc_value,
                    dr.distance_cm,
                    b.capacity
                FROM sensors_per_bar spb
                JOIN bars b
                    ON b.bar_id = spb.bar_id
                LEFT JOIN adc_readings ar
                    ON ar.sensor_id = spb.sensor_id
                    AND ar.timestamp = (
                        SELECT MAX(ar2.timestamp)
                        FROM adc_readings ar2
                        WHERE ar2.sensor_id = spb.sensor_id
                    )
                LEFT JOIN distance_readings dr
                    ON dr.sensor_id = spb.sensor_id
                    AND dr.timestamp = (
                        SELECT MAX(dr2.timestamp)
                        FROM distance_readings dr2
                        WHERE dr2.sensor_id = spb.sensor_id
                    )
                WHERE spb.bar_id = %s
            """

            cursor.execute(query, (bar_id,))
            return cursor.fetchall()

        except Error as e:
            print(f"Database error while loading bar sensor data: {e}")
            return []

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()