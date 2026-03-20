import tkinter as tk
from Views.BaseView import BaseView

class CityCouncilView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("City Council Loaded")

        self.lang_section = "city_council"

        self.sub_role_label.config(
            text=self.controller.t(
                "city_council",
                "sub_role",
                "Smart City",
                area="header",
            )
        )
        self.role_label.config(
            text=self.controller.t(
                "city_council",
                "role",
                "City Council",
                area="header",
            )
        )
        self.subtitle_label.config(
            text=self.controller.t(
                "city_council",
                "subtitle",
                "Monitor occupancy and lighting levels across all registered venues",
                area="main",
            )
        )

        self.clear_main()

    def reload_view(self):
        self.sub_role_label.config(
            text=self.controller.t(
                "city_council",
                "sub_role",
                "Smart City",
                area="header",
            )
        )
        self.role_label.config(
            text=self.controller.t(
                "city_council",
                "role",
                "City Council",
                area="header",
            )
        )
        self.subtitle_label.config(
            text=self.controller.t(
                "city_council",
                "subtitle",
                "Monitor occupancy and lighting levels across all registered venues",
                area="main",
            )
        )
