from dataclasses import dataclass
from typing import Dict, Optional

from mysql.connector import Error

from Model.db import Database


@dataclass
class RegistrationResult:
    ok: bool
    field_errors: Dict[str, str]
    form_error: Optional[str] = None


class User:
    def __init__(
        self,
        name: str,
        email: str,
        role: str,
        district: str = "",
        districts: list[str] | None = None
    ):
        self.name = name
        self.email = email
        self.role = role
        self.district = district   # e.g. "District A" — empty for customers
        self.districts = districts or ([district] if district else [])


class UserModel:
    def __init__(self):
        self.current_user: User | None = None

    def authenticate(self, email: str, password: str):
        email = (email or "").strip().lower()
        password = (password or "").strip()

        if not email or not password:
            return None

        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute(
                """
                SELECT username, email, password, role
                FROM users
                WHERE LOWER(email) = %s
                LIMIT 1
                """,
                (email,)
            )
            row = cursor.fetchone()

            if not row:
                return None

            if (row.get("password") or "").strip() != password:
                return None

            role      = (row.get("role") or "").strip()
            districts = self._fetch_districts(cursor, email, role)
            district  = ", ".join(districts)

            user = User(
                name    =(row.get("username") or "").strip(),
                email   =(row.get("email")    or "").strip(),
                role    =role,
                district=district,
                districts=districts,
            )

            self.current_user = user
            return user

        except Error as e:
            print(f"Database error during authentication: {e}")
            return None

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def _fetch_districts(self, cursor, email: str, role: str) -> list[str]:
        """
        Returns district names for the logged-in user based on their role.

        city_council : members_per_council → city_councils → districts
        bar_owner    : bar_ownership → bars → districts
        officer      : officers_in_station → police_stations → districts
        customer     : returns []
        """
        try:
            if role == "city_council":
                cursor.execute(
                    """
                    SELECT d.name AS district
                    FROM members_per_council mpc
                    JOIN city_councils cc ON cc.council_id = mpc.council_id
                    JOIN districts     d  ON d.district_id = cc.district_id
                    WHERE mpc.email = %s
                    LIMIT 1
                    """,
                    (email,)
                )
                row = cursor.fetchone()
                district = (row.get("district") or "").strip() if row else ""
                return [district] if district else []

            elif role == "bar_owner":
                cursor.execute(
                    """
                    SELECT d.name AS district
                    FROM bar_ownership bo
                    JOIN bars        b  ON b.bar_id      = bo.bar_id
                    JOIN districts   d  ON d.district_id = b.district_id
                    WHERE bo.user_email = %s
                    LIMIT 1
                    """,
                    (email,)
                )
                row = cursor.fetchone()
                district = (row.get("district") or "").strip() if row else ""
                return [district] if district else []

            elif role == "officer":
                cursor.execute(
                    """
                    SELECT DISTINCT d.name AS district
                    FROM officers_in_station ois
                    JOIN police_stations ps ON ps.station_id = ois.station_id
                    JOIN districts d ON d.district_id = ps.district_id
                    WHERE ois.email = %s
                    ORDER BY d.name
                    """,
                    (email,)
                )
                rows = cursor.fetchall()
                return [
                    (row.get("district") or "").strip()
                    for row in rows
                    if row.get("district")
                ]

            else:
                return []

        except Error as e:
            print(f"Could not fetch district for {email}: {e}")
            return []

    def create_account(
        self,
        username: str,
        email: str,
        password: str,
        confirm: str,
        role: str
    ) -> RegistrationResult:
        username = (username or "").strip()
        email    = (email    or "").strip().lower()
        password = (password or "").strip()
        confirm  = (confirm  or "").strip()
        role     = (role     or "").strip()

        field_errors: dict[str, str] = {}

        if not username: field_errors["name"]    = "Name is required"
        if not email:    field_errors["email"]   = "Email is required"
        if not password: field_errors["password"]= "Password is required"
        if not confirm:  field_errors["confirm"] = "Please confirm your password"
        if not role:     field_errors["role"]    = "Please select role"

        allowed_roles = {"customer", "officer", "city_council", "bar_owner"}
        if role and role not in allowed_roles:
            field_errors["role"] = "Invalid role selected"

        if field_errors:
            return RegistrationResult(ok=False, field_errors=field_errors)

        if password != confirm:
            return RegistrationResult(
                ok=False,
                field_errors={"confirm": "Passwords do not match"}
            )

        conn   = None
        cursor = None

        try:
            conn   = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute(
                "SELECT email FROM users WHERE LOWER(email) = %s LIMIT 1",
                (email,)
            )
            if cursor.fetchone():
                return RegistrationResult(
                    ok=False,
                    field_errors={"email": "Email already registered"}
                )

            cursor.execute(
                """
                INSERT INTO users (
                    email, username, password, role,
                    station_id, approval_status, created_at, approved_at
                )
                VALUES (%s, %s, %s, %s, %s, %s, NOW(), %s)
                """,
                (email, username, password, role, None, "pending", None)
            )
            conn.commit()
            return RegistrationResult(ok=True, field_errors={})

        except Error as e:
            return RegistrationResult(
                ok=False, field_errors={}, form_error=f"Database error: {e}"
            )

        finally:
            if cursor: cursor.close()
            if conn:   conn.close()
