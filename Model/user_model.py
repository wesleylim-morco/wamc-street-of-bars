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
    def __init__(self, name: str, email: str, role: str):
        self.name = name
        self.email = email
        self.role = role


class UserModel:
    def __init__(self):
        self.current_user: User | None = None

    def authenticate(self, email: str, password: str):
        email = (email or "").strip().lower()
        password = (password or "").strip()

        if not email or not password:
            print("Email or password is incorrect")
            return None

        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            query = """
                SELECT username, email, password, role
                FROM users
                WHERE LOWER(email) = %s
                LIMIT 1
            """
            cursor.execute(query, (email,))
            row = cursor.fetchone()

            if not row:
                print("Email does not exist")
                return None

            if (row.get("password") or "").strip() != password:
                print("Email or password is incorrect")
                return None

            user = User(
                name=(row.get("username") or "").strip(),
                email=(row.get("email") or "").strip(),
                role=(row.get("role") or "").strip(),
            )

            self.current_user = user
            print(f"Welcome {user.name}")
            return user

        except Error as e:
            print(f"Database error during authentication: {e}")
            return None

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def create_account(self, username: str, email: str, password: str, confirm: str, role: str) -> RegistrationResult:
        username = (username or "").strip()
        email = (email or "").strip().lower()
        password = (password or "").strip()
        confirm = (confirm or "").strip()
        role = (role or "").strip()

        role_map = {
        "Customer": "customer",
        "Officer": "officer",
        "City": "city_council",
        "Bar Owner": "bar_owner",
        }

        role = role_map.get(role, role)

        field_errors: dict[str, str] = {}

        if not username:
            field_errors["name"] = "Name is required"
        if not email:
            field_errors["email"] = "Email is required"
        if not password:
            field_errors["password"] = "Password is required"
        if not confirm:
            field_errors["confirm"] = "Please confirm your password"
        if not role or role.lower() == "select role":
            field_errors["role"] = "Please select role"

        allowed_roles = {"admin", "officer", "council_member", "bar_owner"}
        if role not in allowed_roles:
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