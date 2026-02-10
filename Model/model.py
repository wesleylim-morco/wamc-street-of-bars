from dataclasses import dataclass
import os
import json
from typing import Any, Dict, Optional

@dataclass
class RegistrationResult:
    ok: bool
    field_errors: Dict[str, str]
    form_error: Optional[str] = None

class User:
    def __init__(self, email: str, password: str, role: str):
        self.email = email
        self.password = password
        self.role = role

class Model:
    def __init__(self):

        self.user_file = os.path.join('Json Data', 'users.json')

    def authenticate(self, email:str, password:str):
        email = (email or "").strip().lower()
        password = (password or "").strip()

        try: 
            with open (self.user_file, "r") as json_file:
                users = json.load(json_file)
        except FileNotFoundError:
            print("User file not found")
        except json.JSONDecodeError:
            print("User file is invalid JSON")

        for u in users:
            if (u.get("email") or "").strip().lower() == email:
                if (u.get("password") or "").strip() == password:
                    print(f"Welcome {u.get('name', '')}")
                    return User(
                        email=email,
                        password=password,
                        role=(u.get("role") or "").strip()
                    )
                print("Email or password is incorrect")
                return None
        print("Email does not exist")
        return None
            
    def create_account(self, username:str, email:str, password:str, confirm:str, role:str) -> RegistrationResult:
        username = (username or "").strip()
        email = (email or "").strip()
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
        if not role or role.lower() == "select role":
            field_errors["role"] = "Please select role"

        if field_errors:
            return RegistrationResult(ok=False, field_errors=field_errors)

        if password != confirm:
            return RegistrationResult(ok=False, field_errors={"confirm": "Passwords do not match"})
        
        # Load existing users safely
        try:
            with open(self.user_file, "r", encoding="utf-8") as f:
                existing = json.load(f)
                users: list[dict[str, Any]] = existing if isinstance(existing, list) else []
        except FileNotFoundError:
            users = []
        except json.JSONDecodeError:
            return RegistrationResult(ok=False, field_errors={}, form_error="User store is corrupted")

        # Reject duplicate email
        for u in users:
            if (u.get("email") or "").strip().lower() == email:
                return RegistrationResult(ok=False, field_errors={"email": "Email already registered"})

        record = {
            "name": username,
            "email": email,
            "password": password,
            "role": role,
        }

        users.append(record)

        try:
            with open(self.user_file, "w", encoding="utf-8") as f:
                json.dump(users, f, indent=2)
        except OSError:
            return RegistrationResult(ok=False, field_errors={}, form_error="Could not save user")

        return RegistrationResult(ok=True, field_errors={})