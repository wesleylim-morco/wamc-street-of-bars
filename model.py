from typing import List, Callable


class Camera:
    def __init__(self, camera_id: int, name: str, location: str, address: str, is_active: bool, has_alert: bool):
        self.camera_id = camera_id
        self.name = name
        self.location = location
        self.address = address
        self.is_active = is_active
        self.has_alert = has_alert


class SurveillanceModel:
    def __init__(self):
        self.cameras: List[Camera] = []
        self.selected_camera: Camera = None
        self.observers: List[Callable] = []
        self.initialize_data()

    def initialize_data(self):
        """Initialize with sample camera data"""
        self.cameras = [
            Camera(1, "Main Entrance", "The Neon Lounge", "Street of Bars #12", True, True),
            Camera(2, "Back Exit", "The Neon Lounge", "Street of Bars #12", True, False),
            Camera(3, "Bar Counter", "The Velvet Room", "Street of Bars #8", True, True),
            Camera(4, "VIP Section", "Jazz Corner", "Street of Bars #15", True, False),
            Camera(5, "Parking Lot", "The Midnight Club", "Street of Bars #20", True, False),
            Camera(6, "Side Entrance", "Blues Tavern", "Street of Bars #5", True, True),
            Camera(7, "Rooftop", "Sky Bar", "Street of Bars #25", True, False),
        ]
        self.selected_camera = self.cameras[0]

    def get_total_cameras(self) -> int:
        return len(self.cameras)

    def get_active_cameras(self) -> int:
        return sum(1 for cam in self.cameras if cam.is_active)

    def get_total_alerts(self) -> int:
        return sum(1 for cam in self.cameras if cam.has_alert)

    def get_alerts_only_cameras(self) -> List[Camera]:
        return [cam for cam in self.cameras if cam.has_alert]

    def select_camera(self, camera: Camera):
        self.selected_camera = camera
        self.notify_observers()

    def add_observer(self, callback: Callable):
        self.observers.append(callback)

    def notify_observers(self):
        for callback in self.observers:
            callback()