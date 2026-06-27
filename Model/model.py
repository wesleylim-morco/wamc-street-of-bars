from dataclasses import dataclass
import os
import json
from datetime import datetime, timedelta
from typing import Any, Dict, Optional

@dataclass
class Bar:
    id: Any
    name: str
    address: str
    district: str = ""  
    owner_id: Any = None

@dataclass
class RegistrationResult:
    ok: bool
    field_errors: Dict[str, str]
    form_error: Optional[str] = None

class User:
    def __init__(self, id, name: str, email: str, role: str):
        self.id = id
        self.name = name
        self.email = email
        self.role = role

class Model:
    def __init__(self):

        self.user_file = os.path.join('Json Data', 'users.json')

        self.bars: list[Bar] = []
        self.bars_file = os.path.join('Json Data', 'bars.json')

        self.readings_file = os.path.join('Json Data', 'sensor_readings.json')

        self.current_user: User | None = None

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
                    user = User(
                        id=(u.get("id")),
                        name=(u.get("name") or "").strip(),
                        email=email,
                        role=(u.get("role") or "").strip()
                    )
                    self.current_user = user
                    return user
                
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

        next_id = 1
        existing_ids = [
            u.get("id")
            for u in users
            if isinstance(u.get("id"), int)
        ]
        if existing_ids:
            next_id = max(existing_ids) + 1

        record = {
            "id": next_id,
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
    
    def load_bars(self) -> list["Bar"]:
        try:
            with open(self.bars_file, "r") as json_file:
                data = json.load(json_file)
        except FileNotFoundError:
            print("Bars file not found")
            self.bars = []
            return self.bars
        except json.JSONDecodeError:
            print("Bars file is invalid JSON")
            self.bars = []
            return self.bars

        bars: list[Bar] = []

        for district in data.get("districts", []):
            district_name = district.get("name", "Unknown")
            for b in district.get("bars", []):
                bar_id = b.get("id")
                name = (b.get("name") or "").strip()
                address = (b.get("address") or "").strip()
                owner_id = b.get("owner_id")
                if bar_id is None or not name:
                    continue
                bars.append(Bar(bar_id, name, address, district_name, owner_id))

        self.bars = bars
        return bars

    # Sensor readings (City Council monitoring)
    # JSON-backed now; same method shapes work if this moves to a DB.
    def load_readings(self) -> list[dict]:
        try:
            with open(self.readings_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except FileNotFoundError:
            print("Readings file not found")
            return []
        except json.JSONDecodeError:
            print("Readings file is invalid JSON")
            return []

        readings = data.get("readings", [])
        return readings if isinstance(readings, list) else []

    def get_latest_reading_per_bar(self) -> dict[int, dict]:
        latest: dict[int, dict] = {}
        for r in self.load_readings():
            bar_id = r.get("bar_id")
            ts = r.get("timestamp")
            if bar_id is None or not ts:
                continue
            current = latest.get(bar_id)
            if current is None or ts > current.get("timestamp", ""):
                latest[bar_id] = r
        return latest

    def get_latest_reading_for_bar(self, bar_id) -> Optional[dict]:
        return self.get_latest_reading_per_bar().get(bar_id)

    def get_readings_within_days(self, days: int) -> list[dict]:
        cutoff = datetime.now() - timedelta(days=days)
        result: list[dict] = []
        for r in self.load_readings():
            ts = r.get("timestamp")
            if not ts:
                continue
            try:
                when = datetime.fromisoformat(ts)
            except (ValueError, TypeError):
                continue
            if when >= cutoff:
                result.append(r)
        return result

    def get_readings_between(self, start: datetime, end: datetime, bar_id=None) -> list[dict]:
        result: list[dict] = []
        for r in self.load_readings():
            if bar_id is not None and r.get("bar_id") != bar_id:
                continue
            ts = r.get("timestamp")
            if not ts:
                continue
            try:
                when = datetime.fromisoformat(ts)
            except (ValueError, TypeError):
                continue
            if start <= when <= end:
                result.append(r)
        return result

    def load_bar_capacities(self) -> dict[int, int]:
        try:
            with open(self.bars_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

        caps: dict[int, int] = {}
        for district in data.get("districts", []):
            for b in district.get("bars", []):
                bar_id = b.get("id")
                cap = b.get("capacity")
                if bar_id is not None and isinstance(cap, int):
                    caps[bar_id] = cap
        return caps