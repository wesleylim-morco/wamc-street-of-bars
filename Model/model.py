from dataclasses import dataclass
import os
import json
from typing import Any, Dict, Optional

class LanguageModel:
    """Loads and caches translation strings from Json Data/languages.json."""

    def __init__(self, base_dir: str | None = None):
        if base_dir is None:
            base_dir = os.path.dirname(os.path.dirname(__file__))
        self.base_dir = base_dir
        self.lang_file = os.path.join(base_dir, "Json Data", "languages.json")
        self._cache: dict | None = None

    def load(self) -> dict:
        if self._cache is not None:
            return self._cache

        try:
            with open(self.lang_file, "r", encoding="utf-8") as f:
                self._cache = json.load(f)
        except Exception as e:
            print(f"Failed to load translations from {self.lang_file}: {e}")
            self._cache = {}
        return self._cache

    def get(self, lang: str, section: str, key: str, default: str = "", area: str | None = None) -> str:
        section_data = self.get_section(lang, section, area)
        return section_data.get(key, default)

    def get_section(self, lang: str, section: str, area: str | None = None) -> dict:
        data = self.load()
        section_data = data.get(lang, {}).get(section, {})
        if area:
            section_data = section_data.get(area, {})
        return section_data or {}

@dataclass
class Bar:
    id: Any
    name: str
    address: str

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

        self.current_user: User | None = None
        self.languages = LanguageModel()

    def get_translation(self, lang: str, section: str, key: str, default: str = "", area: str | None = None) -> str:
        return self.languages.get(lang, section, key, default, area)

    def get_translations_section(self, lang: str, section: str, area: str | None = None) -> dict:
        return self.languages.get_section(lang, section, area)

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
        
        raw_bars = data.get("bars", [])
        bars: list[Bar] = []
        
        for b in raw_bars:
            bar_id = b.get("id")
            name = (b.get("name" )or "").strip()
            address = (b.get("address") or "").strip()

            if bar_id is None or not name:
                continue
            bars.append(Bar(bar_id, name, address))
        self.bars = bars
        return bars