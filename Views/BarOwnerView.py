import tkinter as tk
from Views.BaseView import BaseView


class BarOwnerView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Bar Owner Loaded")

        self.sub_role_label.config(text="Smart Venue Dashboard")
        self.role_label.config(text="Bar Owner")
        self.subtitle_label.config(text="📡 Automatic monitoring from the sensor hub.\nDisplay-only dashboard.")

        self.clear_main()

    def on_show(self):
        super().on_show()
        # Appends " · District A" (or whatever district) inline to sub_role_label
        self.update_district_badge()