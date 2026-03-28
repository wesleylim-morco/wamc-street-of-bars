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

    def get_district_id_by_name(self, district_name: str):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor()

            query = "SELECT district_id FROM districts WHERE name = %s"
            cursor.execute(query, (district_name,))
            row = cursor.fetchone()

            if row:
                return row[0]

            return None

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

            query = """
                INSERT INTO bar_requests 
                (customer_email, bar_name, bar_address, license_type, district_id, status)
                VALUES (%s, %s, %s, %s, %s, 'pending')
            """

            cursor.execute(query, (
                customer_email,
                bar_name,
                bar_address,
                license_type,
                district_id
            ))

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

    # City Council Side Requests
