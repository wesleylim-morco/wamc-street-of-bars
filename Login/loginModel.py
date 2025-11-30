# Model.py

import json
import os

class AuthModel:
    def __init__(self, json_path: str | None = None):
        base = os.path.dirname(os.path.abspath(__file__))
        self.json_path = json_path or os.path.join(base, "test_users.json")
        self.users = self._load_users()

    def _load_users(self):
        try:
            with open(self.json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return [
                    {
                        "name": str(u.get("name", "")),
                        "email": str(u.get("email", "")).strip(),
                        "password": str(u.get("password", "")),
                        "role": str(u.get("role", "")),
                    }
                    for u in data
                ]
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    def authenticate(self, email: str, password: str):
        email = (email or "").strip()
        password = password or ""
        for u in self.users:
            if u["email"] == email and u["password"] == password:
                return {"name": u["name"], "email": u["email"], "role": u["role"]}
        return None
