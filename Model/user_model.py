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
        self.district = district   # Assigned District Name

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
                WHERE LOWER(email) = %s AND approval_status = 'approved'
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
            if cursor: cursor.close()
            if conn: conn.close()

    def _fetch_district(self, cursor, email: str, role: str) -> str:
        try:
            if role == "city_council":
                cursor.execute("""
                    SELECT d.name AS district
                    FROM members_per_council mpc
                    JOIN city_councils cc ON cc.council_id = mpc.council_id
                    JOIN districts d ON d.district_id = cc.district_id
                    WHERE mpc.email = %s
                """, (email,))
                rows = cursor.fetchall()
                return ",".join(r.get("district", "") for r in rows if r.get("district"))

            elif role == "officer":
                cursor.execute("""
                    SELECT d.name AS district
                    FROM officers_in_station ois
                    JOIN police_stations ps ON ps.station_id = ois.station_id
                    JOIN districts d ON d.district_id = ps.district_id
                    WHERE ois.email = %s
                """, (email,))
                rows = cursor.fetchall()
                return ",".join(r.get("district", "") for r in rows if r.get("district"))

            elif role == "bar_owner":
                cursor.execute("""
                    SELECT d.name AS district
                    FROM bar_ownership_history boh
                    JOIN bars b ON b.bar_id = boh.bar_id
                    JOIN districts d ON d.district_id = b.district_id
                    WHERE boh.email = %s
                    AND boh.is_owned = 1
                    AND boh.end_date IS NULL
                    LIMIT 1
                """, (email,))
                row = cursor.fetchone()
                return (row.get("district") or "").strip() if row else ""

            else:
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

        field_errors: Dict[str, str] = {}

        if not username: field_errors["name"] = "Name is required"
        if not email: field_errors["email"] = "Email is required"
        if not password: field_errors["password"] = "Password is required"
        if not confirm: field_errors["confirm"] = "Please confirm your password"
        if not role: field_errors["role"] = "Please select role"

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

            # Check if email exists
            cursor.execute("SELECT email FROM users WHERE LOWER(email) = %s LIMIT 1", (email,))
            if cursor.fetchone():
                return RegistrationResult(
                    ok=False,
                    field_errors={"email": "Email already registered"}
                )

            # Insert new user with 'pending' status
            cursor.execute(
                """
                INSERT INTO users (
                    email, username, password, role,
                    approval_status, created_at
                )
                VALUES (%s, %s, %s, %s, 'pending', NOW())
                """,
                (email, username, password, role)
            )
            conn.commit()
            return RegistrationResult(ok=True, field_errors={})

        except Error as e:
            return RegistrationResult(
                ok=False, field_errors={}, form_error=f"Database error: {e}"
            )
        finally:
            if cursor: cursor.close()
            if conn: conn.close()

    def get_city_council_choices(self) -> list[dict]:
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT
                    cc.council_id,
                    cc.name AS council_name,
                    cc.address AS council_address,
                    d.district_id,
                    d.name AS district_name
                FROM city_councils cc
                JOIN districts d ON d.district_id = cc.district_id
                ORDER BY d.name, cc.name
                """
            )
            choices = []
            for row in cursor.fetchall():
                council_name = (row.get("council_name") or "").strip()
                district_name = (row.get("district_name") or "").strip()
                choices.append({
                    "council_id": row.get("council_id"),
                    "council_name": council_name,
                    "council_address": (row.get("council_address") or "").strip(),
                    "district_id": row.get("district_id"),
                    "district_name": district_name,
                    "label": f"{council_name} - {district_name}",
                })
            return choices
        except Error as e:
            print(f"Database error while loading city council choices: {e}")
            return []
        finally:
            if cursor: cursor.close()
            if conn: conn.close()

    def create_city_council_account(
        self,
        username: str,
        email: str,
        password: str,
        confirm: str,
        council_ids,
    ) -> dict:
        username = (username or "").strip()
        email = (email or "").strip().lower()
        password = (password or "").strip()
        confirm = (confirm or "").strip()

        if not username:
            return {"ok": False, "error": "Name is required."}
        if not email:
            return {"ok": False, "error": "Email is required."}
        if not password:
            return {"ok": False, "error": "Password is required."}
        if not confirm:
            return {"ok": False, "error": "Please confirm the password."}
        if password != confirm:
            return {"ok": False, "error": "Passwords do not match."}

        if isinstance(council_ids, (str, int)):
            council_ids = [council_ids]

        normalized_council_ids = []
        try:
            for council_id in council_ids or []:
                normalized_council_ids.append(int(council_id))
        except (TypeError, ValueError):
            return {"ok": False, "error": "Please select valid city councils."}

        normalized_council_ids = sorted(set(normalized_council_ids))
        if not normalized_council_ids:
            return {"ok": False, "error": "Please select at least one city council."}

        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            placeholders = ",".join(["%s"] * len(normalized_council_ids))
            cursor.execute(
                f"""
                SELECT cc.council_id, cc.name AS council_name, d.name AS district_name
                FROM city_councils cc
                JOIN districts d ON d.district_id = cc.district_id
                WHERE cc.council_id IN ({placeholders})
                ORDER BY d.name, cc.name
                """,
                tuple(normalized_council_ids),
            )
            councils = cursor.fetchall()
            if len(councils) != len(normalized_council_ids):
                return {"ok": False, "error": "One or more selected city councils were not found."}

            cursor.execute(
                "SELECT email FROM users WHERE LOWER(email) = %s LIMIT 1",
                (email,),
            )
            if cursor.fetchone():
                return {"ok": False, "error": "Email already registered."}

            cursor.execute(
                "SELECT username FROM users WHERE LOWER(username) = LOWER(%s) LIMIT 1",
                (username,),
            )
            if cursor.fetchone():
                return {"ok": False, "error": "Username already registered."}

            cursor.execute(
                """
                INSERT INTO users (
                    email, username, password, role,
                    approval_status, created_at, approved_at
                )
                VALUES (%s, %s, %s, 'city_council', 'approved', NOW(), NOW())
                """,
                (email, username, password),
            )

            for council_id in normalized_council_ids:
                cursor.execute(
                    """
                    INSERT INTO members_per_council (email, council_id)
                    VALUES (%s, %s)
                    """,
                    (email, council_id),
                )

            conn.commit()
            assignment_labels = [
                f"{council['council_name']} - {council['district_name']}"
                for council in councils
            ]
            return {
                "ok": True,
                "message": (
                    "City council account created for "
                    f"{', '.join(assignment_labels)}."
                ),
            }
        except Error as e:
            if conn:
                conn.rollback()
            print(f"Database error while creating city council account: {e}")
            return {"ok": False, "error": str(e)}
        finally:
            if cursor: cursor.close()
            if conn: conn.close()
