from dataclasses import dataclass
import json
from datetime import datetime, timedelta
from typing import Any, Dict, Optional

from Helpers.app_paths import data_path

@dataclass
class Bar:
    id: Any
    name: str
    address: str
    capacity: Any = None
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

        self.user_file = data_path("users.json")
        self.incidents_file = data_path("incident_report.json")

        self.bars: list[Bar] = []
        self.bars_file = data_path("bars.json")
        self.sensor_readings_file = data_path("sensor_readings.json")

        self.readings_file = data_path("sensor_readings.json")

        self.current_user: User | None = None

    def authenticate(self, email:str, password:str):
        email = (email or "").strip().lower()
        password = (password or "").strip()

        try: 
            with open(self.user_file, "r", encoding="utf-8") as json_file:
                users = json.load(json_file)
        except FileNotFoundError:
            print("User file not found")
            return None
        except json.JSONDecodeError:
            print("User file is invalid JSON")
            return None

        if not isinstance(users, list):
            print("User file has invalid format")
            return None

        for u in users:
            if not isinstance(u, dict):
                continue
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
        normalized_email = email.lower()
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
        
        try:
            with open(self.user_file, "r", encoding="utf-8") as f:
                existing = json.load(f)
                users: list[dict[str, Any]] = existing if isinstance(existing, list) else []
        except FileNotFoundError:
            users = []
        except json.JSONDecodeError:
            return RegistrationResult(ok=False, field_errors={}, form_error="User store is corrupted")

        for u in users:
            if not isinstance(u, dict):
                continue
            if (u.get("email") or "").strip().lower() == normalized_email:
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
            "email": normalized_email,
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
                capacity = b.get("capacity")
                owner_id = b.get("owner_id")
                if bar_id is None or not name:
                    continue
                bars.append(Bar(bar_id, name, address, capacity, district_name, owner_id))

        self.bars = bars
        return bars

    # Sensor readings (City Council monitoring)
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
    def load_sensor_readings(self) -> list[dict[str, Any]]:
        try:
            with open(self.sensor_readings_file, "r", encoding="utf-8") as json_file:
                raw = json_file.read().strip()
                if not raw:
                    return []
                data = json.loads(raw)
        except FileNotFoundError:
            print("Sensor readings file not found")
            return []
        except json.JSONDecodeError:
            print("Sensor readings file is invalid")
            return []

        if isinstance(data, list):
            return [
                self.normalize_sensor_reading(item)
                for item in data
                if isinstance(item, dict)
            ]

        if isinstance(data, dict):
            for key in ("readings", "sensor_readings", "sensors"):
                readings = data.get(key)
                if isinstance(readings, list):
                    return [
                        self.normalize_sensor_reading(item)
                        for item in readings
                        if isinstance(item, dict)
                    ]

            flattened: list[dict[str, Any]] = []
            for key, value in data.items():
                if isinstance(value, dict):
                    item = dict(value)
                    item.setdefault("bar_id", key)
                    item.setdefault("district", key)
                    flattened.append(self.normalize_sensor_reading(item))
            return flattened

        return []

    def normalize_sensor_reading(self, reading: dict[str, Any]) -> dict[str, Any]:
        item = dict(reading)

        occupancy = item.get("occupancy")
        if self._is_number(occupancy):
            item.setdefault("people_count", occupancy)
        elif occupancy not in (None, ""):
            item.setdefault("crowd", occupancy)

        if "aqi" in item:
            item.setdefault("air_quality", item["aqi"])
            item.setdefault("aqi_value", item["aqi"])

        if "ldr" in item:
            item.setdefault("light_level", item["ldr"])
            item.setdefault("lux_value", item["ldr"])

        return item

    def _is_number(self, value: Any) -> bool:
        try:
            float(value)
            return True
        except (TypeError, ValueError):
            return False

    def load_incidents(self) -> list[dict[str, Any]]:
        try:
            with open(self.incidents_file, "r", encoding="utf-8") as json_file:
                data = json.load(json_file)
        except FileNotFoundError:
            return []
        except json.JSONDecodeError:
            print("Incident file is invalid JSON")
            return []

        incidents = data.get("incidents", []) if isinstance(data, dict) else []
        return incidents if isinstance(incidents, list) else []

    def save_incidents(self, incidents: list[dict[str, Any]]) -> bool:
        try:
            with open(self.incidents_file, "w", encoding="utf-8") as json_file:
                json.dump({"incidents": incidents}, json_file, indent=2)
            return True
        except OSError:
            print("Could not save incidents")
            return False

    def create_incident(
        self,
        bar: dict[str, Any],
        incident_type: str,
        severity: str,
        note: str = "",
    ) -> dict[str, Any]:
        incidents = self.load_incidents()
        bar_id = bar.get("id")
        incident_type = (incident_type or "General").strip()

        for incident in incidents:
            same_bar = str(incident.get("bar_id")) == str(bar_id)
            same_type = (incident.get("type") or "").strip().lower() == incident_type.lower()
            still_open = (incident.get("status") or "").strip().lower() != "resolved"
            if same_bar and same_type and still_open:
                return {
                    "ok": False,
                    "duplicate": True,
                    "message": "An open incident already exists for this venue and issue.",
                    "incident": incident,
                }

        next_id = 1
        ids = [item.get("id") for item in incidents if isinstance(item.get("id"), int)]
        if ids:
            next_id = max(ids) + 1

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        notes = []
        if note.strip():
            notes.append({
                "author_role": "City Council",
                "text": note.strip(),
                "created_at": now,
            })

        incident = {
            "id": next_id,
            "bar_id": bar_id,
            "bar_name": bar.get("name", "Unknown Bar"),
            "district": bar.get("district", ""),
            "type": incident_type,
            "severity": (severity or "Medium").strip(),
            "status": "Open",
            "assigned_role": "City Council",
            "assigned_user_id": None,
            "notes": notes,
            "capture_ids": [],
            "created_at": now,
            "resolved_at": None,
        }

        incidents.append(incident)
        if not self.save_incidents(incidents):
            return {"ok": False, "message": "Could not save incident."}

        return {"ok": True, "message": "Incident created.", "incident": incident}

    def add_incident_note(self, incident_id: int, note: str, author_role: str = "City Council") -> bool:
        note = (note or "").strip()
        if not note:
            return False

        incidents = self.load_incidents()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for incident in incidents:
            if incident.get("id") == incident_id:
                notes = incident.get("notes")
                if not isinstance(notes, list):
                    notes = []
                notes.append({
                    "author_role": author_role,
                    "text": note,
                    "created_at": now,
                })
                incident["notes"] = notes
                return self.save_incidents(incidents)
        return False

    def update_incident_status(self, incident_id: int, status: str) -> bool:
        incidents = self.load_incidents()
        normalized = (status or "Open").strip()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for incident in incidents:
            if incident.get("id") == incident_id:
                incident["status"] = normalized
                incident["resolved_at"] = now if normalized.lower() == "resolved" else None
                return self.save_incidents(incidents)
        return False

    def attach_capture_to_incident(self, incident_id: int, capture_id: str) -> bool:
        capture_id = (capture_id or "").strip()
        if not capture_id:
            return False

        incidents = self.load_incidents()
        for incident in incidents:
            if incident.get("id") == incident_id:
                capture_ids = incident.get("capture_ids")
                if not isinstance(capture_ids, list):
                    capture_ids = []
                if capture_id not in capture_ids:
                    capture_ids.append(capture_id)
                incident["capture_ids"] = capture_ids
                incident["assigned_role"] = "Police"
                return self.save_incidents(incidents)
        return False
