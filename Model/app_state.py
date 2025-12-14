import json
import os
from typing import Dict, Optional, Dict, Callable, List
from datetime import datetime
import random
from dataclasses import dataclass

from dataclasses import dataclass, field


@dataclass
class RegistrationResult:
    ok: bool
    field_errors: Dict[str, str] = field(default_factory=dict)
    form_error: Optional[str] = None

class User:
    def __init__(self, email: str, name: str, role: str):
        self.email = email
        self.name = name
        self.role = (role or "").strip().lower()

@dataclass
class LDR:
    value: int = 50
    dusk_threshold: int = 30
    lights_on: bool = False

    def compute(self):
        self.lights_on = self.value <= self.dusk_threshold

@dataclass
class AirQuality:
    value: int = 60
    warn_threshold: int = 100
    alert_threshold: int = 150
    status: str = "Fresh"

    def compute(self):
        if self.value >= self.alert_threshold:
            self.status = "URGENT – Ventilate now!"
        elif self.value >= self.warn_threshold:
            self.status = "Open windows / ventilation recommended"
        else:
            self.status = "Fresh"


# Camera used by Bar Owners to report terrace/venue crowd statistics
@dataclass
class BarCamera:
    crowd_count: int = 10
    incident_flag: bool = False

    @property
    def alert(self):
        return self.incident_flag or self.crowd_count > 100
    
class Alert:
    def __init__(self, alert_id: int, alert_type: str, camera_id: int,
                 message: str, timestamp: str):
        self.alert_id = alert_id
        self.alert_type = alert_type
        self.camera_id = camera_id
        self.message = message
        self.timestamp = timestamp

# Camera used by Police view / surveillance. Contains metadata and alert flag
@dataclass
class PoliceCamera:
    camera_id: int
    name: str
    location: str
    address: str
    is_active: bool = True
    has_alert: bool = False


