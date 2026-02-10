import tkinter as tk
from Views.BaseView import BaseView

class CustomerView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Customer Loaded")

        self.sub_role_label.config(text="Discover")
        self.role_label.config(text="Bars")
        self.subtitle_label.config(text="Live traffic and air quality data to plan your perfect evening")

        self.clear_main()
        
    def build_bar_card(self):
        pass

    def build_side_bar(self):
        pass

