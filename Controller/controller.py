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

        self.app.nav.route("City")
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
        # Starter Page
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


    def submit_bar_request(self, data):
        bar_name = data.get("bar_name", "").strip()
        bar_address = data.get("bar_address", "").strip()
        license_type = data.get("license_type", "").strip()
        district_name = data.get("district", "").strip()

        if not bar_name or not bar_address or not license_type or not district_name:
            return False, "Please fill in all fields."

        user = self.model.current_user
        if not user:
            return False, "No logged-in user found."

        customer_email = user.email

        district_id = self.model.get_district_id_by_name(district_name)
        if not district_id:
            return False, "Selected district was not found."

        success = self.model.create_bar_request(
            customer_email=customer_email,
            bar_name=bar_name,
            bar_address=bar_address,
            license_type=license_type,
            district_id=district_id
        )

        if success:
            return True, "Request submitted successfully."
        return False, "Could not submit request."

    def get_pending_bar_requests(self):
        return self.model.get_pending_bar_requests()

    def approve_bar_request(self, request_id):
        user = self.model.current_user
        if not user:
            return False, "No logged-in user found."

        success = self.model.approve_bar_request(request_id, user.email)
        if success:
            return True, "Request approved successfully."
        return False, "Could not approve request."

    def reject_bar_request(self, request_id):
        user = self.model.current_user
        if not user:
            return False, "No logged-in user found."

        success = self.model.reject_bar_request(request_id, user.email)
        if success:
            return True, "Request rejected successfully."
        return False, "Could not reject request."

    def submit_bar_transfer_request(self, new_owner_email):
        new_owner_email = (new_owner_email or "").strip()

        if not new_owner_email:
            return False, "Please enter an email."

        user = self.model.current_user
        if not user:
            return False, "No logged-in user found."

        success, message = self.model.create_transfer_request(
            current_owner_email=user.email,
            new_owner_email=new_owner_email
        )
        return success, message

    def get_pending_transfer_requests(self):
        return self.model.get_pending_transfer_requests()

    def approve_transfer_request(self, transfer_id):
        user = self.model.current_user
        if not user:
            return False, "No logged-in user found."

        success = self.model.approve_transfer_request(transfer_id, user.email)
        if success:
            return True, "Transfer request approved successfully."
        return False, "Could not approve transfer request."

    def reject_transfer_request(self, transfer_id):
        user = self.model.current_user
        if not user:
            return False, "No logged-in user found."

        success = self.model.reject_transfer_request(transfer_id, user.email)
        if success:
            return True, "Transfer request rejected successfully."
        return False, "Could not reject transfer request."

    def submit_update_request(self, new_name, new_address, new_capacity, reason):
        user = self.model.current_user
        if not user:
            return False, "No logged-in user found."

        success, message = self.model.create_update_request(
            owner_email=user.email,
            new_name=new_name,
            new_address=new_address,
            new_capacity=new_capacity,
            reason=reason
        )

        return success, message

    def get_pending_update_requests(self):
        return self.model.get_pending_update_requests()

    def approve_update_request(self, update_id):
        user = self.model.current_user
        if not user:
            return False, "No logged-in user found."

        success = self.model.approve_update_request(update_id, user.email)

        if success:
            return True, "Update request approved successfully."
        return False, "Could not approve update request."

    def reject_update_request(self, update_id):
        user = self.model.current_user
        if not user:
            return False, "No logged-in user found."

        success = self.model.reject_update_request(update_id, user.email)

        if success:
            return True, "Update request rejected successfully."
        return False, "Could not reject update request."




