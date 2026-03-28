import tkinter as tk
from tkinter import Scrollbar, Listbox, END
from Views.BaseView import BaseView
import customtkinter as ctk

class CrowdednessMapView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Map Loaded")

        self.map_button.destroy()
        self.welcome_text.destroy()
        self.sub_role_label.destroy()
        self.hide_subtitle()

        # Header
        self.header.configure(fg_color="#4da6ff", height=80)
        self.header.pack_propagate(False)
        self.header_wrap.configure(bg="#f0f4f8")
        self.inner.configure(bg="#4da6ff")

        self.role_label.config(
            text="Live Bar Crowdedness Map",
            font=("Helvetica", 20, "bold"),
            bg="#4da6ff",
            fg="white"
        )
        self.role_label.pack(side=tk.LEFT, padx=20, pady=10)

        self.last_text = "Last updated: --:--:--"
        try:
            self.last_text = f"Last updated: {self.model.last_update.strftime('%H:%M:%S')}"
        except Exception:
            pass

        self.back_btn = ctk.CTkButton(
            self.inner,
            text="← Back",
            font=("Helvetica", 11),
            fg_color="#1e88e5",
            hover_color="#1669c1",
            text_color="white",
            corner_radius=10,
            height=36,
            width=100,
            command=self.on_back_clicked
        )
        self.back_btn.pack(side=tk.RIGHT, padx=(10, 5), pady=10)

        self.update_label = tk.Label(
            self.inner,
            text=self.last_text,
            font=("Helvetica", 10),
            bg="#4da6ff",
            fg="#cce5ff",
        )
        self.update_label.pack(side=tk.RIGHT, padx=(0, 10), pady=10)

        # Main body
        self.main_container.config(bg="#f0f4f8")
        self.main_frame.config(bg="#f0f4f8")

        # Map frame
        self.map_frame = ctk.CTkFrame(
            self.main_container,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0"
        )
        self.map_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 12))

        tk.Label(
            self.map_frame,
            text="🗺️  Map coming soon...",
            fg="#a0aec0",
            bg="white",
            font=("Helvetica", 13)
        ).place(relx=0.5, rely=0.5, anchor="center")

        # Sidebar
        self.sidebar_frame = ctk.CTkFrame(
            self.main_container,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0",
            width=300
        )
        self.sidebar_frame.pack(side=tk.RIGHT, fill=tk.Y)
        self.sidebar_frame.pack_propagate(False)

        # Crowdedness Levels title
        tk.Label(
            self.sidebar_frame,
            text="Crowdedness Levels",
            font=("Helvetica", 13, "bold"),
            bg="white",
            fg="#2d3748",
        ).pack(anchor="w", padx=16, pady=(16, 8))

        # Legend
        crowd_levels = [
            {"color": "#10b981", "label": "Empty",    "range": "0–20%"},
            {"color": "#34d399", "label": "Quiet",    "range": "20–40%"},
            {"color": "#fbbf24", "label": "Moderate", "range": "40–60%"},
            {"color": "#fb923c", "label": "Busy",     "range": "60–80%"},
            {"color": "#ef4444", "label": "Packed",   "range": "80–100%"},
        ]

        for level in crowd_levels:
            row = tk.Frame(self.sidebar_frame, bg="white")
            row.pack(fill=tk.X, padx=16, pady=4)

            dot = tk.Canvas(row, width=12, height=12, bg="white",
                            highlightthickness=0)
            dot.pack(side=tk.LEFT, padx=(0, 10))
            dot.create_oval(1, 1, 11, 11, fill=level["color"], outline="")

            tk.Label(
                row,
                text=level["label"],
                font=("Helvetica", 11, "bold"),
                bg="white",
                fg="#2d3748"
            ).pack(side=tk.LEFT)

            tk.Label(
                row,
                text=level["range"],
                font=("Helvetica", 10),
                bg="white",
                fg="#a0aec0"
            ).pack(side=tk.RIGHT)

            tk.Frame(self.sidebar_frame, bg="#e2e8f0", height=1).pack(
                fill=tk.X, padx=16
            )

        # Divider
        tk.Frame(self.sidebar_frame, bg="#e2e8f0", height=1).pack(
            fill=tk.X, padx=16, pady=(8, 0)
        )

        # All Bars title
        tk.Label(
            self.sidebar_frame,
            text="All Bars",
            font=("Helvetica", 13, "bold"),
            bg="white",
            fg="#2d3748",
        ).pack(anchor="w", padx=16, pady=(12, 8))

        # Bars list
        list_container = tk.Frame(self.sidebar_frame, bg="white")
        list_container.pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 16))

        scrollbar = Scrollbar(list_container)
        scrollbar.pack(side="right", fill="y")

        bars = self.controller.load_bars_from_json()

        mylist = Listbox(
            list_container,
            yscrollcommand=scrollbar.set,
            bg="white",
            fg="#2d3748",
            font=("Helvetica", 11),
            relief="flat",
            borderwidth=0,
            highlightthickness=0,
            selectbackground="#E6F1FB",
            selectforeground="#0C447C"
        )
        for bar in bars:
            mylist.insert(END, bar.get("name"))
        mylist.pack(side="left", fill="both", expand=True)

        scrollbar.config(command=mylist.yview)

    def on_back_clicked(self):
        self.controller.nav.go_back(fallback="Customer")