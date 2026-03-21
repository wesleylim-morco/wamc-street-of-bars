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

        if not user:
            messagebox.showerror("Login Error", "Invalid email or password")
            print("Invalid email or password, or fail")
            return

        role = (user.role or "").strip().lower()

        routes = {
            "customer":      "Customer",
            "city council":  "City",
            "bar owner":     "Owner",
            "police officer": "Police"
        }

        message = "\n".join([
            "Login successful.",
            "",
            f"Email: {email.strip()}",
            f"Role: {role.strip()}",
        ])
        messagebox.showinfo(title="Login Successful", message=message)

        page = routes.get(role)
        if not page:
            print(f"Unknown role: {role}")
            return
        self.app.nav.route(page)

    def register(self, username: str, email: str, password: str, confirm: str, role: str):
        result = self.app.model.create_account(username, email, password, confirm, role)

        if not result.ok:
            if result.field_errors:
                lines = [f"{k}: {v}" for k, v in result.field_errors.items()]
                messagebox.showerror("Registration Error", "\n".join(lines))

            messagebox.showerror(
                "Registration Error",
                result.form_error or "Registration failed"
            )
            return False

        message = "\n".join([
            "Account created successfully.",
            "",
            f"Name: {username.strip()}",
            f"Email: {email.strip()}",
            f"Role: {role.strip()}",
        ])
        messagebox.showinfo(title="Account Created", message=message)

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
                f"View '{name}' not registered. Registered: {list(self.app.frames.keys())}"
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
        while self.history and self.history[-1] == self.current_view:
            self.history.pop()
        if self.history:
            self.show(self.history.pop())
            return
        if fallback in self.app.frames:
            self.show(fallback)


class Controller:
    def __init__(self, root: tk.Tk, container: tk.Frame):
        self.root = root
        self.container = container
        self.model = Model()

        self.nav  = NavigationController(self)
        self.auth = AuthController(self)

        self.frames: dict[str, tk.Frame] = {}

        self._register_views()
        self.nav.show("Login")

        self.current_user: str | None = None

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
        user = self.model.current_user
        if user:
            return f"Hello Dear {user.role.title()} {user.name}"
        return "Hello Dear Guest"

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
            bars_file = os.path.join('Json Data', 'bars.json')
            with open(bars_file, "r") as f:
                data = json.load(f)
            # FIX: key is "district_name", not "name"
            return [
                d.get("district_name")
                for d in data.get("districts", [])
                if d.get("district_name")
            ]
        except Exception:
            return []

    def load_bars_by_district(self, district: str) -> list[dict]:
        """Returns bars filtered by district name."""
        return [b for b in self.load_bars_from_json() if b.get("district") == district]

    def get_sensor_data_by_district(self, district: str) -> dict:
        """
        Returns sensor readings for a district.
        FIX: keys now match the actual district names in bars.json.
        Swap placeholders with real sensor reads in Sprint 5.
        """
        placeholder = {
            "District Villaviciosa": {"crowd_density": 72, "air_quality": 45},
            "District B de DE":      {"crowd_density": 30, "air_quality": 110},
            "District Odón":         {"crowd_density": 55, "air_quality": 78},
        }
        return placeholder.get(district, {"crowd_density": 50, "air_quality": 50})