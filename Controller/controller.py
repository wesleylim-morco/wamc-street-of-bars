import tkinter as tk
from tkinter import messagebox


VALID_SENSOR_TYPES = {"air quality", "ldr", "distance", "camera"}


class AuthController:
    def __init__(self, app):
        self.app = app

    def login(self, email: str, password: str):
        user = self.app.model.authenticate(email, password)

        if not user:
            messagebox.showerror(
                self.app.t("common", "login_error_title", default="Login Error"),
                self.app.t("common", "login_error_message", default="Invalid email or password")
            )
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

        message = self.app.t(
            "common",
            "login_success_message",
            default="Login successful.\n\nEmail: {email}\nRole: {role}"
        ).format(
            email=user.email,
            role=user.role.replace("_", " ").title()
        )
        messagebox.showinfo(
            self.app.t("common", "login_success_title", default="Login Successful"),
            message
        )

        self.app.nav.route(page)
        return True

    def register(self, username: str, email: str, password: str, confirm: str, role: str):
        db_role = "customer"

        result = self.app.model.create_account(username, email, password, confirm, db_role)

        if not result.ok:
            if result.field_errors:
                lines = [f"{k}: {v}" for k, v in result.field_errors.items()]
                messagebox.showerror("Registration Error", "\n".join(lines))
                return False

            messagebox.showerror(
                self.app.t("common", "registration_error_title", default="Registration Error"),
                result.form_error or self.app.t("common", "registration_error_message", default="Registration failed")
            )
            return False

        message = self.app.t(
            "common",
            "account_created_message",
            default="Account created successfully.\n\nName: {name}\nEmail: {email}\nRole: {role}"
        ).format(
            name=username.strip(),
            email=email.strip(),
            role="Customer"
        )
        messagebox.showinfo(
            self.app.t("common", "account_created_title", default="Account Created"),
            message
        )

        self.app.nav.route("Login")
        return True


class NavigationController:
    def __init__(self, app):
        self.app = app
        self.current_view: str | None = None
        self.history: list[str] = []

    def show(self, name: str) -> None:
        if self.current_view:
            current_frame = self.app.frames.get(self.current_view)
            if current_frame and hasattr(current_frame, "on_hide"):
                current_frame.on_hide()

        frame = self.app.ensure_view(name)
        if frame is None:
            raise KeyError(
                f"View '{name}' not registered. Registered: {self.app.available_views()}"
            )

        frame.tkraise()

        if hasattr(frame, "on_show"):
            frame.on_show()

        self.current_view = name

    def route(self, name: str) -> None:
        name = (name or "").strip()
        if not name or not self.app.can_route(name):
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

        if self.app.can_route(fallback):
            self.show(fallback)


