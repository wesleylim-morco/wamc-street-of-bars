from dataclasses import dataclass
import os
import json
from typing import Any, Dict, Optional

@dataclass
class Bar:
    id: Any
    name: str
    address: str
    district: str = ""  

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

class Model:
    def __init__(self):

        self.user_file = os.path.join('Json Data', 'users.json')

        self.bars: list[Bar] = []
        self.bars_file = os.path.join('Json Data', 'bars.json')

        self.bar_requests_file = os.path.join('Json Data', 'bar_requests.json') # For bar Requests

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
                if bar_id is None or not name:
                    continue
                bars.append(Bar(bar_id, name, address, district_name))

        self.bars = bars
        return bars

    #Load Bar Requesst

    def load_bar_requests(self) -> list[dict[str, Any]]:
        try:
            with open(self.bar_requests_file, "r", encoding="utf-8") as json_file:
                data = json.load(json_file)
        except FileNotFoundError:
            return []
        except json.JSONDecodeError:
            return []

        requests = data.get("requests", [])
        return requests if isinstance(requests, list) else []

    def save_bar_requests(self, requests: list[dict[str, Any]]) -> bool:
        data = {
            "requests": requests
        }

        try:
            with open(self.bar_requests_file, "w", encoding="utf-8") as json_file:
                json.dump(data, json_file, indent=2)
            return True
        except OSError:
            return False

    def create_bar_request(self, bar_name: str, district: str, description: str) -> bool:
        bar_name = (bar_name or "").strip()
        district = (district or "").strip()
        description = (description or "").strip()

        if not bar_name or not district:
            return False

        requests = self.load_bar_requests()

        new_id = 1
        if requests:
            existing_ids = [r.get("id", 0) for r in requests if isinstance(r.get("id", 0), int)]
            if existing_ids:
                new_id = max(existing_ids) + 1

        requested_by = "Guest"
        if self.current_user is not None:
            requested_by = self.current_user.name or self.current_user.email

        new_request = {
            "id": new_id,
            "requested_by": requested_by,
            "bar_name": bar_name,
            "district": district,
            "description": description,
            "status": "Pending"
        }

        requests.append(new_request)
        return self.save_bar_requests(requests)

    def update_request_status(self, request_id: int, new_status: str) -> bool:
        requests = self.load_bar_requests()

        updated = False

        for r in requests:
            if r.get("id") == request_id:
                r["status"] = new_status
                updated = True
                break

        if not updated:
            return False

        return self.save_bar_requests(requests)

    def add_bar_from_request(self, request: dict) -> bool:
        try:
            with open(self.bars_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except:
            return False

        districts = data.get("districts", [])

        target_district = request.get("district")

        for d in districts:
            if d.get("name") == target_district:
                bars = d.get("bars", [])

                new_id = 1
                if bars:
                    existing_ids = [b.get("id", 0) for b in bars]
                    new_id = max(existing_ids) + 1

                new_bar = {
                    "id": new_id,
                    "name": request.get("bar_name"),
                    "address": "Newly Approved Location"
                }

                bars.append(new_bar)
                break

        try:
            with open(self.bars_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            return True
        except:
            return False