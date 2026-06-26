import tkinter as tk
from Views.BaseView import BaseView

class PoliceOfficerView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Police Officer Loaded")

        self.sub_role_label.config(text="Smart City")
        self.role_label.config(text="Police Surveillance")
        self.subtitle_label.config(text="Live camera inventory, alert triage, and quick actions for Street of Bars")

        self.clear_main()

        # Camera streams for each bar
        # Take picture and save picture to db
        # Show saved pictures from db