class Controller:
    def __init__(self, root: tk.Tk, container: tk.Frame):
        from Model.model import Model
        from Model.police_model import PoliceModel
        from Model.message_model import MessageModel

        self.root = root
        self.container = container
        self.model = Model()

        self.police_model = PoliceModel()
        self.message_model = MessageModel()

        self.nav = NavigationController(self)
        self.auth = AuthController(self)

        self.frames: dict[str, tk.Frame] = {}
        self._view_specs = {
            "Login": ("Views.LoginView", "LoginView", {}),
            "Register": ("Views.RegisterView", "RegisterView", {}),
            "Customer": ("Views.CustomerView", "CustomerView", {}),
            "Owner": ("Views.BarOwnerView", "BarOwnerView", {}),
            "City": ("Views.CityCouncilView", "CityCouncilView", {}),
            "Police": ("Views.PoliceOfficerView", "PoliceOfficerView", {}),
            "Map": ("Views.CrowdednessMapView", "CrowdednessMapView", {}),
            "ReportAll": ("Views.ReportView", "ReportView", {"days": 0}),
            "Report7": ("Views.ReportView", "ReportView", {"days": 7}),
        }
        self.lang = "en"

        self._register_views()
        self.nav.show("Login")

    def _register_views(self) -> None:
        self.ensure_view("Login")

    def available_views(self) -> list[str]:
        return list(self._view_specs.keys())

    def can_route(self, name: str) -> bool:
        return name in self.frames or name in self._view_specs

    def _resolve_view_class(self, spec):
        if len(spec) == 2:
            return spec[0], spec[1]

        module_name, class_name, kwargs = spec
        module = __import__(module_name, fromlist=[class_name])
        return getattr(module, class_name), kwargs

    def ensure_view(self, name: str):
        if name in self.frames:
            return self.frames[name]

        spec = self._view_specs.get(name)
        if spec is None:
            return None

        view_cls, kwargs = self._resolve_view_class(spec)
        frame = view_cls(self.container, controller=self, **kwargs)
        frame.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.frames[name] = frame
        return frame

    def get_current_user(self):
        user = self.model.current_user
        if user:
            pretty_role = (user.role or "").replace("_", " ").title()
            role_lookup = {
                "customer": "Customer",
                "bar_owner": "Bar Owner",
                "city_council": "City Council",
                "officer": "Police Officer",
            }
            canonical_role = role_lookup.get((user.role or "").strip().lower(), pretty_role)
            # Try to get translated role from signup section role_options
            translations = self.model.language_model.translations
            if self.lang in translations and "signup" in translations[self.lang]:
                role_options = translations[self.lang]["signup"].get("role_options", [])
                en_role_options = translations.get("en", {}).get("signup", {}).get("role_options", [])
                try:
                    en_index = en_role_options.index(canonical_role)
                    if en_index < len(role_options):
                        pretty_role = role_options[en_index]
                except (ValueError, IndexError):
                    pass
            return self.t(
                "common",
                "hello_user",
                default=f"Hello Dear {pretty_role} {user.name}",
                area=None
            ).format(role=pretty_role, name=user.name)
        return self.t("common", "hello_guest", default="Hello Guest")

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

    def get_districts_detailed(self) -> list[dict]:
        return self.model.get_districts_detailed()

    def create_district(self, name: str, min_x: int, max_x: int, min_y: int, max_y: int) -> dict:
        return self.model.create_district(name, min_x, max_x, min_y, max_y)

    def load_bars_by_district(self, district: str) -> list[dict]:
        if not district or district == "All":
            return self.load_bars()
        all_bars = self.load_bars()
        return [b for b in all_bars if b.get("district") == district]

    # --------------------------------------------------
    # Requests
    # --------------------------------------------------
    def _validate_sensor_items(self, sensors):
        cleaned = []
        for sensor in sensors or []:
            sensor_type = (sensor.get("sensor_type") or "").strip().lower()
            location = (sensor.get("location") or "").strip()

            if sensor_type == "air_quality":
                sensor_type = "air quality"

            if sensor_type not in VALID_SENSOR_TYPES:
                return None, "Please choose a valid sensor type."

            if not location:
                return None, "Please enter a location for every sensor."

            cleaned.append({
                "sensor_type": sensor_type,
                "location": location,
            })

        if not cleaned:
            return None, "Please add at least one sensor."

        return cleaned, None

    def submit_bar_request(self, data):
        bar_name = data.get("bar_name", "").strip()
        bar_address = data.get("bar_address", "").strip()
        license_type = data.get("license_type", "").strip()
        district_name = data.get("district", "").strip()
        sensors, sensor_error = self._validate_sensor_items(data.get("sensors"))

        if not bar_name or not bar_address or not license_type or not district_name:
            return False, "Please fill in all fields."

        if sensor_error:
            return False, sensor_error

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
            sensors=sensors,
        )

        if success:
            return True, "Request submitted successfully."
        return False, "Could not submit request."

    def get_pending_bar_requests(self):
        user = self.model.current_user
        if not user:
            return []
        return self.model.get_pending_bar_requests(user.email)

    def approve_bar_request(self, request_id):
        user = self.model.current_user
        if not user:
            return False, "No logged-in user found."

        success = self.model.approve_bar_request(request_id, user.email)
        if success:
            return True, "Request approved successfully."
        detail = getattr(self.model.requests_model, "last_error", None)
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
        user = self.model.current_user
        if not user:
            return []
        return self.model.get_pending_transfer_requests(user.email)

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

    def get_owned_bars(self) -> list[dict]:
        """Return all bars owned by the current user."""
        user = self.model.current_user
        if not user:
            return []
        return self.model.get_bar_by_owner(user.email)

    def get_bar_info_for_owner(self, bar_id=None) -> dict | None:
        """Return bar fields + current sensors for the given bar_id (or first owned bar)."""
        user = self.model.current_user
        if not user:
            return None
        bars = self.model.get_bar_by_owner(user.email)
        if not bars:
            return None
        if bar_id is not None:
            bar = next((b for b in bars if b["bar_id"] == bar_id), None)
        else:
            bar = bars[0]
        if not bar:
            return None
        sensors = self.model.get_sensors_by_bar(bar["bar_id"])
        return {"bar": bar, "sensors": sensors}

    def submit_update_request(self, bar_id, new_name, new_address, new_capacity, reason,
                              license_type=None, sensors_to_add=None, sensors_to_remove=None):
        user = self.model.current_user
        if not user:
            return False, "No logged-in user found."

        validated_add = []
        for s in (sensors_to_add or []):
            sensor_type = (s.get("sensor_type") or "").strip().lower()
            if sensor_type == "air_quality":
                sensor_type = "air quality"
            if sensor_type not in VALID_SENSOR_TYPES:
                return False, f"Invalid sensor type: {sensor_type}"
            location = (s.get("location") or "").strip()
            if not location:
                return False, "Each new sensor needs a location."
            validated_add.append({"sensor_type": sensor_type, "location": location})

        return self.model.create_update_request(
            owner_email=user.email,
            bar_id=bar_id,
            new_name=new_name,
            new_address=new_address,
            new_capacity=new_capacity,
            reason=reason,
            license_type=license_type,
            sensors_to_add=validated_add,
            sensors_to_remove=sensors_to_remove or [],
        )

    def get_pending_update_requests(self):
        user = self.model.current_user
        if not user:
            return []
        return self.model.get_pending_update_requests(user.email)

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

    def get_owned_bars_for_delete(self):
        user = self.model.current_user
        if not user:
            return []
        return self.model.get_owned_bars_for_delete(user.email)

    def submit_delete_request(self, bar_id, reason):
        user = self.model.current_user
        if not user:
            return False, "No logged-in user found."

        if not bar_id:
            return False, "Please select a bar."

        return self.model.create_delete_request(
            owner_email=user.email,
            bar_id=bar_id,
            reason=(reason or "").strip(),
        )

    def get_pending_delete_requests(self):
        user = self.model.current_user
        if not user:
            return []
        return self.model.get_pending_delete_requests(user.email)

    def approve_delete_request(self, delete_id):
        user = self.model.current_user
        if not user:
            return False, "No logged-in user found."

        success = self.model.approve_delete_request(delete_id, user.email)
        if success:
            return True, "Delete request approved successfully."
        return False, "Could not approve delete request."

    def reject_delete_request(self, delete_id):
        user = self.model.current_user
        if not user:
            return False, "No logged-in user found."

        success = self.model.reject_delete_request(delete_id, user.email)
        if success:
            return True, "Delete request rejected successfully."
        return False, "Could not reject delete request."

    def submit_sensor_add_request(self, sensors):
        sensor_items, sensor_error = self._validate_sensor_items(sensors)
        if sensor_error:
            return False, sensor_error

        user = self.model.current_user
        if not user:
            return False, "No logged-in user found."

        return self.model.create_sensor_add_request(
            owner_email=user.email,
            sensors=sensor_items,
        )

    def get_pending_sensor_add_requests(self):
        user = self.model.current_user
        if not user:
            return []
        return self.model.get_pending_sensor_add_requests(user.email)

    def approve_sensor_add_request(self, sensor_request_id):
        user = self.model.current_user
        if not user:
            return False, "No logged-in user found."

        success = self.model.approve_sensor_add_request(sensor_request_id, user.email)
        if success:
            return True, "Sensor request approved successfully."
        return False, "Could not approve sensor request."

    def reject_sensor_add_request(self, sensor_request_id):
        user = self.model.current_user
        if not user:
            return False, "No logged-in user found."

        success = self.model.reject_sensor_add_request(sensor_request_id, user.email)
        if success:
            return True, "Sensor request rejected successfully."
        return False, "Could not reject sensor request."

    def get_police_transfer_choices(self):
        user = self.model.current_user
        if not user:
            return {"current_assignments": [], "target_stations": []}

        if (user.role or "").strip().lower() != "officer":
            return {"current_assignments": [], "target_stations": []}

        return self.model.get_police_transfer_choices(user.email)

    def submit_police_transfer_request(self, source_station_id, target_station_id, reason):
        user = self.model.current_user
        if not user:
            return False, "No logged-in user found."

        if (user.role or "").strip().lower() != "officer":
            return False, "Only police officers can request district transfers."

        return self.model.create_police_transfer_request(
            officer_email=user.email,
            source_station_id=source_station_id,
            target_station_id=target_station_id,
            reason=(reason or "").strip(),
        )

    def get_pending_police_transfer_requests(self):
        user = self.model.current_user
        if not user:
            return []

        if (user.role or "").strip().lower() != "city_council":
            return []

        return self.model.get_pending_police_transfer_requests(user.email)

    def approve_police_transfer_request(self, police_transfer_id):
        user = self.model.current_user
        if not user:
            return False, "No logged-in user found."

        if (user.role or "").strip().lower() != "city_council":
            return False, "Only city council users can approve police transfers."

        success = self.model.approve_police_transfer_request(
            police_transfer_id,
            user.email,
        )
        if success:
            return True, "Police transfer request approved successfully."
        return False, "Could not approve police transfer request."

    def reject_police_transfer_request(self, police_transfer_id):
        user = self.model.current_user
        if not user:
            return False, "No logged-in user found."

        if (user.role or "").strip().lower() != "city_council":
            return False, "Only city council users can reject police transfers."

        success = self.model.reject_police_transfer_request(
            police_transfer_id,
            user.email,
        )
        if success:
            return True, "Police transfer request rejected successfully."
        return False, "Could not reject police transfer request."

    # --------------------------------------------------
    # Translations
    # --------------------------------------------------
    def t(self, section: str, key: str, default: str = "", area: str | None = None) -> str:
        return self.model.get_translation(self.lang, section, key, default, area)

    def get_section_strings(self, section: str, area: str | None = None) -> dict:
        return self.model.get_translations_section(self.lang, section, area)

    def set_language(self, lang: str) -> None:
        supported = self.model.language_model.available_languages()
        if lang not in supported:
            return
        self.lang = lang
        current_view = self.nav.current_view
        frame = self.frames.get(current_view)
        if frame is None:
            return

        if hasattr(frame, "set_language"):
            frame.set_language(lang)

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
        districts = [d.strip() for d in district.split(",") if d.strip()]
        rows = []
        for d in districts:
            rows.extend(self.model.get_report_rows(d, days))
        return rows

    def report_get_summary(self, days: int, district: str):
        from Model.bar_model import adc_to_aqi, aqi_category

        rows = self._get_report_rows(days, district)

        bar_ids = set()
        total_readings = len(rows)
        occupancy_sum = 0
        occupancy_count = 0
        peak_aqi = 0
        aqi_count = 0
        hour_buckets = {}
        per_bar_occ: dict[str, dict] = {}
        bar_capacities: dict = {}
        for b in self.model.load_bars():
            bar_capacities[b.name] = getattr(b, "capacity", 160) or 160

        for row in rows:
            bar_id = row.get("bar_id")
            bar_name = row.get("bar_name") or "N/A"
            ts = row.get("timestamp")
            occupancy_pct = self._occupancy_label_to_pct(row.get("occupancy_label"))
            air_quality_raw = row.get("air_quality")
            aqi = adc_to_aqi(air_quality_raw) if air_quality_raw is not None else None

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

                norm_pct = occupancy_pct / 100
                if bar_name not in per_bar_occ:
                    per_bar_occ[bar_name] = {"sum_norm": 0, "count": 0}
                per_bar_occ[bar_name]["sum_norm"] += norm_pct
                per_bar_occ[bar_name]["count"] += 1

            if aqi is not None:
                if aqi > peak_aqi:
                    peak_aqi = aqi
                aqi_count += 1

        avg_occupancy = round(occupancy_sum / occupancy_count) if occupancy_count else 0
        peak_aqi_label, peak_aqi_color = aqi_category(peak_aqi) if aqi_count else ("N/A", "#a0aec0")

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
        best_norm = -1
        for bar_name, info in per_bar_occ.items():
            if info["count"] == 0:
                continue
            avg_norm = info["sum_norm"] / info["count"]
            if avg_norm > best_norm:
                best_norm = avg_norm
                busiest_bar = bar_name

        return {
            "total_bars": len(bar_ids),
            "total_readings": total_readings,
            "avg_occupancy_pct": avg_occupancy,
            "peak_aqi": peak_aqi,
            "peak_aqi_label": peak_aqi_label,
            "peak_aqi_color": peak_aqi_color,
            "peak_hour": peak_hour,
            "busiest_bar": busiest_bar,
        }

    def report_get_bar_stats(self, days: int, district: str):
        from Model.bar_model import adc_to_aqi, aqi_category

        rows = self._get_report_rows(days, district)

        bar_cap_map: dict[str, int] = {}
        for b in self.model.load_bars():
            bar_cap_map[b.name] = getattr(b, "capacity", 160) or 160

        grouped = {}

        for row in rows:
            bar_id = row.get("bar_id")
            bar_name = row.get("bar_name") or "N/A"
            district_name = row.get("district") or district
            occupancy_label = (row.get("occupancy_label") or "").strip().lower()
            occupancy_pct = self._occupancy_label_to_pct(occupancy_label)
            air_quality_raw = row.get("air_quality")
            aqi = adc_to_aqi(air_quality_raw) if air_quality_raw is not None else None

            if bar_id not in grouped:
                grouped[bar_id] = {
                    "bar_name": bar_name,
                    "district": district_name,
                    "capacity": bar_cap_map.get(bar_name, 160),
                    "total_readings": 0,
                    "occupancy_sum": 0,
                    "occupancy_count": 0,
                    "peak_aqi": 0,
                    "aqi_count": 0,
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

            if aqi is not None:
                if aqi > g["peak_aqi"]:
                    g["peak_aqi"] = aqi
                g["aqi_count"] += 1

        result = []
        for _, g in grouped.items():
            avg_occ = round(g["occupancy_sum"] / g["occupancy_count"]) if g["occupancy_count"] else 0
            peak_aqi = g["peak_aqi"] if g["aqi_count"] else 0
            peak_aqi_label, peak_aqi_color = aqi_category(peak_aqi)

            result.append({
                "bar_name": g["bar_name"],
                "district": g["district"],
                "capacity": g["capacity"],
                "total_readings": g["total_readings"],
                "avg_occupancy_pct": avg_occ,
                "peak_aqi": peak_aqi,
                "peak_aqi_label": peak_aqi_label,
                "peak_aqi_color": peak_aqi_color,
                "peak_occupancy": g["peak_occupancy_label"],
            })

        result.sort(key=lambda x: x["bar_name"].lower())
        return result

    def report_get_hourly_trend(self, days: int, district: str):
        from Model.bar_model import BAR_OPEN_HOURS
        rows = self._get_report_rows(days, district)

        night_hours = sorted(BAR_OPEN_HOURS)
        buckets = {h: {"sum": 0, "count": 0} for h in night_hours}

        for row in rows:
            ts = row.get("timestamp")
            if ts is None:
                continue
            hour = ts.hour
            if hour not in buckets:
                continue
            occupancy_pct = self._occupancy_label_to_pct(row.get("occupancy_label"))
            if occupancy_pct == 0:
                continue
            buckets[hour]["sum"] += occupancy_pct
            buckets[hour]["count"] += 1

        display_order = list(range(18, 24)) + list(range(0, 4))
        result = []
        for hour in display_order:
            info = buckets[hour]
            avg = round(info["sum"] / info["count"]) if info["count"] else 0
            result.append({"hour": hour, "avg_pct": avg})
        return result

    def report_get_district_stats(self, days: int, district: str):
        summary = self.report_get_summary(days, district)
        bar_stats = self.report_get_bar_stats(days, district)

        peak_bar_pct = max((b["avg_occupancy_pct"] for b in bar_stats), default=0)
        peak_bar_name = next(
            (b["bar_name"] for b in bar_stats if b["avg_occupancy_pct"] == peak_bar_pct),
            "N/A"
        )

        return [{
            "district": district.replace(",", " · ") if district else "N/A",
            "bar_count": summary["total_bars"],
            "total_readings": summary["total_readings"],
            "avg_occupancy_pct": summary["avg_occupancy_pct"],
            "peak_occupancy_pct": peak_bar_pct,
            "peak_bar_name": peak_bar_name,
        }]

    # Bar Owner - LIVE DATA ONLY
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
        if not bars:
            return []

        # The current sensor model reads from the shared latest sensor pool, so
        # fetching it once avoids repeating the same database work per owned bar.
        shared_sensor_data = self.model.get_bar_sensor_data(bars[0]["bar_id"])
        return [
            {
                "bar": bar,
                "sensors": {
                    **shared_sensor_data,
                    "capacity": bar.get("capacity") or shared_sensor_data.get("capacity"),
                },
            }
            for bar in bars
        ]

    # Map
    def load_bars_for_map(self) -> list[dict]:
        user = self.model.current_user
        if not user:
            return []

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

    # Police
    def get_police_stats(self) -> dict:
        return self.police_model.get_stats()

    def get_police_bars_by_district(self) -> list[dict]:
        return self.police_model.get_bars_by_district()

    def get_police_cameras(self) -> list[dict]:
        return self.model.get_police_cameras()

    def get_active_alerts(self) -> list[dict]:
        return self.model.get_active_alerts()

    def get_police_all_cameras(self) -> list[dict]:
        user = self.model.current_user
        if not user:
            return []
        districts = [d.strip() for d in (user.district or "").split(",") if d.strip()]
        cameras = self.police_model.get_all_cameras()
        if not districts:
            return cameras
        return [c for c in cameras if c["district_name"] in districts]

    def get_police_recent_captures(self, limit: int = 10) -> list[dict]:
        user = self.model.current_user
        if not user:
            return []
        districts = [d.strip() for d in (user.district or "").split(",") if d.strip()]
        captures = self.police_model.get_recent_captures(limit)
        if not districts:
            return captures
        return [c for c in captures if c["district_name"] in districts]

    def police_take_picture(self, sensor_id: str) -> dict:
        return self.police_model.take_picture(sensor_id)

    def create_police_account(self, username: str, email: str, password: str, confirm: str) -> dict:
        user = self.model.current_user
        if not user:
            return {"ok": False, "error": "No logged-in user found."}

        if (user.role or "").strip().lower() != "officer":
            return {"ok": False, "error": "Only police officers can create officer accounts."}

        return self.police_model.create_officer_account(
            creator_email=user.email,
            username=username,
            email=email,
            password=password,
            confirm=confirm,
        )

    def get_city_council_choices(self) -> list[dict]:
        user = self.model.current_user
        if not user:
            return []

        if (user.role or "").strip().lower() != "city_council":
            return []

        return self.model.get_city_council_choices()

    def create_city_council_account(
        self,
        username: str,
        email: str,
        password: str,
        confirm: str,
        council_ids,
    ) -> dict:
        user = self.model.current_user
        if not user:
            return {"ok": False, "error": "No logged-in user found."}

        if (user.role or "").strip().lower() != "city_council":
            return {
                "ok": False,
                "error": "Only city council users can create city council accounts.",
            }

        return self.model.create_city_council_account(
            username=username,
            email=email,
            password=password,
            confirm=confirm,
            council_ids=council_ids,
        )

    # Messaging
    def get_inbox(self) -> list[dict]:
        user = self.model.current_user
        if not user:
            return []
        return self.message_model.get_inbox(user.email)

    def get_sent_messages(self) -> list[dict]:
        user = self.model.current_user
        if not user:
            return []
        return self.message_model.get_sent(user.email)

    def send_message(self, receiver_email: str, subject: str, body: str) -> dict:
        user = self.model.current_user
        if not user:
            return {"ok": False, "error": "Not logged in."}
        return self.message_model.send_message(user.email, receiver_email, subject, body)

    def mark_message_read(self, message_id: int) -> None:
        self.message_model.mark_as_read(message_id)

    def delete_message(self, message_id: int) -> dict:
        user = self.model.current_user
        if not user:
            return {"ok": False, "error": "Not logged in."}
        return self.message_model.delete_message(message_id, user.email)

    def get_unread_count(self) -> int:
        user = self.model.current_user
        if not user:
            return 0
        return self.message_model.get_unread_count(user.email)

    def get_message_recipients(self) -> list[dict]:
        user = self.model.current_user
        if not user:
            return []
        return self.message_model.get_recipients_for_role(user.role)
