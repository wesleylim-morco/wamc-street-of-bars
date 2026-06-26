import tkinter as tk
from Views.BaseView import BaseView

class CityCouncilView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("City Council Loaded")

        self.sub_role_label.config(text="Smart City")
        self.role_label.config(text="City Council")
        self.subtitle_label.config(text="Monitor occupancy and lighting levels across all registered venues")

        self.clear_main()

        # 3-Day Report
        # Weekly Report

        # Total bar count
        # Bar alerts

        # Bars with occupancy and air quality readings
