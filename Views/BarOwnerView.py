import tkinter as tk
from Views.BaseView import BaseView

class BarOwnerView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Bar Owner Loaded")

        self.lang_section = "bar_owner"

        self.sub_role_label.config(
            text=self.controller.t(
                "bar_owner",
                "sub_role",
                "Smart Venue Dashboard",
                area="header",
            )
        )
        self.role_label.config(
            text=self.controller.t(
                "bar_owner",
                "role",
                "Bar Owner",
                area="header",
            )
        )
        self.subtitle_label.config(
            text=self.controller.t(
                "bar_owner",
                "subtitle",
                "📡 Automatic monitoring from the sensor hub.\nDisplay-only dashboard.",
                area="main",
            )
        )

        self.clear_main()

    def reload_view(self):
        self.sub_role_label.config(
            text=self.controller.t(
                "bar_owner",
                "sub_role",
                "Smart Venue Dashboard",
                area="header",
            )
        )
        self.role_label.config(
            text=self.controller.t(
                "bar_owner",
                "role",
                "Bar Owner",
                area="header",
            )
        )
        self.subtitle_label.config(
            text=self.controller.t(
                "bar_owner",
                "subtitle",
                "📡 Automatic monitoring from the sensor hub.\nDisplay-only dashboard.",
                area="main",
            )
        )