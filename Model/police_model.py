import json
import os
import shutil
from datetime import datetime

from Helpers.app_paths import (
    data_path,
    image_path,
    project_relative_path,
    resolve_project_path,
)


class PoliceModel:

    def __init__(
        self,
        app_model,
        cameras_file: str | None = None,
        captures_file: str | None = None,
        captures_dir: str | None = None,
    ):
        self.app_model = app_model
        self.cameras_file = resolve_project_path(cameras_file) if cameras_file else data_path("cameras.json")
        self.captures_file = resolve_project_path(captures_file) if captures_file else data_path("camera_captures.json")
        self.captures_dir = resolve_project_path(captures_dir) if captures_dir else image_path("PoliceCaptures")

    def load_cameras(self) -> list[dict]:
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
                    resolve_project_path(path.strip())
                    for path in frames
                    if isinstance(path, str) and path.strip()
                ],
            })

        return result

    def save_capture(self, camera_id: str, frame_path: str) -> dict:
        camera = next(
            (
                item
                for item in self.load_cameras()
                if item["camera_id"] == camera_id
            ),
            None,
        )
        if camera is None:
            return {"ok": False, "message": "Camera not found."}

        source_path = os.path.normpath(resolve_project_path(frame_path))
        allowed_frames = {
            os.path.abspath(os.path.normpath(path))
            for path in camera.get("frames", [])
        }
        if os.path.abspath(source_path) not in allowed_frames:
            return {"ok": False, "message": "Invalid camera frame."}
        if not os.path.isfile(source_path):
            return {"ok": False, "message": "Camera frame is unavailable."}

        captures = self._load_capture_records()
        if captures is None:
            return {"ok": False, "message": "Capture history is invalid."}

        now = datetime.now()
        stamp = now.strftime("%Y%m%d_%H%M%S_%f")
        safe_camera_id = "".join(
            character
            for character in camera_id
            if character.isalnum() or character in ("-", "_")
        ) or "CAMERA"
        extension = os.path.splitext(source_path)[1].lower() or ".png"
        capture_id = f"CAP-{safe_camera_id}-{stamp}"
        destination = os.path.join(
            self.captures_dir,
            f"{safe_camera_id}_{stamp}{extension}",
        )

        record = {
            "capture_id": capture_id,
            "camera_id": camera["camera_id"],
            "bar_id": camera["bar_id"],
            "bar_name": camera["bar_name"],
            "district": camera["district"],
            "location": camera["location"],
            "image_path": project_relative_path(destination),
            "timestamp": now.strftime("%Y-%m-%d %H:%M:%S"),
        }

        temporary_file = f"{self.captures_file}.tmp"
        try:
            os.makedirs(self.captures_dir, exist_ok=True)
            shutil.copy2(source_path, destination)
            captures.append(record)

            with open(temporary_file, "w", encoding="utf-8") as json_file:
                json.dump(captures, json_file, indent=2)
            os.replace(temporary_file, self.captures_file)
        except OSError as error:
            for path in (destination, temporary_file):
                try:
                    if os.path.exists(path):
                        os.remove(path)
                except OSError:
                    pass
            return {"ok": False, "message": f"Could not save picture: {error}"}

        return {
            "ok": True,
            "message": "Picture saved.",
            "capture": record,
        }

    def load_captures(self, limit: int = 20) -> list[dict]:
        captures = self._load_capture_records()
        if captures is None:
            return []

        result: list[dict] = []
        for capture in captures:
            if not isinstance(capture, dict):
                continue

            capture_id = (capture.get("capture_id") or "").strip()
            image_path = (capture.get("image_path") or "").strip()
            if not capture_id or not image_path:
                continue
            resolved_image_path = resolve_project_path(image_path)

            result.append({
                "capture_id": capture_id,
                "camera_id": (capture.get("camera_id") or "Unknown Camera").strip(),
                "bar_id": capture.get("bar_id"),
                "bar_name": (capture.get("bar_name") or "Unknown Bar").strip(),
                "district": (capture.get("district") or "Unknown District").strip(),
                "location": (capture.get("location") or "Unknown Location").strip(),
                "image_path": resolved_image_path,
                "image_exists": os.path.isfile(resolved_image_path),
                "timestamp": (capture.get("timestamp") or "").strip(),
            })

        result.sort(key=lambda item: item["timestamp"], reverse=True)
        safe_limit = max(0, int(limit))
        return result[:safe_limit] if safe_limit else result

    def _load_capture_records(self) -> list[dict] | None:
        try:
            with open(self.captures_file, "r", encoding="utf-8") as json_file:
                captures = json.load(json_file)
        except FileNotFoundError:
            return []
        except json.JSONDecodeError:
            return None

        return captures if isinstance(captures, list) else None
