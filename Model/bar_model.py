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

    def get_report_rows(self, district: str, days: int) -> list[dict]:
        """
        days = 0  -> all time
        days > 0  -> last X days
        """

        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            if days == 0:
                query = """
                    SELECT
                        b.bar_id,
                        b.name AS bar_name,
                        d.name AS district,
                        dr.timestamp AS timestamp,
                        dr.occupancy AS occupancy_label,
                        aq.adc_value AS air_quality
                    FROM bars b
                    JOIN districts d
                        ON b.district_id = d.district_id
                    JOIN sensors s_dist
                        ON s_dist.bar_id = b.bar_id
                       AND s_dist.sensor_type = 'distance'
                       AND s_dist.is_active = 1
                    JOIN distance_readings dr
                        ON dr.sensor_id = s_dist.sensor_id
                    LEFT JOIN sensors s_air
                        ON s_air.bar_id = b.bar_id
                       AND s_air.sensor_type = 'air quality'
                       AND s_air.is_active = 1
                    LEFT JOIN adc_readings aq
                        ON aq.sensor_id = s_air.sensor_id
                       AND aq.sensor_type = 'air_quality'
                       AND aq.timestamp = dr.timestamp
                    WHERE d.name = %s
                    ORDER BY b.name, dr.timestamp
                """
                cursor.execute(query, (district,))
            else:
                query = """
                    SELECT
                        b.bar_id,
                        b.name AS bar_name,
                        d.name AS district,
                        dr.timestamp AS timestamp,
                        dr.occupancy AS occupancy_label,
                        aq.adc_value AS air_quality
                    FROM bars b
                    JOIN districts d
                        ON b.district_id = d.district_id
                    JOIN sensors s_dist
                        ON s_dist.bar_id = b.bar_id
                       AND s_dist.sensor_type = 'distance'
                       AND s_dist.is_active = 1
                    JOIN distance_readings dr
                        ON dr.sensor_id = s_dist.sensor_id
                    LEFT JOIN sensors s_air
                        ON s_air.bar_id = b.bar_id
                       AND s_air.sensor_type = 'air quality'
                       AND s_air.is_active = 1
                    LEFT JOIN adc_readings aq
                        ON aq.sensor_id = s_air.sensor_id
                       AND aq.sensor_type = 'air_quality'
                       AND aq.timestamp = dr.timestamp
                    WHERE d.name = %s
                      AND dr.timestamp >= NOW() - INTERVAL %s DAY
                    ORDER BY b.name, dr.timestamp
                """
                cursor.execute(query, (district, days))

            rows = cursor.fetchall()
            return rows

        except Error as e:
            print(f"Database error while loading report rows: {e}")
            return []

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()