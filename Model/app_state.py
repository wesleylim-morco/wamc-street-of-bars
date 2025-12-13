import json
import os
from typing import Dict, Optional, Dict, Callable, List
from datetime import datetime
import random
from dataclasses import dataclass

class RegistrationResult:
    ok: bool
    field_errors: Dict[str, str]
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

@dataclass
class BarCamera:
    """Camera used by Bar Owners to report terrace/venue crowd statistics."""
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

@dataclass
class PoliceCamera:
    """Camera used by Police view / surveillance. Contains metadata and alert flag."""
    camera_id: int
    name: str
    location: str
    address: str
    is_active: bool = True
    has_alert: bool = False



class AppModel:
    """
    Central application state and business logic.
    """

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

            name = entry.get("name")
            address = entry.get("address", "")

            # Dashboard data (old test_bars.json)
            dashboard = entry.get("dashboard")
            if isinstance(dashboard, dict):
                bar = {"name": name, "address": address}
                bar.update(dashboard)
                self.bars.append(bar)

            # City Council data (moved to unified bars_all.json)
            city_council = entry.get("city_council")
            if isinstance(city_council, dict):
                cc_bar = {"name": name, "address": address}
                cc_bar.update(city_council)

                # If the same bar had 'dashboard' visual hints (status_color, icon),
                # pull these in so the CityCouncil view can use dashboard-provided colors.
                if isinstance(dashboard, dict):
                    for k in ("status_color", "status_icon", "status"):
                        if k in dashboard and k not in cc_bar:
                            cc_bar.setdefault(k, dashboard[k])

                # normalize status string to lower-case for consistent checks
                if "status" in cc_bar:
                    cc_bar["status"] = str(cc_bar["status"]).strip().lower()

                self.cityCouncil.append(cc_bar)

            # Map data (old map_data.json["bars"])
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

    def _normalize_map_bars(self):
        """Ensure each mapBar has required fields like current_occupancy for map display."""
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
    
    def sorted_bars_by_occupancy(self):
        """Return bars sorted by occupancy percentage, highest first."""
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
    
    def load_city_bars(self):
        """Return the city council bars derived from `bars_all.json` (always unified source)."""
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
    
    def update_bars(self):
        """Update bar occupancy and status based on time-of-day patterns."""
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
        """Reload data from file and notify observers"""
        self.data = self.load_data()
        self.notify()
    
    def get_bars(self, filter_status=None) -> List[Dict]:
        """Get all bars, optionally filtered by status"""
        bars = self.data.get('bars', [])
        if filter_status:
            return [b for b in bars if b.get('status') == filter_status]
        return bars
    
    def get_statistics(self) -> Dict:
        """Calculate statistics from current data"""
        bars = self.get_bars()
        return {
            'total': len(bars),
            'alerts': len([b for b in bars if b.get('status') == 'alert']),
            'warnings': len([b for b in bars if b.get('status') == 'warning']),
            'normal': len([b for b in bars if b.get('status') == 'normal'])
        }
    
    def get_occupancy_category(self, occupancy: float) -> str:
        """Categorize occupancy level"""
        if occupancy < 0.4:
            return "Low"
        elif occupancy < 0.7:
            return "Medium"
        else:
            return "High"
    
    def get_noise_level_category(self, noise_level: float) -> str:
        """Categorize noise level"""
        if noise_level < 40:
            return "Low"
        elif noise_level < 70:
            return "Medium"
        else:
            return "High"
    
    def get_light_level_category(self, light_level: float) -> str:
        """Categorize light level"""
        if light_level < 40:
            return "Low"
        elif light_level < 70:
            return "Medium"
        else:
            return "High"
    
    def get_distance_category(self, distance: float) -> str:
        """Categorize distance"""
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

    def get_sensor_readings(self):
        """Return only the sensor reading entries (not events)."""
        return [r for r in (self.sensor_log or []) if isinstance(r, dict) and ("ldr" in r or "air" in r or "crowd" in r)]

    def get_recent_events(self, n: int = 5):
        """Return the most recent event entries (with 'event' key)."""
        events = [r for r in (self.sensor_log or []) if isinstance(r, dict) and "event" in r]
        return events[-n:]

    def get_latest_sensor_reading(self):
        """Return the most recent sensor reading if available."""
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

    def get_crowd_level(self, percentage):
        """Compatibility alias used by some views (singular form)."""
        return self.get_crowd_levels(percentage)