from dataclasses import dataclass, field
import os
import json
from datetime import datetime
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
    def __init__(self, name: str, email: str, role: str,
                 approval_status: str = "Approved",
                 created_at: str = "",
                 approved_at: str = ""):
        self.name            = name
        self.email           = email
        self.role            = role                  # preserved as-is from JSON e.g. "Bar Owner"
        self.approval_status = approval_status       # "Approved" | "Pending" | "Rejected"
        self.created_at      = created_at
        self.approved_at     = approved_at


# Roles that require admin/council approval before they can log in.
# Customers are auto-approved on registration.
ROLES_REQUIRING_APPROVAL = {"bar owner", "police officer", "city council"}


class Model:
    def __init__(self):
        self.user_file  = os.path.join("Json Data", "users.json")
        self.bars_file  = os.path.join("Json Data", "bars.json")
        self.bars: list[Bar] = []
        self.current_user: User | None = None

    # ------------------------------------------------------------------
    # INTERNAL HELPERS
    # ------------------------------------------------------------------

    def _read_users(self) -> list[dict]:
        """
        Load users.json and return the list of user dicts.
        The file is a wrapped object:  { "users": [ ... ] }
        Returns an empty list on any error.
        """
        try:
            with open(self.user_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except FileNotFoundError:
            print("[Model] users.json not found — returning empty list")
            return []
        except json.JSONDecodeError:
            print("[Model] users.json is invalid JSON")
            return []

        # New format: { "users": [...] }
        if isinstance(data, dict):
            return data.get("users", [])

        # Fallback: old flat-list format [ {...}, ... ]
        if isinstance(data, list):
            return data

        return []

    def _write_users(self, users: list[dict]) -> bool:
        """
        Persist the users list back to users.json in the wrapped format.
        Returns True on success, False on failure.
        """
        try:
            os.makedirs(os.path.dirname(self.user_file), exist_ok=True)
            with open(self.user_file, "w", encoding="utf-8") as f:
                json.dump({"users": users}, f, indent=2)
            return True
        except OSError as e:
            print(f"[Model] Could not write users.json: {e}")
            return False

    # ------------------------------------------------------------------
    # AUTHENTICATION
    # ------------------------------------------------------------------

    def authenticate(self, email: str, password: str) -> User | None:
        """
        Attempt to log in with email + password.

        Returns a User on success.
        Returns None if:
          - email not found
          - password is wrong
          - account approval_status is not "Approved"
        """
        email    = (email    or "").strip().lower()
        password = (password or "").strip()

        for u in self._read_users():
            stored_email = (u.get("email") or "").strip().lower()

            if stored_email != email:
                continue

            # Email matched — now check password
            stored_password = (u.get("password") or "").strip()
            if stored_password != password:
                print("[Model] Password mismatch")
                return None

            # Check approval before letting the user through
            approval = (u.get("approval_status") or "Approved").strip()
            if approval != "Approved":
                print(f"[Model] Account not approved — status: {approval}")
                # Return a sentinel so the controller can show the right message
                return User(
                    name            = (u.get("name") or "").strip(),
                    email           = email,
                    role            = (u.get("role") or "").strip(),
                    approval_status = approval,
                    created_at      = u.get("created_at", ""),
                    approved_at     = u.get("approved_at", ""),
                )

            user = User(
                name            = (u.get("name") or "").strip(),
                email           = email,
                role            = (u.get("role") or "").strip(),
                approval_status = approval,
                created_at      = u.get("created_at", ""),
                approved_at     = u.get("approved_at", ""),
            )
            self.current_user = user
            print(f"[Model] Login OK — {user.name} ({user.role})")
            return user

        print("[Model] Email not found")
        return None

    # ------------------------------------------------------------------
    # REGISTRATION
    # ------------------------------------------------------------------

    def create_account(self, username: str, email: str,
                       password: str, confirm: str,
                       role: str) -> RegistrationResult:
        """
        Validate and persist a new user account.

        - Customers are auto-approved (approval_status = "Approved").
        - All other roles start as "Pending" and must be approved
          by a council member before they can log in.
        """
        username = (username or "").strip()
        email    = (email    or "").strip()
        password = (password or "").strip()
        confirm  = (confirm  or "").strip()
        role     = (role     or "").strip()

        # ── Field-level validation ────────────────────────────────────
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
            field_errors["role"] = "Please select a role"

        if field_errors:
            return RegistrationResult(ok=False, field_errors=field_errors)

        if password != confirm:
            return RegistrationResult(
                ok=False,
                field_errors={"confirm": "Passwords do not match"}
            )

        # ── Duplicate email check ─────────────────────────────────────
        existing_users = self._read_users()

        for u in existing_users:
            if (u.get("email") or "").strip().lower() == email.lower():
                return RegistrationResult(
                    ok=False,
                    field_errors={"email": "Email already registered"}
                )

        # ── Determine approval status ─────────────────────────────────
        # Customers are approved immediately.
        # All other roles need council approval before they can log in.
        if role.lower() == "customer":
            approval_status = "Approved"
            approved_at     = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        else:
            approval_status = "Pending"
            approved_at     = ""   # filled in when a council member approves

        # ── Build and save the new record ─────────────────────────────
        new_user: dict[str, Any] = {
            "name":            username,
            "email":           email,
            "password":        password,
            "role":            role,
            "approval_status": approval_status,
            "created_at":      datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "approved_at":     approved_at,
        }

        existing_users.append(new_user)

        if not self._write_users(existing_users):
            return RegistrationResult(
                ok=False,
                field_errors={},
                form_error="Could not save account — please try again"
            )

        return RegistrationResult(ok=True, field_errors={})

    # ------------------------------------------------------------------
    # BARS
    # ------------------------------------------------------------------

    def load_bars(self) -> list[Bar]:
        try:
            with open(self.bars_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except FileNotFoundError:
            print("[Model] bars.json not found")
            self.bars = []
            return self.bars
        except json.JSONDecodeError:
            print("[Model] bars.json is invalid JSON")
            self.bars = []
            return self.bars

        bars: list[Bar] = []

        for district in data.get("districts", []):
            district_name = district.get("district_name", "Unknown")
            for b in district.get("bars", []):
                bar_id  = b.get("bar_id")
                name    = (b.get("name")    or "").strip()
                address = (b.get("address") or "").strip()
                if bar_id is None or not name:
                    continue
                bars.append(Bar(bar_id, name, address, district_name))

        self.bars = bars
        return bars