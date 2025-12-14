import json
import threading
import time
import os
from tkinter import messagebox
from typing import Optional

from owner_model import OwnerModel
from owner_view import OwnerView
from owner_sources import DataSaver

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BARS_FILE = os.path.join(BASE_DIR, "bars_all.json")


class OwnerController:
    def __init__(self, model: OwnerModel, view: OwnerView, hub: Optional[None] = None):
        self.model = model
        self.view = view
        self.saver = DataSaver()

        self.latest_entry = None
        self.data_lock = threading.Lock()

        self.prev_ldr = None
        self.prev_air = None
        self.prev_crowd = None

        if hasattr(self.view, "notify_btn"):
            self.view.notify_btn.config(command=self.notify_staff)
        if hasattr(self.view, "open_cam_btn"):
            self.view.open_cam_btn.config(command=self.open_camera_feed)

        self.model.add_observer(self.on_model)

        self.view.root.after(100, self.ui_update_loop)

        self.stop_thread = False
        threading.Thread(target=self.background_json_reader, daemon=True).start()

    def notify_staff(self):
        messagebox.showinfo("Notification", "Floor staff notified.")
        self.saver.save({"event": "floor_staff_notified"})

    def open_camera_feed(self):
        print("Camera feed clicked")

    def background_json_reader(self):
        while not self.stop_thread:
            try:
                entry = self._get_latest_sensor_entry()
                if entry:
                    with self.data_lock:
                        self.latest_entry = entry
            except Exception as e:
                print("BACKGROUND JSON ERROR:", e)

            time.sleep(2)

    def _get_latest_sensor_entry(self):
        try:
            with open(BARS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)

            return data.get("latest_sensor")

        except Exception as e:
            print("BARS JSON LOAD ERROR:", e)

        return None

    def _apply_sensor_entry(self, entry):
        ldr = entry["ldr"]
        air = entry["air"]
        crowd = entry["crowd"]

        if (ldr, air, crowd) == (self.prev_ldr, self.prev_air, self.prev_crowd):
            return

        self.prev_ldr = ldr
        self.prev_air = air
        self.prev_crowd = crowd

        self.model.set_ldr(ldr)
        self.model.set_air(air)
        self.model.set_camera(crowd)

        self.view.update_lights(self.model.lights_on, ldr)
        self.view.update_air(self.model.air_status, air)
        self.view.update_cam(crowd)

    def ui_update_loop(self):
        try:
            with self.data_lock:
                entry = self.latest_entry

            if entry:
                self._apply_sensor_entry(entry)

        except Exception as e:
            print("UI LOOP ERROR:", e)

        finally:
            self.view.root.after(200, self.ui_update_loop)

    def on_model(self):
        self.view.update_lights(self.model.lights_on, self.model.ldr.value)
        self.view.update_air(self.model.air_status, self.model.air.value)
        self.view.update_cam(self.model.cam.crowd_count)
