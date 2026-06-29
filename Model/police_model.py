import json
import os


class PoliceModel:
    """Data access for the Police dashboard's local camera data."""

    def __init__(self, app_model):
        self.app_model = app_model
        self.cameras_file = os.path.join("Json Data", "cameras.json")

    def load_cameras(self) -> list[dict]:
        """Return fake cameras enriched with their bar and district details."""
        try:
            with open(self.cameras_file, "r", encoding="utf-8") as json_file:
                cameras = json.load(json_file)
        except FileNotFoundError:
            print("Cameras file not found")
            return []
        except json.JSONDecodeError:
            print("Cameras file is invalid JSON")
            return []

        if not isinstance(cameras, list):
            return []

        bars_by_id = {bar.id: bar for bar in self.app_model.load_bars()}
        result: list[dict] = []

        for camera in cameras:
            if not isinstance(camera, dict):
                continue

            bar = bars_by_id.get(camera.get("bar_id"))
            camera_id = (camera.get("camera_id") or "").strip()
            if bar is None or not camera_id:
                continue

            frames = camera.get("frames", [])
            if not isinstance(frames, list):
                frames = []

            try:
                people_count = max(0, int(camera.get("people_count") or 0))
            except (TypeError, ValueError):
                people_count = 0

            result.append({
                "camera_id": camera_id,
                "bar_id": bar.id,
                "bar_name": bar.name,
                "address": bar.address,
                "district": bar.district,
                "location": (camera.get("location") or "Camera location").strip(),
                "status": (camera.get("status") or "Offline").strip(),
                "activity_level": (camera.get("activity_level") or "Unknown").strip(),
                "people_count": people_count,
                "frames": [
                    path.strip()
                    for path in frames
                    if isinstance(path, str) and path.strip()
                ],
            })

        return result
