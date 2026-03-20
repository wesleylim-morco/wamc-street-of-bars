import tkinter as tk
from Views.BaseView import BaseView

class PoliceOfficerView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Police Officer Loaded")

        self.lang_section = "police"

        self.sub_role_label.config(
            text=self.controller.t(
                "police",
                "sub_role",
                "Smart City",
                area="header",
            )
        )
        self.role_label.config(
            text=self.controller.t(
                "police",
                "role",
                "Police Surveillance",
                area="header",
            )
        )
        self.subtitle_label.config(
            text=self.controller.t(
                "police",
                "subtitle",
                "Live camera inventory, alert triage, and quick actions for Street of Bars",
                area="main",
            )
        )

        self.clear_main()

    def reload_view(self):
        self.sub_role_label.config(
            text=self.controller.t(
                "police",
                "sub_role",
                "Smart City",
                area="header",
            )
        )
        self.role_label.config(
            text=self.controller.t(
                "police",
                "role",
                "Police Surveillance",
                area="header",
            )
        )
        self.subtitle_label.config(
            text=self.controller.t(
                "police",
                "subtitle",
                "Live camera inventory, alert triage, and quick actions for Street of Bars",
                area="main",
            )
        )
