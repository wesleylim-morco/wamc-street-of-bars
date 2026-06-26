import tkinter as tk
from Views.BaseView import BaseView

class BarOwnerView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Bar Owner Loaded")

        self.sub_role_label.config(text="Smart Venue Dashboard")
        self.role_label.config(text="Bar Owner")
        self.subtitle_label.config(text="📡 Automatic monitoring from the sensor hub.\nDisplay-only dashboard.")

    def setup_scroll(self):
        return

    def on_show(self):
        super().on_show()
        self.clear_main()
        self.build_dashboard()
    
    def build_dashboard(self):
        # Get sensors for specific bar
        # Get sensor data
        # Build Light Card
        # Build Air Card
        # Build Crowd Card
        # Fill cards with sensor data
        # Build camera button area
        # Build Bottom Info Card
        return