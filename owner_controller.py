from typing import Optional
from tkinter import messagebox

from owner_model import OwnerModel
from owner_view import OwnerView
from owner_sources import DataSaver


class OwnerController:
    def __init__(self, model: OwnerModel, view: OwnerView, hub: Optional[None] = None):
        self.model = model
        self.view = view
        self.hub = hub

        # JSON logger
        self.saver = DataSaver()

        # Track previous light state for pop-up notifications
        self.last_light_state = None

        # Bind apply + reset
        if hasattr(self.view, "apply_btn"):
            self.view.apply_btn.config(command=self.apply_inputs)

        if hasattr(self.view, "reset_btn"):
            self.view.reset_btn.config(command=self.reset_inputs)

        # Bind Notify Floor Staff button
        if hasattr(self.view, "notify_btn"):
            self.view.notify_btn.config(command=self.notify_staff)

        # Subscribe to model
        self.model.add_observer(self.on_model)

        # Initial update
        self.on_model()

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
