# owner_controller.py
from typing import Optional

from owner_model import OwnerModel
from owner_view import OwnerView
from owner_sources import DataSaver

class OwnerController:
    def __init__(self, model: OwnerModel, view: OwnerView, hub: Optional[None] = None):
        self.model = model
        self.view = view
        self.hub = hub

        #  Create saver instance
        self.saver = DataSaver()

        # ---- Safe binding of buttons ----
        if hasattr(self.view, "apply_btn") and self.view.apply_btn:
            self.view.apply_btn.config(command=self.apply_inputs)

        if hasattr(self.view, "reset_btn") and self.view.reset_btn:
            self.view.reset_btn.config(command=self.reset_inputs)

        # ---- Subscribe to model changes ----
        self.model.add_observer(self.on_model)

        # ---- Initial UI update ----
        self.on_model()


    # UI → Model (Apply / Reset)
    def apply_inputs(self):
        """Read values from UI → update model → save JSON."""
        try:
            ldr = int(self.view.ldr_scale.get())
            air = int(self.view.air_scale.get())
            crowd = int(self.view.crowd_spin.get())
            incident = bool(self.view.incident_var.get())

            # Update model
            self.model.set_ldr(ldr)
            self.model.set_air(air)
            self.model.set_camera(
                crowd=crowd,
                incident=incident
            )

            # Save to JSON log
            self.saver.save({
                "ldr": ldr,
                "air": air,
                "crowd": crowd,
                "incident": incident
            })

        except Exception as e:
            print("apply_inputs error:", e)

    def reset_inputs(self):
        """Reset sliders and apply."""
        try:
            self.view.ldr_scale.set(20)
            self.view.air_scale.set(80)
            self.view.crowd_spin.delete(0, "end")
            self.view.crowd_spin.insert(0, "10")
            self.view.incident_var.set(False)

            self.apply_inputs()
        except Exception as e:
            print("reset_inputs error:", e)

    # ---------------------------------------------------------
    # Model → UI updates
    # ---------------------------------------------------------
    def on_model(self):
        """Update UI whenever model changes."""
        try:
            self.view.update_lights(self.model.lights_on)
            self.view.update_air(self.model.air_status)
            self.view.update_cam(not self.model.cam.alert)
        except Exception as e:
            print("on_model error:", e)
