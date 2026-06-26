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
        self.show_owner_bars()

    def show_owner_bars(self):
        self.clear_main()

        bars = self.controller.load_bars_for_current_owner()

        tk.Label(
            self.main_container,
            text="My Bars",
            fg="#2d3748",
            bg="#f0f4f8",
            font=("Helvetica", 18, "bold")
        ).pack(anchor="w", pady=(0, 14))

        if not bars:
            tk.Label(
                self.main_container,
                text="No bar is linked to this owner account yet.",
                fg="#718096",
                bg="#f0f4f8",
                font=("Helvetica", 12)
            ).pack(anchor="w")
            return

        for bar in bars:
            self.build_owner_bar_card(bar)

    def build_owner_bar_card(self, bar):
        card = tk.Frame(
            self.main_container,
            bg="white",
            relief="solid",
            borderwidth=1
        )
        card.pack(fill="x", pady=(0, 12))

        tk.Label(
            card,
            text=bar.get("name", "Unnamed Bar"),
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 14, "bold")
        ).pack(anchor="w", padx=20, pady=(16, 4))

        details = [
            f"Address: {bar.get('address', 'N/A')}",
            f"District: {bar.get('district', 'N/A')}",
            f"Bar ID: {bar.get('id', 'N/A')}",
        ]

        for detail in details:
            tk.Label(
                card,
                text=detail,
                fg="#718096",
                bg="white",
                font=("Helvetica", 11)
            ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Frame(card, bg="white", height=8).pack()
