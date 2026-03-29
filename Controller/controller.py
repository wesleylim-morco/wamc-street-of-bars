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
            return False

        role = (user.role or "").strip().lower()

        routes = {
            "customer": "Customer",
            "bar_owner": "Owner",
            "city_council": "City",
            "officer": "Police",
        }

        page = routes.get(role)
        if not page:
            messagebox.showerror("Routing Error", f"Unknown role: {user.role}")
            return False

        message = "\n".join([
            "Login successful.",
            "",
            f"Email: {user.email}",
            f"Role: {user.role.replace('_', ' ').title()}",
        ])
        messagebox.showinfo("Login Successful", message)

        self.app.nav.route(page)
        return True

    def register(self, username: str, email: str, password: str, confirm: str, role: str):
        role_map = {
            "Customer": "customer",
            "Officer": "officer",
            "City": "city_council",
            "Bar Owner": "bar_owner",
            "customer": "customer",
            "officer": "officer",
            "city": "city_council",
            "bar owner": "bar_owner",
        }

        db_role = role_map.get((role or "").strip(), "")

        result = self.app.model.create_account(username, email, password, confirm, db_role)

        if not result.ok:
            if result.field_errors:
                lines = [f"{k}: {v}" for k, v in result.field_errors.items()]
                messagebox.showerror("Registration Error", "\n".join(lines))
                return False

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
        messagebox.showinfo("Account Created", message)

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

        self.nav = NavigationController(self)
        self.auth = AuthController(self)

        self.frames: dict[str, tk.Frame] = {}

        self._register_views()
        self.nav.show("Login")

    def _register_views(self) -> None:
        pages = {
            "Login": LoginView,
            "Register": RegisterView,
            "Customer": CustomerView,
            "Owner": BarOwnerView,
            "City": CityCouncilView,
            "Police": PoliceOfficerView,
            "Map": CrowdednessMapView,
        }

        for name, view_cls in pages.items():
            frame = view_cls(self.container, controller=self)
            frame.place(relx=0, rely=0, relwidth=1, relheight=1)
            self.frames[name] = frame

    def get_current_user(self):
        user = self.model.current_user
        if user:
            pretty_role = (user.role or "").replace("_", " ").title()
            return f"Hello Dear {pretty_role} {user.name}"
        return "Hello Dear Guest"

    # --------------------------------------------------
    # Bars
    # --------------------------------------------------
    def load_bars(self) -> list[dict]:
        bars = self.model.load_bars()
        return [
            {
                "id": b.id,
                "name": b.name,
                "address": b.address,
                "district": b.district,
            }
            for b in bars
        ]

    def load_bars_from_json(self) -> list[dict]:
        return self.load_bars()

    def get_all_districts(self) -> list[str]:
        return self.model.get_all_districts()

    def load_bars_by_district(self, district: str) -> list[dict]:
        if not district or district == "All":
            return self.load_bars()
        all_bars = self.load_bars()
        return [b for b in all_bars if b.get("district") == district]

    def get_sensor_data_by_district(self, district: str) -> dict:
        placeholder = {
            "District A": {"crowd_density": 72, "air_quality": 45},
            "District B": {"crowd_density": 30, "air_quality": 110},
            "District C": {"crowd_density": 55, "air_quality": 78},
        }
        return placeholder.get(district, {"crowd_density": "N/A", "air_quality": "N/A"})

    # --------------------------------------------------
    # Bar Owner
    # --------------------------------------------------
    def load_sensors_per_bar(self):
        return self.model.get_all_sensors()

    def load_bar_sensor_data(self, bar_id):
        return self.model.get_bar_sensor_data(bar_id)

    def get_bar_by_owner(self) -> list[dict]:
        user = self.model.current_user
        if not user:
            return []
        return self.model.get_bar_by_owner(user.email)

    def get_bar_sensor_data_for_owner(self) -> list[dict]:
        """Returns list of {bar, sensors} dicts for every bar owned by the current user."""
        bars = self.get_bar_by_owner()
        result = []
        for bar in bars:
            sensor_data = self.model.get_bar_sensor_data(bar["bar_id"])
            result.append({"bar": bar, "sensors": sensor_data})
        return result

    # --------------------------------------------------
    # Map
    # --------------------------------------------------
    def load_bars_for_map(self) -> list[dict]:
        user = self.model.current_user
        if not user:
            return []

        role = (user.role or "").strip().lower()

        if role == "bar_owner":
            bars = self.model.get_bar_by_owner(user.email)
            if not bars:
                return []
            owned_ids = {b["bar_id"] for b in bars}
            all_bars = self.model.get_bars_for_map()
            return [b for b in all_bars if b["bar_id"] in owned_ids]

        return self.model.get_bars_for_map()

    def get_bar_with_sensor_data(self, bar_id: str) -> dict:
        bar_data = self.model.get_bar_sensor_data(bar_id)
        all_bars = self.model.get_bars_for_map()
        for b in all_bars:
            if b["bar_id"] == bar_id:
                bar_data["capacity"] = b["capacity"]
                bar_data["people_count"] = b["people_count"]
                break
        return bar_data

    # --------------------------------------------------
    # Police
    # --------------------------------------------------
    def get_police_stats(self) -> dict:
        return self.model.get_police_stats()

    def get_police_cameras(self) -> list[dict]:
        return self.model.get_police_cameras()

    def get_active_alerts(self) -> list[dict]:
        return self.model.get_active_alerts()