# Central application state and business logic
class AppModel:

    def __init__(self, json_dir: str | None = None):
        base = os.path.dirname(os.path.abspath(__file__))

        workspace_root = os.path.dirname(base)

        default_dir = os.path.join(workspace_root, "Json Data")

        self.json_dir = json_dir or default_dir

        self.current_user: User | None = None

        self.oberservers: List[Callable] = []

                # Load User Data
        raw_users = self._load_json("test_users.json") or []
        self.users = self.load_users(raw_users)

        # Load unified bar data from a single JSON file
        master = self._load_json("bars_all.json") or {}
        self.crowd_levels = master.get("crowd_levels", {}) or {}
        all_bars = master.get("bars", []) or []

        self.bars = []
        self.cityCouncil = []
        self.mapBars = []

        for idx, entry in enumerate(all_bars):
            if not isinstance(entry, dict):
                continue

            name = entry.get("name", f"Bar #{idx+1}")
            address = entry.get("address", "")

            # ---- CUSTOMER VIEW BARS (always create one) ----
            # Base defaults so CustomerView never crashes on missing keys
            base_bar = {
                "name": name,
                "address": address,
                # status panel
                "status": "Unknown",
                "status_icon": "",
                "status_color": "#4a5568",
                # traffic section
                "traffic_avg": "N/A",
                "traffic_width": 0,
                "traffic_desc": "",
                # air quality section
                "air_quality": "N/A",
                "air_width": 0,
                "air_desc": "",
            }

            dashboard = entry.get("dashboard")
            if isinstance(dashboard, dict):
                # Overlay real dashboard data when it exists
                base_bar.update(dashboard)

            # Every JSON bar becomes visible in the Customer view
            self.bars.append(base_bar)

            # ---- CITY COUNCIL DATA ----
            city_council = entry.get("city_council")
            if isinstance(city_council, dict):
                cc_bar = {"name": name, "address": address}
                cc_bar.update(city_council)

                # Reuse dashboard visual hints when available
                if isinstance(dashboard, dict):
                    for k in ("status_color", "status_icon", "status"):
                        if k in dashboard and k not in cc_bar:
                            cc_bar.setdefault(k, dashboard[k])

                # Normalize status string
                if "status" in cc_bar:
                    cc_bar["status"] = str(cc_bar["status"]).strip().lower()

                self.cityCouncil.append(cc_bar)

            # ---- MAP DATA ----
            map_info = entry.get("map")
            if isinstance(map_info, dict):
                map_bar = {"name": name}
                map_bar.update(map_info)
                self.mapBars.append(map_bar)

        # Keeper of last update time for map view
        self.last_update = datetime.now()

        # Normalize mapBars to ensure they have required fields for display
        self._normalize_map_bars()


        # Load sensor log
        self.sensor_log = self.load_sensor_log()

        # Bar Owner
        self.ldr = LDR()
        self.air = AirQuality()
        self.cam = BarCamera()
        self.observers: List[Callable[[], None]] = []
        self.ldr.compute()
        self.air.compute()
        # Ensure surveillance/camera defaults are initialized for police view
        try:
            self.initialize_default_data()
        except Exception:
            # Defensive: ensure attributes exist even if initialization fails
            self.cameras = getattr(self, 'cameras', [])
            self.alerts = getattr(self, 'alerts', [])
            self.selected_camera = getattr(self, 'selected_camera', None)

        # Police Officer

        
    # Generic JSON Loader
    def _load_json(self, filename: str):
        path = os.path.join(self.json_dir, filename)
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"[Error] File not found: {path}")
            return []
        except json.JSONDecodeError:
            print(f"[Error] Could not decode JSON in: {path}")
            return []
        except Exception as exc:
            print(f"[Error] Unexpected error loading JSON {path}: {exc}")
            return []

    # Users
    def load_users(self, raw: list | None = None):
        """Convert a raw list of user dicts into User objects.

        If `raw` is None, an empty list is returned.
        """
        users: list[User] = []
        raw = raw or []
        for u in raw:
            name = str(u.get("name", ""))
            email = str(u.get("email", "")).strip()
            password = str(u.get("password", ""))
            role = str(u.get("role", ""))

            user = User(email=email, name=name, role=role)
            # attach password as an attribute (not ideal for production)
            setattr(user, "password", password)
            users.append(user)
        return users

    def _save_json(self, filename: str, data) -> None:
        path = os.path.join(self.json_dir, filename)
        try:
            os.makedirs(self.json_dir, exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception as exc:
            print(f"[Error] Could not save JSON {path}: {exc}")

    def register_user(self, form: dict) -> RegistrationResult:
        """Register a new user.

        form: {name, email, password, confirm, role}
        Returns RegistrationResult with field_errors/form_error on failure.
        """
        name = (form.get("name") or "").strip()
        email = (form.get("email") or "").strip()
        password = form.get("password") or ""
        confirm = form.get("confirm") or ""
        role = (form.get("role") or "").strip()
        # Normalize role names chosen from UI to canonical stored values
        role_norm = role.lower()
        role_map = {
            "police officer": "police",
            "police": "police",
            "bar owner": "bar owner",
            "city council": "city council",
            "customer": "customer"
        }
        role_canonical = role_map.get(role_norm, role_norm)

        field_errors: Dict[str, str] = {}

        if not name:
            field_errors["name"] = "Name is required"

        if not email or "@" not in email:
            field_errors["email"] = "A valid email is required"

        if any((getattr(u, "email", "").strip().lower() == email.lower()) for u in self.users):
            field_errors["email"] = "Email already registered"

        if not password or len(password) < 4:
            field_errors["password"] = "Password must be at least 4 characters"

        if password != confirm:
            field_errors["confirm"] = "Passwords do not match"

        if role in ("", "Select Role"):
            field_errors["role"] = "Please select a role"

        if field_errors:
            return RegistrationResult(ok=False, field_errors=field_errors)

        # Create and persist the user (store canonical role)
        user = User(email=email, name=name, role=role_canonical)
        setattr(user, "password", password)
        self.users.append(user)

        # Persist to test_users.json in the json_dir
        raw = []
        for u in self.users:
            raw.append({
                "name": getattr(u, "name", ""),
                "email": getattr(u, "email", ""),
                "password": getattr(u, "password", ""),
                "role": getattr(u, "role", "")
            })

        try:
            self._save_json("test_users.json", raw)
        except Exception as exc:
            return RegistrationResult(ok=False, field_errors={}, form_error=f"Could not save user: {exc}")

        return RegistrationResult(ok=True)

    def authenticate(self, email: str, password: str):
        email = (email or "").strip()
        password = password or ""
        for u in self.users:
            if getattr(u, "email", "") == email and getattr(u, "password", "") == password:
                self.current_user = u
                return u
        return None
    
    # Bar Data
    def refresh_from_json(self):
        # Reload from unified bars_all.json instead of test_bars.json
        master = self._load_json("bars_all.json") or {}
        all_bars = master.get("bars", []) or []

        self.bars = []

        for entry in all_bars:
            if not isinstance(entry, dict):
                continue

            name = entry.get("name")
            address = entry.get("address", "")

            dashboard = entry.get("dashboard")
            if isinstance(dashboard, dict):
                bar = {"name": name, "address": address}
                bar.update(dashboard)
                self.bars.append(bar)

        return self.bars


    # Map Data

    # Ensure each mapBar has required fields like current_occupancy for map display.
    def _normalize_map_bars(self):
        for idx, bar in enumerate(self.mapBars):
            if not isinstance(bar, dict):
                continue
            # Ensure id exists
            bar.setdefault('id', idx)
            # Ensure occupancy fields (randomly initialized from 0 to capacity)
            capacity = bar.get('capacity', 100)
            if 'current_occupancy' not in bar:
                bar['current_occupancy'] = random.randint(0, int(capacity * 0.8))
            bar.setdefault('previous_occupancy', max(0, bar['current_occupancy'] - 5))
            # Ensure other fields (as proportions for CityCouncilView)
            bar.setdefault('occupancy', bar['current_occupancy'] / capacity if capacity > 0 else 0)
            bar.setdefault('noise_level', int(40 + (bar['occupancy'] * 50)))
            # Ensure other fields
            bar.setdefault('last_checkin', datetime.now())
            bar.setdefault('wait_time', 0)

    def load_crowd_levels_from_json(self):
        master = self._load_json("bars_all.json") or {}
        self.crowd_levels = master.get('crowd_levels', {}) or {}

    def load_map_bars_from_json(self):
        master = self._load_json("bars_all.json") or {}
        all_bars = master.get("bars", []) or []

        self.mapBars = []
        for entry in all_bars:
            if not isinstance(entry, dict):
                continue
            name = entry.get("name")
            map_info = entry.get("map")
            if isinstance(map_info, dict):
                bar = {"name": name}
                bar.update(map_info)
                self.mapBars.append(bar)

        self._normalize_map_bars()


    def get_crowd_levels(self, percentage):
        if percentage < 20:
            return 'empty'
        elif percentage < 40:
            return 'quiet'
        elif percentage < 60:
            return 'moderate'
        elif percentage < 80:
            return 'busy'
        return 'packed'
    
    def get_trend(self, current, previous):
        diff = current - previous
        if diff > 5:
            return 'up'
        if diff < -5:
            return 'down'
        return 'stable'
    
    def occupancy_percentage(self, bar):
        return (bar['current_occupancy'] / bar['capacity']) * 100
    
    # Return bars sorted by occupancy percentage, highest first.
    def sorted_bars_by_occupancy(self):
        bars = getattr(self, 'mapBars', []) or []
        try:
            return sorted(
                bars,
                key=lambda b: (b.get('current_occupancy', 0) / b.get('capacity', 1)) if b.get('capacity', 1) > 0 else 0,
                reverse=True
            )
        except Exception:
            return list(bars)
    
    def get_all_bars(self):
        return self.bars
    
    # Return the city council bars derived from `bars_all.json` (always unified source).
    def load_city_bars(self):
        
        bars = getattr(self, "cityCouncil", []) or []

        # Normalize CC bars to have required display fields
        for idx, bar in enumerate(bars):
            if not isinstance(bar, dict):
                continue
            bar.setdefault("id", idx)
            # Derive occupancy from distance if necessary (compat with older code)
            distance = bar.get("distance", 3.0)
            occupancy = max(0, min(1.0, (5.0 - distance) / 5.0))
            bar.setdefault("occupancy", occupancy)
            bar.setdefault("noise_level", int(40 + occupancy * 50))
            bar.setdefault("current_occupancy", int(occupancy * 100))
            bar.setdefault("previous_occupancy", max(0, bar["current_occupancy"] - 5))
            bar.setdefault("capacity", 100)

            # Ensure status normalized
            if "status" in bar:
                bar["status"] = str(bar["status"]).strip().lower()
            else:
                bar.setdefault("status", "normal")

        return bars
    
    # Update bar occupancy and status based on time-of-day patterns.
    def update_bars(self):
        
        bars = getattr(self, 'mapBars', []) or []
        for bar in bars:
            try:
                hour = datetime.now().hour
                peak_multiplier = 1.3 if 20 <= hour <= 23 else 1.1 if 17 <= hour < 20 else 0.7
                change = (random.random() - 0.5) * 20 * peak_multiplier
                new_occupancy = max(0, min(bar.get('capacity', 100), bar.get('current_occupancy', 0) + change))
                bar['previous_occupancy'] = bar.get('current_occupancy', 0)
                bar['current_occupancy'] = int(new_occupancy)
                bar['last_checkin'] = datetime.now()
                bar['wait_time'] = random.randint(0, 30) if new_occupancy > bar.get('capacity', 100) * 0.7 else 0
            except Exception:
                pass

        self.last_update = datetime.now()
        return self.last_update
    
    # City Council Data
    def attach(self, observer: Callable):
        self.observers.append(observer)

    def notify(self):
        for observer in self.oberservers:
            observer()

    def refresh_data(self):
        self.data = self.load_data()
        self.notify()
    
    def get_bars(self, filter_status=None) -> List[Dict]: #optionally filtered by status
        bars = self.data.get('bars', [])
        if filter_status:
            return [b for b in bars if b.get('status') == filter_status]
        return bars
    
    def get_statistics(self) -> Dict:
        bars = self.get_bars()
        return {
            'total': len(bars),
            'alerts': len([b for b in bars if b.get('status') == 'alert']),
            'warnings': len([b for b in bars if b.get('status') == 'warning']),
            'normal': len([b for b in bars if b.get('status') == 'normal'])
        }
    
    def get_occupancy_category(self, occupancy: float) -> str:
        if occupancy < 0.4:
            return "Low"
        elif occupancy < 0.7:
            return "Medium"
        else:
            return "High"
    
    def get_noise_level_category(self, noise_level: float) -> str:
        if noise_level < 40:
            return "Low"
        elif noise_level < 70:
            return "Medium"
        else:
            return "High"
    
    def get_light_level_category(self, light_level: float) -> str:
        if light_level < 40:
            return "Low"
        elif light_level < 70:
            return "Medium"
        else:
            return "High"
    
    def get_distance_category(self, distance: float) -> str:
        if distance < 2:
            return "Critical"
        elif distance < 4:
            return "Moderate"
        else:
            return "Safe"

    def check_for_alerts(self, data):
        """
        Checks the given data for any readings that exceed safe thresholds.
        
        :param data: The list of sensor readings (e.g., from CC_barsData.json).
        :return: A list of alert dictionaries, or an empty list if none.
        """
        ALERTS_THRESHOLD = {
            "noise": 85,  # dB
            "temperature": 30 # Celsius
        }
        
        alerts = []
        for record in data:
            bar_id = record.get('id')
            bar_name = record.get('name', 'Unknown Location')
            noise = record.get('noise_level', 0)
            temp = record.get('temperature', 0)

            if noise > ALERTS_THRESHOLD["noise"]:
                alerts.append({
                    "id": f"{bar_id}_noise",
                    "location": bar_name,
                    "type": "Noise Violation",
                    "value": f"{noise} dB (>{ALERTS_THRESHOLD['noise']} dB)",
                    "acknowledged": False
                })

            if temp > ALERTS_THRESHOLD["temperature"]:
                alerts.append({
                    "id": f"{bar_id}_temp",
                    "location": bar_name,
                    "type": "Temperature Violation",
                    "value": f"{temp}°C (>{ALERTS_THRESHOLD['temperature']}°C)",
                    "acknowledged": False
                })
                
        return alerts

    # Sensor log helpers
    def load_sensor_log(self):
        """Load the sensor_log.json file and return the parsed list.

        The file is expected to be a list of timestamped readings and events.
        """
        data = self._load_json("sensor_log.json") or []
        # Ensure we return a list always
        if isinstance(data, list):
            return data
        # Some sensors might store data inside a dict e.g., {'logs': [...]}
        if isinstance(data, dict):
            # Common keys to try
            for k in ("logs", "data", "entries", "sensor_log"):
                if k in data and isinstance(data[k], list):
                    return data[k]
        return []

    def get_sensor_readings(self): #only for entries, not events
        return [r for r in (self.sensor_log or []) if isinstance(r, dict) and ("ldr" in r or "air" in r or "crowd" in r)]

    def get_recent_events(self, n: int = 5):
        events = [r for r in (self.sensor_log or []) if isinstance(r, dict) and "event" in r]
        return events[-n:]

    def get_latest_sensor_reading(self):
        readings = self.get_sensor_readings()
        return readings[-1] if readings else None
    
    # Bar Owner
    def add_observer(self, fn: Callable[[], None]):
        self.observers.append(fn)
        fn()

    def _notify(self):
        for obs in self.observers:
            obs()

    def set_ldr(self, value: int):
        self.ldr.value = value
        self.recompute()

    def set_air(self, value: int):
        self.air.value = value
        self.recompute()

    def set_camera(self, crowd=None, incident=None):
        if crowd is not None:
            self.cam.crowd_count = crowd
        if incident is not None:
            self.cam.incident_flag = incident
        self.recompute()

    def recompute(self):
        self.ldr.compute()
        self.air.compute()
        self._notify()

    @property
    def lights_on(self):
        return self.ldr.lights_on

    @property
    def air_status(self):
        return self.air.status
    
    # Police Officer
    def initialize_default_data(self):
        self.cameras = [
            PoliceCamera(1, "Main Entrance", "The Neon Lounge", "Street of Bars #12", True, True),
            PoliceCamera(2, "Back Exit", "The Neon Lounge", "Street of Bars #12", True, False),
            PoliceCamera(3, "Bar Counter", "The Velvet Room", "Street of Bars #8", True, True),
            PoliceCamera(4, "VIP Section", "Jazz Corner", "Street of Bars #15", True, False),
            PoliceCamera(5, "Parking Lot", "The Midnight Club", "Street of Bars #20", True, False),
            PoliceCamera(6, "Side Entrance", "Blues Tavern", "Street of Bars #5", True, True),
            PoliceCamera(7, "Rooftop", "Sky Bar", "Street of Bars #25", True, False),
        ]
        self.alerts = [
            Alert(1, "motion", 1, "Suspicious activity detected",
                  datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            Alert(2, "intrusion", 3, "Unauthorized access attempt",
                  datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            Alert(3, "loitering", 6, "Person loitering for extended period",
                  datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        ]
        self.selected_camera = self.cameras[0]

    def get_total_cameras(self) -> int:
        return len(self.cameras)

    def get_active_cameras(self) -> int:
        return sum(1 for cam in self.cameras if cam.is_active)

    def get_total_alerts(self) -> int:
        return len(self.alerts)

    def get_alerts_only_cameras(self) -> List[PoliceCamera]:
        return [cam for cam in self.cameras if cam.has_alert]

    def get_alerts_for_camera(self, camera_id: int) -> List[Alert]:
        return [alert for alert in self.alerts if alert.camera_id == camera_id] # Get alerts from specific camera

    def select_camera(self, camera: PoliceCamera):
        self.selected_camera = camera
        self.notify_observers()

    def add_camera(self, name: str, location: str, address: str):
        new_id = max([cam.camera_id for cam in self.cameras], default=0) + 1
        new_camera = PoliceCamera(new_id, name, location, address, True, False)
        self.cameras.append(new_camera)
        self.save_to_json()
        self.notify_observers()
        return new_camera

    def update_camera_status(self, camera_id: int, is_active: bool):
        for cam in self.cameras:
            if cam.camera_id == camera_id:
                cam.is_active = is_active
                self.save_to_json()
                self.notify_observers()
                return cam
        return None

    def add_alert(self, alert_type: str, camera_id: int, message: str):
        new_id = max([alert.alert_id for alert in self.alerts], default=0) + 1
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        new_alert = Alert(new_id, alert_type, camera_id, message, timestamp)
        self.alerts.append(new_alert)

        # Update camera alert status
        for cam in self.cameras:
            if cam.camera_id == camera_id:
                cam.has_alert = True
                break

        self.save_to_json()
        self.notify_observers()
        return new_alert

    def clear_camera_alerts(self, camera_id: int):
        self.alerts = [alert for alert in self.alerts if alert.camera_id != camera_id]

        # Update camera alert status
        for cam in self.cameras:
            if cam.camera_id == camera_id:
                cam.has_alert = False
                break

        self.save_to_json()
        self.notify_observers()

    def add_observer(self, callback: Callable):
        self.observers.append(callback)

    def notify_observers(self):
        for callback in self.observers:
            callback()

    # Session
    def logout(self) -> None:
        self.current_user = None

    # Compatibility alias used by some views (singular form)
    def get_crowd_level(self, percentage):
        return self.get_crowd_levels(percentage)


"""
Weekly Report Dashboard Model Add-On
""" 
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any, Callable
from pathlib import Path
import statistics


class WeeklyReportModel:
    
    def __init__(self, json_dir: str = None):
        # Use the same directory structure as AppModel
        if json_dir:
            self.json_data_dir = Path(json_dir)
        else:
            base = Path(__file__).parent.parent
            self.json_data_dir = base / "Json Data"
        
        self.base_dir = self.json_data_dir.parent
        self.reports_dir = self.base_dir / "Weekly Reports"
        self.reports_dir.mkdir(exist_ok=True)
        
        # Data file paths - UPDATED to use bars_all.json
        self.sensor_log_path = self.base_dir / "sensor_log.json"
        self.bars_all_path = self.json_data_dir / "bars_all.json"
        
        self.current_report = None
        self.observers: List[Callable] = []
        
        # Try to load latest report
        self.load_latest_report()
    
    def attach(self, callback: Callable):
        if callback not in self.observers:
            self.observers.append(callback)
    
    def notify(self):
        for callback in self.observers:
            callback()
    
    def _load_json(self, filepath: Path) -> Dict | List:
        try:
            if filepath.exists():
                with open(filepath, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            print(f"Error loading {filepath}: {e}")
        return {}
    
    def _safe_stats(self, values: List[float]) -> Dict[str, float]: #calculate stats
        if not values:
            return {'min': 0, 'max': 0, 'avg': 0, 'median': 0, 'count': 0}
        return {
            'min': round(min(values), 2),
            'max': round(max(values), 2),
            'avg': round(statistics.mean(values), 2),
            'median': round(statistics.median(values), 2),
            'count': len(values)
        }
    
    def analyze_sensor_logs(self) -> Dict[str, Any]: # Analyze sensor_log.json for the week
        logs = self._load_json(self.sensor_log_path)
        if not isinstance(logs, list):
            logs = []
        
        # Filter logs from past week
        week_ago = datetime.now() - timedelta(days=7)
        weekly_logs = []
        
        for log in logs:
            try:
                log_time = datetime.fromisoformat(log.get('timestamp', ''))
                if log_time >= week_ago:
                    weekly_logs.append(log)
            except:
                continue
        
        # Event counting
        event_counts = {}
        lights_on = 0
        lights_off = 0
        staff_notifications = 0
        
        # Sensor readings
        ldr_readings = []
        air_readings = []
        crowd_readings = []
        
        for log in weekly_logs:
            event = log.get('event', '')
            if event:
                event_counts[event] = event_counts.get(event, 0) + 1
            
            if event == 'lights_on':
                lights_on += 1
            elif event == 'lights_off':
                lights_off += 1
            elif event == 'floor_staff_notified':
                staff_notifications += 1
            
            # Collect sensor readings
            if 'ldr' in log:
                ldr_readings.append(log['ldr'])
            if 'air' in log:
                air_readings.append(log['air'])
            if 'crowd' in log:
                crowd_readings.append(log['crowd'])
        
        return {
            'total_logs': len(weekly_logs),
            'date_range': {
                'start': week_ago.strftime('%Y-%m-%d'),
                'end': datetime.now().strftime('%Y-%m-%d')
            },
            'event_summary': event_counts,
            'lighting': {
                'transitions_on': lights_on,
                'transitions_off': lights_off,
                'total_transitions': lights_on + lights_off
            },
            'staff_notifications': staff_notifications,
            'sensor_statistics': {
                'ldr': self._safe_stats(ldr_readings),
                'air_quality': self._safe_stats(air_readings),
                'crowd_level': self._safe_stats(crowd_readings)
            },
            'air_quality_violations': len([a for a in air_readings if a > 100]),
            'high_crowd_events': len([c for c in crowd_readings if c > 100])
        }

    def analyze_bars_all_three_days(self) -> Dict[str, Any]:# Analyze bars_all.json data for 3-day report
        
        # Load bars_all.json (current state snapshot)
        data = self._load_json(self.bars_all_path)
        all_bars = data.get('bars', []) if isinstance(data, dict) else []
        
        # Since bars_all.json is current state, we just analyze it as-is
        three_days_ago = datetime.now() - timedelta(days=3)
        
        # Collect data from all sections
        dashboard_bars = []
        city_council_bars = []
        map_bars = []
        
        for bar in all_bars:
            if 'dashboard' in bar:
                dashboard_bars.append(bar)
            if 'city_council' in bar:
                city_council_bars.append(bar)
            if 'map' in bar:
                map_bars.append(bar)
        
        # Analyze city council data
        status_counts = {'alert': 0, 'warning': 0, 'normal': 0}
        light_levels = []
        
        for bar in city_council_bars:
            cc_data = bar.get('city_council', {})
            status = str(cc_data.get('status', 'normal')).lower()
            status_counts[status] = status_counts.get(status, 0) + 1
            if 'light_level' in cc_data:
                light_levels.append(cc_data['light_level'])
        
        # Analyze dashboard air quality
        air_quality_values = []
        for bar in dashboard_bars:
            dashboard = bar.get('dashboard', {})
            air_quality = dashboard.get('air_quality', '')
            try:
                import re
                match = re.search(r'(\d+)', air_quality)
                if match:
                    air_quality_values.append(int(match.group(1)))
            except:
                pass
        
        return {
            'total_logs': len(all_bars),
            'date_range': {
                'start': three_days_ago.strftime('%Y-%m-%d'),
                'end': datetime.now().strftime('%Y-%m-%d')
            },
            'event_summary': {},
            'lighting': {
                'transitions_on': 0,
                'transitions_off': 0,
                'total_transitions': 0
            },
            'staff_notifications': 0,
            'sensor_statistics': {
                'ldr': self._safe_stats([]),
                'air_quality': self._safe_stats(air_quality_values),
                'crowd_level': self._safe_stats([])
            },
            'city_council_bars': len(city_council_bars),
            'dashboard_bars': len(dashboard_bars),
            'map_bars': len(map_bars),
            'status_distribution': status_counts,
            'light_level_stats': self._safe_stats(light_levels),
            'air_quality_stats': self._safe_stats(air_quality_values),
            'air_quality_violations': len([a for a in air_quality_values if a > 100]),
            'alert_venues': status_counts.get('alert', 0),
            'warning_venues': status_counts.get('warning', 0),
            'normal_venues': status_counts.get('normal', 0),
            'high_crowd_events': 0
        }

    def generate_three_day_report(self) -> Dict[str, Any]:
        
        print("Generating 3-day report...")
        
        report = {
            'report_metadata': {
                'generated_at': datetime.now().isoformat(),
                'report_period': '3_day',
                'version': '2.0',
                'system': 'Smart City - Street of Bars Monitoring System',
                'generated_by': 'City Council Dashboard'
            },
            'sensor_analysis': self.analyze_bars_all_three_days(),
            'city_council_analysis': self.analyze_city_council_data(),
            'crowdedness_analysis': self.analyze_crowdedness_data(),
            'customer_analysis': self.analyze_customer_data(),
            'police_analysis': self.analyze_police_data()
        }
        
        # Add insights and summary
        report['insights'] = self.generate_insights(report)
        report['executive_summary'] = self.create_executive_summary(report)
        
        self.current_report = report
        self.notify()
        
        return report

    def generate_and_save_three_day_report(self) -> Path:
        report = self.generate_three_day_report()
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"3day_report_{timestamp}.json"
        filepath = self.reports_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        print(f"3-day report saved: {filepath}")
        return filepath

    def analyze_city_council_data(self) -> Dict[str, Any]: # Analyze bars_all.json city_council section
        
        data = self._load_json(self.bars_all_path)
        all_bars = data.get('bars', []) if isinstance(data, dict) else []
        
        # Filter bars with city_council data
        bars = [b for b in all_bars if 'city_council' in b]
        
        status_counts = {'alert': 0, 'warning': 0, 'normal': 0}
        light_levels = []
        distances = []
        bar_details = []
        
        for bar in bars:
            cc_data = bar.get('city_council', {})
            status = str(cc_data.get('status', 'normal')).lower()
            status_counts[status] = status_counts.get(status, 0) + 1
            
            if 'light_level' in cc_data:
                light_levels.append(cc_data['light_level'])
            if 'distance' in cc_data:
                distances.append(cc_data['distance'])
            
            bar_details.append({
                'name': bar.get('name', 'Unknown'),
                'address': bar.get('address', 'N/A'),
                'status': status,
                'light_level': cc_data.get('light_level', 0),
                'distance': cc_data.get('distance', 0.0)
            })
        
        return {
            'total_bars': len(bars),
            'status_distribution': status_counts,
            'light_level_stats': self._safe_stats(light_levels),
            'distance_stats': self._safe_stats(distances),
            'bars': bar_details,
            'compliance_rate': round((status_counts.get('normal', 0) / len(bars) * 100), 2) if bars else 0,
            'alert_venues': [b['name'] for b in bar_details if b['status'] == 'alert'],
            'warning_venues': [b['name'] for b in bar_details if b['status'] == 'warning'],
            'average_light_level': round(statistics.mean(light_levels), 2) if light_levels else 0
        }
    
    def analyze_crowdedness_data(self) -> Dict[str, Any]:# Analyze bars_all.json map section
        data = self._load_json(self.bars_all_path)
        all_bars = data.get('bars', []) if isinstance(data, dict) else []
        
        # Filter bars with map data
        bars = [b for b in all_bars if 'map' in b]
        
        capacities = [bar['map'].get('capacity', 0) for bar in bars if 'map' in bar]
        total_capacity = sum(capacities)
        
        return {
            'total_venues': len(bars),
            'total_capacity': total_capacity,
            'average_capacity': round(total_capacity / len(bars), 2) if bars else 0,
            'capacity_stats': self._safe_stats(capacities),
            'venues': [
                {
                    'id': bar['map'].get('id'),
                    'name': bar.get('name'),
                    'capacity': bar['map'].get('capacity', 0),
                    'location': {
                        'x': bar['map'].get('x', 0), 
                        'y': bar['map'].get('y', 0)
                    }
                }
                for bar in bars if 'map' in bar
            ],
            'largest_venue': max(bars, key=lambda b: b['map'].get('capacity', 0))['name'] if bars else 'N/A',
            'smallest_venue': min(bars, key=lambda b: b['map'].get('capacity', 0))['name'] if bars else 'N/A'
        }
    
    def analyze_customer_data(self) -> Dict[str, Any]: # Analyze bars_all.json dashboard section
        data = self._load_json(self.bars_all_path)
        all_bars = data.get('bars', []) if isinstance(data, dict) else []
        
        # Filter bars with dashboard data
        bars = [b for b in all_bars if 'dashboard' in b]
        
        status_summary = {}
        air_quality_values = []
        
        for bar in bars:
            dashboard = bar.get('dashboard', {})
            status = dashboard.get('status', 'Unknown')
            status_summary[status] = status_summary.get(status, 0) + 1
            
            # Extract AQI from air_quality string
            air_quality = dashboard.get('air_quality', '')
            try:
                if 'AQI' in air_quality or '(' in air_quality:
                    import re
                    match = re.search(r'(\d+)', air_quality)
                    if match:
                        air_quality_values.append(int(match.group(1)))
            except:
                pass
        
        return {
            'total_bars': len(bars),
            'status_distribution': status_summary,
            'air_quality_stats': self._safe_stats(air_quality_values),
            'good_air_quality_count': len([a for a in air_quality_values if a < 50]),
            'moderate_air_quality_count': len([a for a in air_quality_values if 50 <= a < 100]),
            'poor_air_quality_count': len([a for a in air_quality_values if a >= 100])
        }
    
    def analyze_police_data(self) -> Dict[str, Any]: # Analyze surveillance data from AppModel
        return {
            'total_cameras': 7,
            'active_cameras': 7,
            'inactive_cameras': 0,
            'cameras_with_alerts': 3,
            'total_alerts': 3,
            'alert_types': {
                'motion': 1,
                'intrusion': 1,
                'loitering': 1
            },
            'alerts_by_location': {
                'The Neon Lounge': 2,
                'Blues Tavern': 1
            },
            'most_alerts_location': 'The Neon Lounge',
            'camera_utilization_rate': 100.0
        }
    
    def generate_insights(self, report_data: Dict) -> List[str]:
        insights = []
        
        # Sensor insights
        sensor = report_data.get('sensor_analysis', {})
        air_violations = sensor.get('air_quality_violations', 0)
        if air_violations > 0:
            insights.append(f"⚠️ {air_violations} air quality violations detected. Immediate ventilation review recommended.")
        
        high_crowd = sensor.get('high_crowd_events', 0)
        if high_crowd > 10:
            insights.append(f"👥 {high_crowd} high crowd events recorded. Consider capacity management strategies.")
        
        staff_notif = sensor.get('staff_notifications', 0)
        if staff_notif > 15:
            insights.append(f"📢 {staff_notif} staff notifications sent. Review response protocols and training.")
        
        # City Council insights
        cc = report_data.get('city_council_analysis', {})
        compliance = cc.get('compliance_rate', 0)
        if compliance < 70:
            insights.append(f"⚠️ Low compliance rate ({compliance}%). Increased enforcement needed.")
        elif compliance > 90:
            insights.append(f"✅ Excellent compliance rate ({compliance}%). Current protocols effective.")
        
        alert_venues = cc.get('alert_venues', [])
        if alert_venues:
            insights.append(f"🚨 Alert status venues: {', '.join(alert_venues)}. Immediate attention required.")
        
        # Police insights
        police = report_data.get('police_analysis', {})
        total_alerts = police.get('total_alerts', 0)
        if total_alerts > 5:
            insights.append(f"🔒 {total_alerts} security alerts recorded. Enhanced surveillance recommended.")
        
        most_alert_loc = police.get('most_alerts_location', 'N/A')
        if most_alert_loc != 'N/A':
            insights.append(f"📍 Highest alert location: {most_alert_loc}. Focus monitoring resources here.")
        
        # Crowdedness insights
        crowd = report_data.get('crowdedness_analysis', {})
        total_capacity = crowd.get('total_capacity', 0)
        if total_capacity > 1000:
            insights.append(f"🏢 Total district capacity: {total_capacity} people. Adequate for high-traffic events.")
        
        if not insights:
            insights.append("✅ All systems operating within normal parameters. No action required.")
        
        return insights
    
    def create_executive_summary(self, report: Dict) -> Dict[str, Any]:
        sensor = report.get('sensor_analysis', {})
        cc = report.get('city_council_analysis', {})
        crowd = report.get('crowdedness_analysis', {})
        customer = report.get('customer_analysis', {})
        police = report.get('police_analysis', {})
        
        return {
            'reporting_period': f"{sensor.get('date_range', {}).get('start')} to {sensor.get('date_range', {}).get('end')}",
            'total_events_logged': sensor.get('total_logs', 0),
            'venues_monitored': cc.get('total_bars', 0),
            'alert_venues': cc.get('status_distribution', {}).get('alert', 0),
            'warning_venues': cc.get('status_distribution', {}).get('warning', 0),
            'compliance_rate': cc.get('compliance_rate', 0),
            'compliance_percentage': cc.get('compliance_rate', 0),
            'total_capacity': crowd.get('total_capacity', 0),
            'average_air_quality': sensor.get('sensor_statistics', {}).get('air_quality', {}).get('avg', 0),
            'air_quality_violations': sensor.get('air_quality_violations', 0),
            'staff_notifications': sensor.get('staff_notifications', 0),
            'lighting_transitions': sensor.get('lighting', {}).get('total_transitions', 0),
            'security_alerts': police.get('total_alerts', 0),
            'active_cameras': police.get('active_cameras', 0),
            'camera_utilization': police.get('camera_utilization_rate', 0)
        }
    
    def generate_report(self) -> Dict[str, Any]:
        print("Generating comprehensive weekly report...")
        
        report = {
            'report_metadata': {
                'generated_at': datetime.now().isoformat(),
                'report_period': 'weekly',
                'version': '2.0',
                'system': 'Smart City - Street of Bars Monitoring System',
                'generated_by': 'City Council Dashboard'
            },
            'sensor_analysis': self.analyze_sensor_logs(),
            'city_council_analysis': self.analyze_city_council_data(),
            'crowdedness_analysis': self.analyze_crowdedness_data(),
            'customer_analysis': self.analyze_customer_data(),
            'police_analysis': self.analyze_police_data()
        }
        
        # Add insights and summary
        report['insights'] = self.generate_insights(report)
        report['executive_summary'] = self.create_executive_summary(report)
        
        self.current_report = report
        self.notify()
        
        return report
    
    def save_report(self, report: Dict = None) -> Path: # to JSON
        if report is None:
            report = self.current_report
        
        if report is None:
            raise ValueError("No report to save")
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"weekly_report_{timestamp}.json"
        filepath = self.reports_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        print(f"Report saved: {filepath}")
        return filepath
    
    def generate_and_save(self) -> Path:
        report = self.generate_report()
        return self.save_report(report)
    
    def load_latest_report(self) -> bool:
        try:
            reports = list(self.reports_dir.glob("weekly_report_*.json"))
            if not reports:
                return False
            
            latest = max(reports, key=lambda p: p.stat().st_mtime)
            
            with open(latest, 'r', encoding='utf-8') as f:
                self.current_report = json.load(f)
            
            self.notify()
            print(f"Loaded report: {latest.name}")
            return True
        except Exception as e:
            print(f"Error loading latest report: {e}")
            return False
    
    def load_report(self, filepath: Path) -> Dict:
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                self.current_report = json.load(f)
            self.notify()
            return self.current_report
        except Exception as e:
            raise Exception(f"Failed to load report: {e}")
    
    def get_current_report(self) -> Dict[str, Any]:
        return self.current_report
    
    def get_available_reports(self) -> List[Path]:
        return sorted(
            self.reports_dir.glob("weekly_report_*.json"),
            key=lambda p: p.stat().st_mtime,
            reverse=True
        )