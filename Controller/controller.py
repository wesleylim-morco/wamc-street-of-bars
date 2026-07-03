import tkinter as tk
from tkinter import messagebox
from datetime import datetime, date, time, timedelta

from Model.model import Model
from Model.police_model import PoliceModel
from Controller.police_controller import PoliceController
from Helpers.app_paths import data_path

from Views.LoginView import LoginView
from Views.RegisterView import RegisterView
from Views.CustomerView import CustomerView
from Views.BarOwnerView import BarOwnerView
from Views.CityCouncilView import CityCouncilView
from Views.PoliceOfficerView import PoliceOfficerView
from Views.CrowdednessMapView import CrowdednessMapView
from Views.HistoryView import HistoryView

class AuthController:
    def __init__(self, app):
        self.app = app

    def login(self, email:str, password:str):
        user = self.app.model.authenticate(email, password)

        if not user:
            messagebox.showerror(
                "Login Error", 
                "Invalid email or password"
            )
            print("Invalid email or password, or fail")
            return

        role = (user.role or "").strip().lower()

        routes = {
            "customer": "Customer",
            "city council": "City",
            "bar owner": "Owner",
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

    def register(self, username:str, email: str, password: str, confirm: str, role: str):
        result = self.app.model.create_account(username, email, password, confirm, role)

        if not result.ok:
            if result.field_errors:
                lines = [f"{k}: {v}" for k, v in result.field_errors.items()]
                messagebox.showerror("Registration Error", "\n".join(lines))
            elif result.form_error:
                messagebox.showerror("Registration Error", result.form_error)
            else:
                messagebox.showerror("Registration Error", "Registration failed")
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
        frame = self.app.get_frame(name)
        previous = self.app.frames.get(self.current_view) if self.current_view else None
        if previous is not None and previous is not frame and hasattr(previous, "on_hide"):
            previous.on_hide()

        frame.tkraise()
        self.current_view = name
        if hasattr(frame, "on_show"):
            frame.on_show()

    def route(self, name: str) -> None:
        name = (name or "").strip()
        if not name or not self.app.has_view(name):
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

        if self.app.has_view(fallback):
            self.show(fallback)

class Controller:
    def __init__(self, root: tk.Tk, container: tk.Frame):
        self.root = root
        self.container = container
        self.model = Model()
        self.police = PoliceController(PoliceModel(self.model))

        self.nav = NavigationController(self)
        self.auth = AuthController(self)

        self.page_classes: dict[str, type[tk.Frame]] = {}
        self.frames: dict[str, tk.Frame] = {}

        # Which venue the historical dashboard shows (None = all venues)
        self.history_bar_id = None

        self._register_views()
        self.nav.show("Login")

        self.current_user: str | None = None

    def _register_views(self) -> None:
        self.page_classes = {
            "Login": LoginView,
            "Register": RegisterView,
            "Customer": CustomerView,
            "Owner": BarOwnerView,
            "City": CityCouncilView,
            "Police": PoliceOfficerView,
            "Map": CrowdednessMapView,
            "History": HistoryView
        }

    def has_view(self, name: str) -> bool:
        return name in self.page_classes

    def get_frame(self, name: str) -> tk.Frame:
        frame = self.frames.get(name)
        if frame is not None:
            return frame

        view_cls = self.page_classes.get(name)
        if view_cls is None:
            raise KeyError(
                f"View '{name}' not registered. Registered: {list(self.page_classes.keys())}"
            )

        frame = view_cls(self.container, controller=self)
        frame.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.frames[name] = frame
        return frame

    def get_current_user(self):
        user = self.model.current_user
        if user:
            return f"Hello Dear {user.role.title()} {user.name}"
        return "Hello Dear Guest"

    def open_history(self, bar_id=None):
        """Open the shared historical dashboard.
        bar_id=None -> all venues (City Council); an id -> one venue (Bar Owner)."""
        self.history_bar_id = bar_id
        self.nav.route("History")

    def load_bars_from_json(self) -> list[dict]:
        bars = self.model.load_bars()
        items: list[dict] = []
        for b in bars:
            items.append({
                "id": b.id,
                "name": b.name,
                "address": b.address,
                "capacity": b.capacity,
                "district": b.district,
                "owner_id": b.owner_id,
            })
        return items

    def get_all_districts(self) -> list[str]:
        try:
            import json
            bars_file = data_path("bars.json")
            with open(bars_file, "r") as f:
                data = json.load(f)
            districts = [d.get("name") for d in data.get("districts", []) if d.get("name")]
            return districts
        except Exception:
            return []

    def load_bars_by_district(self, district: str) -> list[dict]:
        all_bars = self.load_bars_from_json()
        return [b for b in all_bars if b.get("district") == district]
    
    def load_bars_for_current_owner(self) -> list[dict]:
        user = self.model.current_user
        if not user:
            return []

        return [
            bar for bar in self.load_bars_from_json()
            if str(bar.get("owner_id")) == str(user.id)
        ]

    def get_sensor_data_by_district(self, district: str) -> dict:
        """Peak occupancy + air quality across the bars in a district.
        Returns a dict (previously returned a tuple, which crashed callers)."""
        bars = self.load_bars_by_district(district)
        latest = self.model.get_latest_reading_per_bar()

        occs = [latest[b["id"]]["occupancy"] for b in bars if b["id"] in latest]
        aqis = [latest[b["id"]]["aqi"] for b in bars if b["id"] in latest]

        if not occs:
            return {"crowd_density": "N/A", "air_quality": "N/A"}

        return {"crowd_density": max(occs), "air_quality": max(aqis)}

    # ---------------------------------------------------------------
    # City Council monitoring accessors
    # The view calls only these; all reading logic stays here / in Model.
    # ---------------------------------------------------------------
    @staticmethod
    def _crowd_status(pct):
        if pct is None:
            return "No data"
        if pct >= 100:
            return "Over capacity"
        if pct >= 80:
            return "High"
        if pct >= 50:
            return "Moderate"
        return "Low"

    @staticmethod
    def _air_status(aqi):
        if aqi is None:
            return "No data"
        if aqi <= 50:
            return "Good"
        if aqi <= 100:
            return "Moderate"
        return "Poor"

    def get_total_bar_count(self) -> int:
        """How many bars are registered across all districts."""
        return len(self.load_bars_from_json())

    def get_council_bar_data(self) -> list[dict]:
        """Every bar merged with its latest reading, capacity and status.
        This is what the per-bar cards render from."""
        bars = self.load_bars_from_json()
        latest = self.model.get_latest_reading_per_bar()
        caps = self.model.load_bar_capacities()

        result: list[dict] = []
        for b in bars:
            bid = b["id"]
            reading = latest.get(bid)
            cap = caps.get(bid)

            occ = reading.get("occupancy") if reading else None
            aqi = reading.get("aqi") if reading else None
            ldr = reading.get("ldr") if reading else None

            pct = round(100 * occ / cap) if (occ is not None and cap) else None

            result.append({
                **b,
                "capacity": cap,
                "occupancy": occ,
                "aqi": aqi,
                "ldr": ldr,
                "occupancy_pct": pct,
                "crowd_status": self._crowd_status(pct),
                "air_status": self._air_status(aqi),
                "has_reading": reading is not None,
            })
        return result

    def get_bar_alerts(self) -> list[dict]:
        """Bars currently over capacity or with poor air quality."""
        alerts: list[dict] = []
        for b in self.get_council_bar_data():
            pct = b["occupancy_pct"]
            aqi = b["aqi"]

            if pct is not None and pct >= 100:
                alerts.append({
                    "bar_name": b["name"],
                    "district": b["district"],
                    "type": "Overcrowding",
                    "severity": "high",
                    "message": f"{b['name']} is over capacity ({b['occupancy']}/{b['capacity']})",
                })

            if aqi is not None and aqi > 100:
                alerts.append({
                    "bar_name": b["name"],
                    "district": b["district"],
                    "type": "Air Quality",
                    "severity": "high",
                    "message": f"{b['name']} has poor air quality (AQI {aqi})",
                })
        return alerts

    def get_incidents(self) -> list[dict]:
        return self.model.load_incidents()

    def create_incident_for_bar(self, bar: dict, incident_type: str, severity: str, note: str = "") -> dict:
        return self.model.create_incident(bar, incident_type, severity, note)

    def get_incidents_for_current_owner(self) -> list[dict]:
        owned_bar_ids = {
            str(bar.get("id"))
            for bar in self.load_bars_for_current_owner()
            if bar.get("id") is not None
        }
        return [
            incident for incident in self.get_incidents()
            if str(incident.get("bar_id")) in owned_bar_ids
        ]

    def get_police_incidents(self) -> list[dict]:
        return [
            incident for incident in self.get_incidents()
            if (incident.get("status") or "").strip().lower() != "resolved"
        ]

    def add_incident_note(self, incident_id: int, note: str, author_role: str = "City Council") -> bool:
        return self.model.add_incident_note(incident_id, note, author_role)

    def update_incident_status(self, incident_id: int, status: str) -> bool:
        return self.model.update_incident_status(incident_id, status)

    def attach_capture_to_incident(self, incident_id: int, capture_id: str) -> bool:
        return self.model.attach_capture_to_incident(incident_id, capture_id)

    def get_report_data(self, days: int) -> dict:
        """Aggregate readings over the last `days` days.
        Uses PEAK (not average) so dangerous spikes aren't masked."""
        readings = self.model.get_readings_within_days(days)
        bars = {b["id"]: b for b in self.load_bars_from_json()}
        caps = self.model.load_bar_capacities()

        agg: dict[int, dict] = {}
        for r in readings:
            bid = r.get("bar_id")
            if bid is None:
                continue
            a = agg.setdefault(bid, {"peak_occupancy": 0, "peak_aqi": 0, "count": 0})
            a["peak_occupancy"] = max(a["peak_occupancy"], r.get("occupancy", 0))
            a["peak_aqi"] = max(a["peak_aqi"], r.get("aqi", 0))
            a["count"] += 1

        per_bar: list[dict] = []
        for bid, a in agg.items():
            info = bars.get(bid, {})
            per_bar.append({
                "bar_id": bid,
                "name": info.get("name", f"Bar {bid}"),
                "district": info.get("district", ""),
                "capacity": caps.get(bid),
                "peak_occupancy": a["peak_occupancy"],
                "peak_aqi": a["peak_aqi"],
                "reading_count": a["count"],
            })

        per_bar.sort(key=lambda x: x["peak_occupancy"], reverse=True)
        busiest = per_bar[0] if per_bar else None
        worst_air = max(per_bar, key=lambda x: x["peak_aqi"]) if per_bar else None

        return {
            "days": days,
            "reading_count": len(readings),
            "per_bar": per_bar,
            "busiest": busiest,
            "worst_air": worst_air,
        }

    def _report_hourly(self, days: int) -> list[dict]:
        """Average occupancy % and AQI per night-hour (18:00–02:00) over the window.
        Drives the by-hour charts."""
        readings = self.model.get_readings_within_days(days)
        caps = self.model.load_bar_capacities()

        order = [18, 19, 20, 21, 22, 23, 0, 1, 2]
        buckets = {h: {"occ_pct_sum": 0.0, "aqi_sum": 0, "n": 0} for h in order}

        for r in readings:
            ts = r.get("timestamp")
            try:
                hour = datetime.fromisoformat(ts).hour
            except (ValueError, TypeError):
                continue
            if hour not in buckets:
                continue
            cap = caps.get(r.get("bar_id"))
            if cap:
                buckets[hour]["occ_pct_sum"] += 100 * r.get("occupancy", 0) / cap
            buckets[hour]["aqi_sum"] += r.get("aqi", 0)
            buckets[hour]["n"] += 1

        hourly = []
        for h in order:
            b = buckets[h]
            n = b["n"]
            if n == 0:
                continue  # skip hours with no readings so charts have no gaps
            hourly.append({
                "hour": h,
                "avg_occupancy_pct": round(b["occ_pct_sum"] / n),
                "avg_aqi": round(b["aqi_sum"] / n),
                "count": n,
            })
        return hourly

    def get_full_report(self, days: int) -> dict:
        """Everything a report popup / export needs in one call:
        summary KPIs, per-bar peaks, and hourly averages."""
        data = self.get_report_data(days)
        return {
            "window_days": days,
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "reading_count": data["reading_count"],
            "busiest": data["busiest"],
            "worst_air": data["worst_air"],
            "per_bar": data["per_bar"],
            "hourly": self._report_hourly(days),
        }

    # Historical day-by-day view (shared: City Council = all venues,
    # Bar Owner = one venue via bar_id). One night = 18:00 -> 03:00.
    NIGHT_HOURS = [18, 19, 20, 21, 22, 23, 0, 1, 2]
    HISTORY_METRICS = {
        "occupancy": {"unit": "%",    "kind": "peak", "label": "Peak occupancy"},
        "aqi":       {"unit": " AQI", "kind": "peak", "label": "Peak air quality (AQI)"},
        "light":     {"unit": "",     "kind": "avg",  "label": "Avg lighting (LDR)"},
    }

    @staticmethod
    def _night_window(day: date):
        """A night belongs to its start date: [day 18:00, next-day 03:00]."""
        start = datetime.combine(day, time(18, 0))
        end = datetime.combine(day + timedelta(days=1), time(3, 0))
        return start, end

    def _hourly_values(self, readings, metric, caps) -> list[dict]:
        """Average value per night-hour. Occupancy is % of capacity."""
        buckets = {h: [] for h in self.NIGHT_HOURS}
        for r in readings:
            try:
                hour = datetime.fromisoformat(r["timestamp"]).hour
            except (ValueError, TypeError, KeyError):
                continue
            if hour not in buckets:
                continue
            if metric == "occupancy":
                cap = caps.get(r.get("bar_id"))
                if cap:
                    buckets[hour].append(100 * r.get("occupancy", 0) / cap)
            elif metric == "aqi":
                buckets[hour].append(r.get("aqi", 0))
            else:  # light
                buckets[hour].append(r.get("ldr", 0))

        hourly = []
        for h in self.NIGHT_HOURS:
            vals = buckets[h]
            if vals:
                hourly.append({"hour": h, "value": round(sum(vals) / len(vals))})
        return hourly

    @staticmethod
    def _headline(hourly, kind) -> int:
        if not hourly:
            return 0
        vals = [p["value"] for p in hourly]
        return max(vals) if kind == "peak" else round(sum(vals) / len(vals))

    def _night_by_venue(self, readings, metric, caps, bars_meta) -> list[dict]:
        by_bar: dict = {}
        for r in readings:
            by_bar.setdefault(r.get("bar_id"), []).append(r)

        rows = []
        for bid, rs in by_bar.items():
            meta = bars_meta.get(bid, {})
            if metric == "occupancy":
                cap = caps.get(bid) or 0
                peak = max((r.get("occupancy", 0) for r in rs), default=0)
                pct = round(100 * peak / cap) if cap else 0
                value, display, status = pct, f"{pct}%", self._crowd_status(pct)
            elif metric == "aqi":
                peak = max((r.get("aqi", 0) for r in rs), default=0)
                value, display, status = peak, f"{peak} AQI", self._air_status(peak)
            else:  # light
                vals = [r.get("ldr", 0) for r in rs]
                avg = round(sum(vals) / len(vals)) if vals else 0
                value, display, status = avg, str(avg), ""
            rows.append({
                "bar_id": bid,
                "name": meta.get("name", f"Bar {bid}"),
                "district": meta.get("district", ""),
                "value": value,
                "display": display,
                "status": status,
            })
        rows.sort(key=lambda x: x["value"], reverse=True)
        return rows

    def get_day_history(self, day: date, metric: str = "occupancy", bar_id=None) -> dict:
        cfg = self.HISTORY_METRICS.get(metric, self.HISTORY_METRICS["occupancy"])
        caps = self.model.load_bar_capacities()
        bars_meta = {b["id"]: b for b in self.load_bars_from_json()}

        start, end = self._night_window(day)
        readings = self.model.get_readings_between(start, end, bar_id)
        hourly = self._hourly_values(readings, metric, caps)
        headline = self._headline(hourly, cfg["kind"])

        prev_day = day - timedelta(days=1)
        pstart, pend = self._night_window(prev_day)
        prev_readings = self.model.get_readings_between(pstart, pend, bar_id)
        hourly_prev = self._hourly_values(prev_readings, metric, caps)
        prev_headline = self._headline(hourly_prev, cfg["kind"])

        change = (headline - prev_headline) if hourly_prev else None

        return {
            "date": day.isoformat(),
            "date_label": day.strftime("%a %d %b"),
            "prev_label": prev_day.strftime("%a %d %b"),
            "metric": metric,
            "unit": cfg["unit"],
            "headline": headline,
            "headline_kind": cfg["kind"],
            "headline_label": cfg["label"],
            "change": change,
            "hourly": hourly,
            "hourly_prev": hourly_prev,
            "by_venue": self._night_by_venue(readings, metric, caps, bars_meta),
            "has_data": bool(hourly),
        }

    def get_available_date_range(self):
        times = []
        for r in self.model.load_readings():
            try:
                times.append(datetime.fromisoformat(r["timestamp"]))
            except (ValueError, TypeError, KeyError):
                continue
        if not times:
            today = date.today()
            return today, today

        def night_date(dt):
            return dt.date() if dt.hour >= 18 else (dt.date() - timedelta(days=1))

        return night_date(min(times)), night_date(max(times))

    def _night_headline(self, day: date, metric: str, bar_id, caps):
        """The single headline value for one night (peak occ%/aqi, or avg light),
        or None if that night has no data. One point per day for range views."""
        start, end = self._night_window(day)
        readings = self.model.get_readings_between(start, end, bar_id)
        hourly = self._hourly_values(readings, metric, caps)
        if not hourly:
            return None
        return self._headline(hourly, self.HISTORY_METRICS[metric]["kind"])

    def get_range_history(self, end_day: date, granularity: str,
                          metric: str = "occupancy", bar_id=None) -> dict:
        """Week (7 nights) or Month (30 nights) view: one point per night.
        Reuses the same night logic as the Day view, just bucketed by day."""
        cfg = self.HISTORY_METRICS.get(metric, self.HISTORY_METRICS["occupancy"])
        caps = self.model.load_bar_capacities()
        bars_meta = {b["id"]: b for b in self.load_bars_from_json()}

        if granularity == "week":
            # Calendar week Mon - Sun containing the anchor day
            monday = end_day - timedelta(days=end_day.weekday())
            days = [monday + timedelta(days=i) for i in range(7)]
            axis = [d.strftime("%a") for d in days]            # Mon, Tue, ... Sun
        else:
            # Last 30 nights, numbered sequentially 1..30 (thinned so it's readable)
            days = [end_day - timedelta(days=i) for i in range(29, -1, -1)]
            axis = [str(i + 1) if (i == 0 or (i + 1) % 5 == 0) else ""
                    for i in range(len(days))]

        values = [self._night_headline(d, metric, bar_id, caps) for d in days]
        span = len(days)
        prev_days = [d - timedelta(days=span) for d in days]
        prev_values = [self._night_headline(d, metric, bar_id, caps) for d in prev_days]

        present = [v for v in values if v is not None]
        prev_present = [v for v in prev_values if v is not None]
        if cfg["kind"] == "peak":
            headline = max(present) if present else 0
            prev_headline = max(prev_present) if prev_present else 0
        else:
            headline = round(sum(present) / len(present)) if present else 0
            prev_headline = round(sum(prev_present) / len(prev_present)) if prev_present else 0
        change = (headline - prev_headline) if prev_present else None

        ws, _ = self._night_window(days[0])
        _, we = self._night_window(days[-1])
        window_readings = self.model.get_readings_between(ws, we, bar_id)
        by_venue = self._night_by_venue(window_readings, metric, caps, bars_meta)

        return {
            "granularity": granularity,
            "metric": metric,
            "unit": cfg["unit"],
            "headline": headline,
            "headline_label": cfg["label"],
            "change": change,
            "axis": axis,
            "primary": values,
            "prev": prev_values,
            "period_label": f"{days[0].strftime('%d %b')} – {days[-1].strftime('%d %b')}",
            "prev_label": "previous " + ("week" if granularity == "week" else "month"),
            "by_venue": by_venue,
            "has_data": bool(present),
        }
    def get_sensor_data_for_bar(self, bar_id, district: str = "") -> dict:
        bar_id_text = str(bar_id)

        readings = self.model.load_sensor_readings()
        matches = [
            reading for reading in readings
            if str(reading.get("bar_id", "")) == bar_id_text
        ]

        if matches:
            return max(matches, key=lambda reading: str(reading.get("timestamp", "")))

        district_text = (district or "").strip().lower()
        district_matches = [
            reading for reading in readings
            if district_text and str(reading.get("district", "")).strip().lower() == district_text
        ]

        if district_matches:
            return max(district_matches, key=lambda reading: str(reading.get("timestamp", "")))

        return {}
