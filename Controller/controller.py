import tkinter as tk
from tkinter import messagebox

from Model.model import Model

from Views.LoginView import LoginView
from Views.RegisterView import RegisterView
from Views.CustomerView import CustomerView
from Views.BarOwnerView import BarOwnerView
from Views.CityCouncilView import CityCouncilView
from Views.PoliceOfficerView import PoliceOfficerView
from Views.CrowdednessMapView import CrowdednessMapView


class AuthController:
    def __init__(self, app):
        self.app = app

    def login(self, email: str, password: str):
        user = self.app.model.authenticate(email, password)

        # No user returned at all: email not found or wrong password
        if not user:
            messagebox.showerror("Login Error", "Invalid email or password")
            return

        # User returned but account is not yet approved
        if user.approval_status != "Approved":
            status = user.approval_status  # "Pending" or "Rejected"

            if status == "Pending":
                messagebox.showwarning(
                    "Account Pending",
                    f"Your account is awaiting approval by the city council.\n\n"
                    f"You will be able to log in once your account is approved."
                )
            elif status == "Rejected":
                messagebox.showerror(
                    "Account Rejected",
                    "Your account application has been rejected.\n\n"
                    "Please contact the city council for more information."
                )
            else:
                messagebox.showerror(
                    "Access Denied",
                    f"Your account status is '{status}'. Please contact support."
                )
            # Do NOT set current_user or navigate : block here
            return

        # Approved : route to the correct view
        # Role is stored in title case e.g. "Bar Owner", "Police Officer"
        # .lower() normalises it for the routes dict
        role = (user.role or "").strip().lower()

        routes = {
            "customer":       "Customer",
            "city council":   "City",
            "bar owner":      "Owner",
            "police officer": "Police",
        }

        page = routes.get(role)
        if not page:
            messagebox.showerror("Login Error", f"Unknown role: '{user.role}'")
            print(f"[Auth] Unknown role after login: '{role}'")
            return

        messagebox.showinfo(
            "Login Successful",
            f"Welcome back, {user.name}!\n\nRole: {user.role}"
        )
        self.app.nav.route(page)

    def register(self, username: str, email: str,
                 password: str, confirm: str, role: str):

        result = self.app.model.create_account(
            username, email, password, confirm, role
        )

        if not result.ok:
            # Show field errors if any (validation failures)
            if result.field_errors:
                lines = [f"• {v}" for v in result.field_errors.values()]
                messagebox.showerror("Registration Error", "\n".join(lines))
                return False

            # Show form-level error (e.g. file write failure)
            if result.form_error:
                messagebox.showerror("Registration Error", result.form_error)
            return False

        # Success — message depends on whether the role needs approval
        role_lower = role.strip().lower()
        needs_approval = role_lower != "customer"

        if needs_approval:
            messagebox.showinfo(
                "Registration Submitted",
                f"Account created for {username.strip()}.\n\n"
                f"Your role ({role.strip()}) requires approval by the city council "
                f"before you can log in.\n\n"
                f"You will be notified once your account is approved."
            )
        else:
            messagebox.showinfo(
                "Account Created",
                f"Welcome, {username.strip()}!\n\n"
                f"Your customer account is ready. You can now log in."
            )

        self.app.nav.route("Login")
        return True


class NavigationController:
    def __init__(self, app):
        self.app = app
        self.current_view: str | None = None
        self.history: list[str] = []

    def show(self, name: str) -> None:
        frame = self.app.frames.get(name)
        if frame is None:
            raise KeyError(
                f"View '{name}' not registered. "
                f"Registered views: {list(self.app.frames.keys())}"
            )
        frame.tkraise()
        if hasattr(frame, "on_show"):
            frame.on_show()
        self.current_view = name

    def route(self, name: str) -> None:
        name = (name or "").strip()
        if not name or name not in self.app.frames:
            return
        if self.current_view and self.current_view != name:
            self.history.append(self.current_view)
        self.show(name)

    def go_back(self, fallback: str = "Customer") -> None:
        # Pop stale duplicates off the top
        while self.history and self.history[-1] == self.current_view:
            self.history.pop()
        if self.history:
            self.show(self.history.pop())
            return
        if fallback in self.app.frames:
            self.show(fallback)


class Controller:
    def __init__(self, root: tk.Tk, container: tk.Frame):
        self.root      = root
        self.container = container
        self.model     = Model()

        self.nav  = NavigationController(self)
        self.auth = AuthController(self)

        self.frames: dict[str, tk.Frame] = {}

        self._register_views()
        self.nav.show("Login")

    def _register_views(self) -> None:
        pages = {
            "Login":    LoginView,
            "Register": RegisterView,
            "Customer": CustomerView,
            "Owner":    BarOwnerView,
            "City":     CityCouncilView,
            "Police":   PoliceOfficerView,
            "Map":      CrowdednessMapView,
        }
        for name, view_cls in pages.items():
            frame = view_cls(self.container, controller=self)
            frame.place(relx=0, rely=0, relwidth=1, relheight=1)
            self.frames[name] = frame

    def get_current_user(self) -> str:
        """Returns a greeting string for display in views."""
        user = self.model.current_user
        if user:
            return f"Hello Dear {user.role.title()} {user.name}"
        return "Hello Dear Guest"

    # ------------------------------------------------------------------
    # BAR / DISTRICT HELPERS  (unchanged from original)
    # ------------------------------------------------------------------

    def load_bars_from_json(self) -> list[dict]:
        bars = self.model.load_bars()
        return [
            {
                "id":       b.id,
                "name":     b.name,
                "address":  b.address,
                "district": b.district,
            }
            for b in bars
        ]

    def get_all_districts(self) -> list[str]:
        """Returns district names in order from bars.json."""
        import json, os
        try:
            with open(os.path.join("Json Data", "bars.json"), "r") as f:
                data = json.load(f)
            return [
                d.get("district_name")
                for d in data.get("districts", [])
                if d.get("district_name")
            ]
        except Exception:
            return []

    def load_bars_by_district(self, district: str) -> list[dict]:
        """Returns bars filtered by district name."""
        return [
            b for b in self.load_bars_from_json()
            if b.get("district") == district
        ]

    def get_sensor_data_by_district(self, district: str) -> dict:
        """
        Returns sensor readings for a district.
        Placeholder values — replace with real sensor reads in Sprint 5.
        """
        placeholder = {
            "District Villaviciosa": {"crowd_density": 72, "air_quality": 45},
            "District B de DE":      {"crowd_density": 30, "air_quality": 110},
            "District Odón":         {"crowd_density": 55, "air_quality": 78},
        }
        return placeholder.get(district, {"crowd_density": 50, "air_quality": 50})