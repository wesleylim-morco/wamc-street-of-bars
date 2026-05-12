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
from Views.ReportView import ReportView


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

        report_all = ReportView(self.container, controller=self, days=0)
        report_all.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.frames["ReportAll"] = report_all

        report7 = ReportView(self.container, controller=self, days=7)
        report7.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.frames["Report7"] = report7

    def get_current_user(self):
        user = self.model.current_user
        if user:
            pretty_role = (user.role or "").replace("_", " ").title()
            return f"Hello Dear {pretty_role} {user.name}"
        return "Hello Dear Guest"

    def get_current_user_district(self) -> str:
        user = self.model.current_user
        if user and hasattr(user, "district"):
            return user.district or ""
        return ""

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
            "Downtown": {"crowd_density": 72, "air_quality": 45},
            "Financial District": {"crowd_density": 30, "air_quality": 110},
            "Riverside": {"crowd_density": 55, "air_quality": 78},
        }
        return placeholder.get(district, {"crowd_density": "N/A", "air_quality": "N/A"})

    # --------------------------------------------------
    # Requests
    # --------------------------------------------------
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

        district_id = self.model.get_district_id_by_name(district_name)
        if not district_id:
            return False, "Selected district was not found."

        success = self.model.create_bar_request(
            customer_email=user.email,
            bar_name=bar_name,
            bar_address=bar_address,
            license_type=license_type,
            district_id=district_id,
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
        detail = getattr(self.model.bar_model, "last_error", None)
        if detail:
            return False, f"Could not approve request. DB error: {detail}"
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

        return self.model.create_transfer_request(
            current_owner_email=user.email,
            new_owner_email=new_owner_email,
        )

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

        return self.model.create_update_request(
            owner_email=user.email,
            new_name=new_name,
            new_address=new_address,
            new_capacity=new_capacity,
            reason=reason,
        )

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

    # --------------------------------------------------
    # City Council Reports
    # --------------------------------------------------
    def _occupancy_label_to_pct(self, label: str) -> int:
        mapping = {
            "empty": 10,
            "quiet": 30,
            "moderate": 50,
            "busy": 70,
            "packed": 90,
        }
        return mapping.get((label or "").strip().lower(), 0)

    def _get_report_rows(self, days: int, district: str) -> list[dict]:
        if not district:
            return []
        return self.model.get_report_rows(district, days)

    def report_get_summary(self, days: int, district: str):
        rows = self._get_report_rows(days, district)

        bar_ids = set()
        total_readings = len(rows)
        occupancy_sum = 0
        occupancy_count = 0
        air_sum = 0
        air_count = 0

        hour_buckets = {}
        per_bar_avg = {}

        for row in rows:
            bar_id = row.get("bar_id")
            bar_name = row.get("bar_name") or "N/A"
            ts = row.get("timestamp")
            occupancy_pct = self._occupancy_label_to_pct(row.get("occupancy_label"))
            air_quality = row.get("air_quality")

            if bar_id is not None:
                bar_ids.add(bar_id)

            if occupancy_pct > 0:
                occupancy_sum += occupancy_pct
                occupancy_count += 1

                hour = ts.hour if ts else None
                if hour is not None:
                    if hour not in hour_buckets:
                        hour_buckets[hour] = {"sum": 0, "count": 0}
                    hour_buckets[hour]["sum"] += occupancy_pct
                    hour_buckets[hour]["count"] += 1

                if bar_name not in per_bar_avg:
                    per_bar_avg[bar_name] = {"sum": 0, "count": 0}
                per_bar_avg[bar_name]["sum"] += occupancy_pct
                per_bar_avg[bar_name]["count"] += 1

            if air_quality is not None:
                air_sum += int(air_quality)
                air_count += 1

        avg_occupancy = round(occupancy_sum / occupancy_count) if occupancy_count else 0
        avg_air_quality = round(air_sum / air_count) if air_count else 0

        peak_hour = "N/A"
        best_hour_avg = -1
        for hour, info in hour_buckets.items():
            if info["count"] == 0:
                continue
            avg = info["sum"] / info["count"]
            if avg > best_hour_avg:
                best_hour_avg = avg
                peak_hour = f"{hour:02d}:00"

        busiest_bar = "N/A"
        best_bar_avg = -1
        for bar_name, info in per_bar_avg.items():
            if info["count"] == 0:
                continue
            avg = info["sum"] / info["count"]
            if avg > best_bar_avg:
                best_bar_avg = avg
                busiest_bar = bar_name

        return {
            "total_bars": len(bar_ids),
            "total_readings": total_readings,
            "avg_occupancy_pct": avg_occupancy,
            "avg_air_quality": avg_air_quality,
            "peak_hour": peak_hour,
            "busiest_bar": busiest_bar,
        }

    def report_get_bar_stats(self, days: int, district: str):
        rows = self._get_report_rows(days, district)

        grouped = {}

        for row in rows:
            bar_id = row.get("bar_id")
            bar_name = row.get("bar_name") or "N/A"
            district_name = row.get("district") or district
            occupancy_label = (row.get("occupancy_label") or "").strip().lower()
            occupancy_pct = self._occupancy_label_to_pct(occupancy_label)
            air_quality = row.get("air_quality")

            if bar_id not in grouped:
                grouped[bar_id] = {
                    "bar_name": bar_name,
                    "district": district_name,
                    "total_readings": 0,
                    "occupancy_sum": 0,
                    "occupancy_count": 0,
                    "air_sum": 0,
                    "air_count": 0,
                    "peak_occupancy_value": 0,
                    "peak_occupancy_label": "N/A",
                }

            g = grouped[bar_id]
            g["total_readings"] += 1

            if occupancy_pct > 0:
                g["occupancy_sum"] += occupancy_pct
                g["occupancy_count"] += 1
                if occupancy_pct > g["peak_occupancy_value"]:
                    g["peak_occupancy_value"] = occupancy_pct
                    g["peak_occupancy_label"] = occupancy_label

            if air_quality is not None:
                aq = int(air_quality)
                g["air_sum"] += aq
                g["air_count"] += 1

        result = []

        for _, g in grouped.items():
            avg_occ = round(g["occupancy_sum"] / g["occupancy_count"]) if g["occupancy_count"] else 0
            avg_aq = round(g["air_sum"] / g["air_count"]) if g["air_count"] else 0

            result.append({
                "bar_name": g["bar_name"],
                "district": g["district"],
                "total_readings": g["total_readings"],
                "avg_occupancy_pct": avg_occ,
                "avg_air_quality": avg_aq,
                "peak_occupancy": g["peak_occupancy_label"],
            })

        result.sort(key=lambda x: x["bar_name"].lower())
        return result

    def report_get_hourly_trend(self, days: int, district: str):
        rows = self._get_report_rows(days, district)

        buckets = {}
        for hour in range(24):
            buckets[hour] = {"sum": 0, "count": 0}

        for row in rows:
            ts = row.get("timestamp")
            if ts is None:
                continue

            occupancy_pct = self._occupancy_label_to_pct(row.get("occupancy_label"))
            if occupancy_pct == 0:
                continue

            hour = ts.hour
            buckets[hour]["sum"] += occupancy_pct
            buckets[hour]["count"] += 1

        result = []
        for hour in range(24):
            info = buckets[hour]
            avg = round(info["sum"] / info["count"]) if info["count"] else 0
            result.append({
                "hour": hour,
                "avg_pct": avg,
            })

        return result

    def report_get_district_stats(self, days: int, district: str):
        summary = self.report_get_summary(days, district)
        return [{
            "district": district or "N/A",
            "bar_count": summary["total_bars"],
            "total_readings": summary["total_readings"],
            "avg_occupancy_pct": summary["avg_occupancy_pct"],
        }]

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

    def get_police_all_cameras(self) -> list[dict]:
        return self.police_model.get_all_cameras()

    def get_police_recent_captures(self, limit: int = 10) -> list[dict]:
        return self.police_model.get_recent_captures(limit)

    def police_take_picture(self, sensor_id: str) -> dict:
        return self.police_model.take_picture(sensor_id)
