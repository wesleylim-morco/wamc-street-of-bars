from typing import Optional
from tkinter import messagebox

from BarOwner.owner_model import OwnerModel
from BarOwner.owner_view import OwnerView
from BarOwner.owner_sources import DataSaver

# ----- MAP IMPORT SETUP -----
import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from CrowdnessMap.mapMain import open_map
# ----------------------------


class OwnerController:
    def __init__(self, model: OwnerModel, view: OwnerView, hub: Optional[None] = None):
        self.model = model
        self.view = view
        self.hub = hub
    

        # JSON logger
        self.saver = DataSaver()

        # Bind apply + reset
        if hasattr(self.view, "apply_btn"):
            self.view.apply_btn.config(command=self.apply_inputs)

        if hasattr(self.view, "reset_btn"):
            self.view.reset_btn.config(command=self.reset_inputs)

        # Bind Notify Floor Staff button
        if hasattr(self.view, "notify_btn"):
            self.view.notify_btn.config(command=self.notify_staff)

        # Bind Crowdedness Map button
        if hasattr(self.view, "map_button"):
            self.view.map_button.config(command=self.open_map_window)

        # Subscribe to model
        self.model.add_observer(self.on_model)

        # Initial update
        self.on_model()

    # ----- OPEN CROWD MAP -----
    def open_map_window(self):
        # use the actual Tk root window as parent
        open_map(self.view.root)
    # --------------------------

    # ---------------------------------------------------------
    # APPLY INPUTS
    # ---------------------------------------------------------
    def apply_inputs(self):
        try:
            ldr = int(self.view.ldr_scale.get())
            air = int(self.view.air_scale.get())
            crowd = int(self.view.crowd_spin.get())

            # Update model
            self.model.set_ldr(ldr)
            self.model.set_air(air)
            self.model.set_camera(crowd=crowd)

            # Save to log
            self.saver.save({
                "ldr": ldr,
                "air": air,
                "crowd": crowd
            })

        except Exception as e:
            print("apply_inputs error:", e)

    # ---------------------------------------------------------
    # RESET INPUTS
    # ---------------------------------------------------------
    def reset_inputs(self):
        try:
            self.view.ldr_scale.set(20)
            self.view.air_scale.set(80)
            self.view.crowd_spin.delete(0, "end")
            self.view.crowd_spin.insert(0, "10")

            self.apply_inputs()
        except Exception as e:
            print("reset_inputs error:", e)

    # ---------------------------------------------------------
    # NOTIFY STAFF
    # ---------------------------------------------------------
    def notify_staff(self):
        try:
            messagebox.showinfo("Notification Sent", "Floor staff were notified.")

            # Log notification
            self.saver.save({
                "event": "floor_staff_notified"
            })

        except Exception as e:
            print("notify_staff error:", e)

    # ---------------------------------------------------------
    # MODEL → UI updates
    # ---------------------------------------------------------
    def on_model(self):
        try:
            self.view.update_lights(self.model.lights_on)
            self.view.update_air(self.model.air_status)
            self.view.update_cam(True)
        except Exception as e:
            print("on_model error:", e)
