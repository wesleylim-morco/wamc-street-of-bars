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
        self.district = district   # e.g. "District A" — empty for customers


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

            role     = (row.get("role") or "").strip()
            district = self._fetch_district(cursor, email, role)

            user = User(
                name    =(row.get("username") or "").strip(),
                email   =(row.get("email")    or "").strip(),
                role    =role,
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
        Returns the district name for the logged-in user based on their role.

        city_council : members_per_council → city_councils → districts
        bar_owner    : bar_ownership → bars → districts
        officer      : no station table yet → returns ""
        customer     : returns ""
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
                return (row.get("district") or "").strip() if row else ""

            elif role == "bar_owner":
                cursor.execute(
                    """
                    SELECT d.name AS district
                    FROM bar_ownership_history boh
                    JOIN bars        b  ON b.bar_id      = boh.bar_id
                    JOIN districts   d  ON d.district_id = b.district_id
                    WHERE boh.email = %s
                      AND boh.is_owned = 1
                      AND boh.end_date IS NULL
                    LIMIT 1
                    """,
                    (email,)
                )
                row = cursor.fetchone()
                return (row.get("district") or "").strip() if row else ""

            else:
                # customer / officer — no district link yet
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
