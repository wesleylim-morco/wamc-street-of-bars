from typing import Dict, Optional, List, Any
from pathlib import Path
import json

class RegistrationResult:
    ok: bool
    field_errors: Dict[str, str]
    form_error: Optional[str] = None


class AppModel:
    def __init__(self, json_path: str = "users.json"):
        self.json_path = Path(json_path)

    def register_user(self, name: str, email: str, password: str, confirmPwd: str, role: str) -> RegistrationResult:
        field_errors: Dict[str, str] = {}
        if not (name or "").strip():
            field_errors["name"] = "Name is required"
        if not (email or "").strip():
            field_errors["email"] = "Email is required."
        if not (password or "").strip():
            field_errors["password"] = "Password is required."
        if not (confirmPwd or "").strip():
            field_errors["confirm"] = "Please confirm your password."
        if not (role or "").strip():
            field_errors["role"] = "Please select role"

        if field_errors:
            return RegistrationResult(ok = False, field_errors = field_errors, form_error = None)
        
        record = {
            "name": name.strip(),
            "email": email.strip(),
            "password": password.strip(),
            "confirmPwd": confirmPwd.strip(),
            "role": role.strip()
        }
        self._append_to_json(record)

        return RegistrationResult(ok = True, field_errors = {}, form_error = None)
        
    def _append_to_json(self, record: Dict[str, Any]) -> None:
        data: List[Dict[str, Any]] = []

        if self.json_path.exists():
            try:
                with self.json_path.open("r") as f:
                    existing = json.load(f)
                    if isinstance(existing, list):
                        data = existing
            
            except Exception:
                data = []
        
        data.append(record)
        with self.json_path.open("w") as f:
            json.dump(data, f, indent = 2)