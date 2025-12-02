from typing import Optional
from tkinter import messagebox

from BarOwner.owner_model import OwnerModel
from BarOwner.owner_view import OwnerView
from BarOwner.owner_sources import DataSaver

import re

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

        # Air quality monitoring state
        self._aqi_high_state = False

        # Track previous light state for pop-up notifications
        self.last_light_state = None

        # Initial update
        self.on_model()

        # Start monitoring air quality
        self.view.root.after(3000, self.monitor_air_quality)

    # ----- OPEN CROWD MAP -----
    def open_map_window(self):
        # use the actual Tk root window as parent
        open_map(self.view.root)
    # --------------------------

    # ----- AIR QUALITY MONITORING -----
    def _extract_aqi_value(self, air_quality_field):
        """
        Extract an integer AQI value from the 'air_quality' field.
        Handles pure numeric values and strings with text.
        """
        if isinstance(air_quality_field, (int, float)):
            return int(air_quality_field)

        if isinstance(air_quality_field, str):
            match = re.search(r"(\d+)", air_quality_field)
            if match:
                return int(match.group(1))

        return None

    def monitor_air_quality(self):
        """
        Periodically check air quality and send notification
        only when AQI crosses the threshold (100) from below.
        """
        aqi = self.model.air.value

        if aqi >= 100:
            if not self._aqi_high_state:
                # AQI just crossed threshold from below → trigger notification
                self._aqi_high_state = True
                try:
                    # For now, use a generic bar name. You can adapt this if multiple bars are modelled.
                    self.view.show_air_quality_notification("My Bar", aqi)
                except Exception as e:
                    print("Error showing AQI notification:", e)
        else:
            # Back to safe range
            self._aqi_high_state = False

        # Schedule next check
        self.view.root.after(3000, self.monitor_air_quality)
    # --------------------------

    # MODEL → UI updates + LIGHT ALERTS
    # ---------------------------------------------------------
    def on_model(self):
        try:
            # Update UI
            self.view.update_lights(self.model.lights_on)
            self.view.update_air(self.model.air_status)
            self.view.update_cam(True)

            # INITIAL STATE — no popup on first load
            if self.last_light_state is None:
                self.last_light_state = self.model.lights_on
                return

            # DETECT LIGHT CHANGE
            if self.model.lights_on != self.last_light_state:
                if self.model.lights_on:
                    messagebox.showinfo("Lighting Update", "Lights turned ON")
                else:
                    messagebox.showinfo("Lighting Update", "Lights turned OFF")

                # Log event
                self.saver.save({
                    "event": "lights_on" if self.model.lights_on else "lights_off"
                })

                # Update state
                self.last_light_state = self.model.lights_on

        except Exception as e:
            print("on_model error:", e)

    # ---------------------------------------------------------
    # USER INPUT
    # ---------------------------------------------------------
    def apply_inputs(self):
        inputs = self.view.get_inputs()
        if not inputs:
            return

        try:
            dusk = inputs["dusk_threshold"]
            ldr = inputs["ldr"]
            air = inputs["air"]
            crowd = inputs["crowd"]

            # Update model
            self.model.set_dusk_threshold(dusk)
            self.model.set_ldr(ldr)
            self.model.set_air(air)
            self.model.set_crowd(crowd)

            # Update chart
            self.view.update_chart(ldr, air, crowd)

            # Log the event
            self.saver.save({
                "event": "apply",
                "dusk_threshold": dusk,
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
            self.view.ldr_scale.set(50)
            self.view.air_scale.set(50)
            self.view.crowd_scale.set(40)
            self.view.dusk_entry.delete(0, "end")
            self.view.dusk_entry.insert(0, "30")

            # Re-apply with defaults
            self.apply_inputs()

            # Log reset
            self.saver.save({"event": "reset"})

        except Exception as e:
            print("reset_inputs error:", e)

    # ---------------------------------------------------------
    # NOTIFY STAFF
    # ---------------------------------------------------------
    def notify_staff(self):
        try:
            messagebox.showinfo("Notification", "Floor staff has been notified.")
            self.saver.save({"event": "notify_staff"})
        except Exception as e:
            print("notify_staff error:", e)
