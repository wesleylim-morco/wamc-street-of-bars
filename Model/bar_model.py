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
    def get_pending_bar_requests(self):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            query = """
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
            cursor.execute(query)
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

            query = """
                UPDATE bar_requests
                SET status = 'rejected',
                    reviewed_at = NOW(),
                    reviewed_by = %s
                WHERE request_id = %s
            """
            cursor.execute(query, (reviewed_by, request_id))
            conn.commit()
            return True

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
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            # Get request
            cursor.execute("""
                SELECT request_id, customer_email, bar_name, bar_address, license_type, district_id
                FROM bar_requests
                WHERE request_id = %s AND status = 'pending'
            """, (request_id,))
            request_row = cursor.fetchone()

            if not request_row:
                return False

            # Generate new bar_id
            cursor.execute("SELECT COUNT(*) AS total FROM bars")
            total_bars = cursor.fetchone()["total"] + 1
            new_bar_id = f"B{total_bars:03d}"

            # Insert approved bar
            cursor.execute("""
                INSERT INTO bars (bar_id, district_id, name, address, approval_status, approved_at)
                VALUES (%s, %s, %s, %s, 'approved', NOW())
            """, (
                new_bar_id,
                request_row["district_id"],
                request_row["bar_name"],
                request_row["bar_address"]
            ))

            # Create license
            cursor.execute("""
                INSERT INTO licenses (email, bar_id, status, submitted_at, approved_at)
                VALUES (%s, %s, 'approved', NOW(), NOW())
            """, (
                request_row["customer_email"],
                new_bar_id
            ))

            license_id = cursor.lastrowid

            # Link license to bar
            cursor.execute("""
                INSERT INTO licenses_per_bar (bar_id, email, license_id, date)
                VALUES (%s, %s, %s, NOW())
            """, (
                new_bar_id,
                request_row["customer_email"],
                license_id
            ))

            # Mark request approved
            cursor.execute("""
                UPDATE bar_requests
                SET status = 'approved',
                    reviewed_at = NOW(),
                    reviewed_by = %s
                WHERE request_id = %s
            """, (reviewed_by, request_id))

            conn.commit()
            return True

        except Error as e:
            print(f"Database error while approving request: {e}")
            if conn:
                conn.rollback()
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

            query = """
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
            cursor.execute(query)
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

            query = """
                UPDATE bar_requests
                SET status = 'rejected',
                    reviewed_at = NOW(),
                    reviewed_by = %s
                WHERE request_id = %s
            """
            cursor.execute(query, (reviewed_by, request_id))
            conn.commit()
            return True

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
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute("""
                SELECT request_id, customer_email, bar_name, bar_address, license_type, district_id
                FROM bar_requests
                WHERE request_id = %s AND status = 'pending'
            """, (request_id,))
            request_row = cursor.fetchone()

            if not request_row:
                return False

            cursor.execute("SELECT COUNT(*) AS total FROM bars")
            total_bars = cursor.fetchone()["total"] + 1
            new_bar_id = f"B{total_bars:03d}"

            cursor.execute("""
                INSERT INTO bars (bar_id, district_id, name, address, approval_status, approved_at)
                VALUES (%s, %s, %s, %s, 'approved', NOW())
            """, (
                new_bar_id,
                request_row["district_id"],
                request_row["bar_name"],
                request_row["bar_address"]
            ))

            cursor.execute("""
                INSERT INTO licenses (email, bar_id, status, submitted_at, approved_at)
                VALUES (%s, %s, 'approved', NOW(), NOW())
            """, (
                request_row["customer_email"],
                new_bar_id
            ))

            license_id = cursor.lastrowid

            cursor.execute("""
                INSERT INTO licenses_per_bar (bar_id, email, license_id, date)
                VALUES (%s, %s, %s, NOW())
            """, (
                new_bar_id,
                request_row["customer_email"],
                license_id
            ))

            cursor.execute("""
                UPDATE bar_requests
                SET status = 'approved',
                    reviewed_at = NOW(),
                    reviewed_by = %s
                WHERE request_id = %s
            """, (reviewed_by, request_id))

            conn.commit()
            return True

        except Error as e:
            print(f"Database error while approving request: {e}")
            if conn:
                conn.rollback()
            return False

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()