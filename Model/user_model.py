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
    def __init__(self, name: str, email: str, role: str, district: str = ""):
        self.name = name
        self.email = email
        self.role = role
        self.district = district   # district name, e.g. "District A" — empty for customers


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

            # Fetch the core user row first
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

            role = (row.get("role") or "").strip()

            # Fetch the district name based on the user's role
            district = self._fetch_district(cursor, email, role)

            user = User(
                name=(row.get("username") or "").strip(),
                email=(row.get("email") or "").strip(),
                role=role,
                district=district,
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

    def _fetch_district(self, cursor, email: str, role: str) -> str:
        """
        Returns the district name for the given user based on their role.

        - city_council : users → members_per_council → city_councils → districts
        - officer      : users → police_stations → districts  (via users.station_id)
        - bar_owner    : users → licenses → bars → districts
        - customer     : no district → returns ""
        """
        try:
            if role == "city_council":
                cursor.execute(
                    """
                    SELECT d.name AS district
                    FROM members_per_council mpc
                    JOIN city_councils cc ON cc.council_id = mpc.council_id
                    JOIN districts d      ON d.district_id = cc.district_id
                    WHERE mpc.email = %s
                    LIMIT 1
                    """,
                    (email,)
                )
                row = cursor.fetchone()
                return (row.get("district") or "").strip() if row else ""

            elif role == "officer":
                cursor.execute(
                    """
                    SELECT d.name AS district
                    FROM users u
                    JOIN police_stations ps ON ps.station_id = u.station_id
                    JOIN districts d        ON d.district_id = ps.district_id
                    WHERE u.email = %s
                    LIMIT 1
                    """,
                    (email,)
                )
                row = cursor.fetchone()
                return (row.get("district") or "").strip() if row else ""

            elif role == "bar_owner":
                cursor.execute(
                    """
                    SELECT d.name AS district
                    FROM licenses l
                    JOIN bars b      ON b.bar_id = l.bar_id
                    JOIN districts d ON d.district_id = b.district_id
                    WHERE l.email = %s
                    LIMIT 1
                    """,
                    (email,)
                )
                row = cursor.fetchone()
                return (row.get("district") or "").strip() if row else ""

            else:
                # customer — no district association
                return ""

        except Error as e:
            print(f"Could not fetch district for {email}: {e}")
            return ""

    def create_account(
        self,
        username: str,
        email: str,
        password: str,
        confirm: str,
        role: str
    ) -> RegistrationResult:
        username = (username or "").strip()
        email = (email or "").strip().lower()
        password = (password or "").strip()
        confirm = (confirm or "").strip()
        role = (role or "").strip()

        field_errors: dict[str, str] = {}

        if not username:
            field_errors["name"] = "Name is required"
        if not email:
            field_errors["email"] = "Email is required"
        if not password:
            field_errors["password"] = "Password is required"
        if not confirm:
            field_errors["confirm"] = "Please confirm your password"
        if not role:
            field_errors["role"] = "Please select role"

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

        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            check_query = """
                SELECT email
                FROM users
                WHERE LOWER(email) = %s
                LIMIT 1
            """
            cursor.execute(check_query, (email,))
            existing = cursor.fetchone()

            if existing:
                return RegistrationResult(
                    ok=False,
                    field_errors={"email": "Email already registered"}
                )

            insert_query = """
                INSERT INTO users (
                    email,
                    username,
                    password,
                    role,
                    station_id,
                    approval_status,
                    created_at,
                    approved_at
                )
                VALUES (%s, %s, %s, %s, %s, %s, NOW(), %s)
            """
            values = (
                email,
                username,
                password,
                role,
                None,
                "pending",
                None,
            )

            cursor.execute(insert_query, values)
            conn.commit()

            return RegistrationResult(ok=True, field_errors={})

        except Error as e:
            return RegistrationResult(
                ok=False,
                field_errors={},
                form_error=f"Database error: {e}"
            )

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()