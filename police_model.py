import json
import os
from typing import List, Callable
from datetime import datetime


class Camera:
    def __init__(self, camera_id: int, name: str, location: str, address: str,
                 is_active: bool, has_alert: bool):
        self.camera_id = camera_id
        self.name = name
        self.location = location
        self.address = address
        self.is_active = is_active
        self.has_alert = has_alert


class Alert:
    def __init__(self, alert_id: int, alert_type: str, camera_id: int,
                 message: str, timestamp: str):
        self.alert_id = alert_id
        self.alert_type = alert_type
        self.camera_id = camera_id
        self.message = message
        self.timestamp = timestamp


class SurveillanceModel:
    def __init__(self):
        self.cameras: List[Camera] = []
        self.alerts: List[Alert] = []
        self.selected_camera: Camera = None
        self.observers: List[Callable] = []
        self.json_file = "police.json"
        self.load_from_json()

    def load_from_json(self):
        if not os.path.exists(self.json_file):
            self.initialize_default_data()
            self.save_to_json()
        else:
            try:
                with open(self.json_file, 'r') as file:
                    data = json.load(file)

                # Load cameras
                self.cameras = []
                for cam_data in data.get('cameras', []):
                    camera = Camera(
                        cam_data['id'],
                        cam_data['name'],
                        cam_data['location'],
                        cam_data['address'],
                        cam_data['is_active'],
                        cam_data['has_alert']
                    )
                    self.cameras.append(camera)

                # Load alerts
                self.alerts = []
                for alert_data in data.get('alerts', []):
                    alert = Alert(
                        alert_data['id'],
                        alert_data['type'],
                        alert_data['camera_id'],
                        alert_data['message'],
                        alert_data['timestamp']
                    )
                    self.alerts.append(alert)

                if self.cameras:
                    self.selected_camera = self.cameras[0]

            except Exception as e:
                print(f"Error loading JSON: {e}")
                self.initialize_default_data()

    def save_to_json(self):
        data = {
            'cameras': [],
            'alerts': []
        }

        # Save cameras
        for cam in self.cameras:
            data['cameras'].append({
                'id': cam.camera_id,
                'name': cam.name,
                'location': cam.location,
                'address': cam.address,
                'is_active': cam.is_active,
                'has_alert': cam.has_alert
            })

        # Save alerts
        for alert in self.alerts:
            data['alerts'].append({
                'id': alert.alert_id,
                'type': alert.alert_type,
                'camera_id': alert.camera_id,
                'message': alert.message,
                'timestamp': alert.timestamp
            })

        with open(self.json_file, 'w') as file:
            json.dump(data, file, indent=4)

    def initialize_default_data(self):
        self.cameras = [
            Camera(1, "Main Entrance", "The Neon Lounge", "Street of Bars #12", True, True),
            Camera(2, "Back Exit", "The Neon Lounge", "Street of Bars #12", True, False),
            Camera(3, "Bar Counter", "The Velvet Room", "Street of Bars #8", True, True),
            Camera(4, "VIP Section", "Jazz Corner", "Street of Bars #15", True, False),
            Camera(5, "Parking Lot", "The Midnight Club", "Street of Bars #20", True, False),
            Camera(6, "Side Entrance", "Blues Tavern", "Street of Bars #5", True, True),
            Camera(7, "Rooftop", "Sky Bar", "Street of Bars #25", True, False),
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

    def get_alerts_only_cameras(self) -> List[Camera]:
        return [cam for cam in self.cameras if cam.has_alert]

    def get_alerts_for_camera(self, camera_id: int) -> List[Alert]:
        return [alert for alert in self.alerts if alert.camera_id == camera_id] # Get alerts from specific camera

    def select_camera(self, camera: Camera):
        self.selected_camera = camera
        self.notify_observers()

    def add_camera(self, name: str, location: str, address: str):
        new_id = max([cam.camera_id for cam in self.cameras], default=0) + 1
        new_camera = Camera(new_id, name, location, address, True, False)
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
