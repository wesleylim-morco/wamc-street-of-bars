import tkinter as tk
from tkinter import Scrollbar, Listbox, END
from Views.BaseView import BaseView
import customtkinter as ctk

class CrowdednessMapView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Map Loaded")

        # Clean up base elements not needed on this view
        self.map_button.destroy()
        self.welcome_text.destroy()
        self.sub_role_label.destroy()
        self.hide_subtitle()

        # Header configurations
        self.header.configure(fg_color="#1e293b", height=80)
        self.header.pack_propagate(False)
        self.header_wrap.configure(bg="#0f172a")
        self.inner.configure(bg="#1e293b")

        self.role_label.config(
            text="🗺️  Live Bar Crowdedness Map",
            font=("Arial", 24, "bold"),
            bg="#1e293b",
            fg="#e0e7ff"
        )
        self.role_label.pack(side=tk.LEFT, padx=20, pady=10)

        self.last_text = "Last updated: --:--:--"
        try:
            self.last_text = f"Last updated: {self.model.last_update.strftime('%H:%M:%S')}"
        except Exception:
            pass

        self.back_btn = ctk.CTkButton(
            self.header,
            text="← Back",
            font=("Arial", 11),
            fg_color="#334155",
            hover_color="#475569",
            text_color="white",
            corner_radius=10,
            height=36,
            width=100,
            command=self.on_back_clicked
        )
        self.back_btn.pack(side=tk.RIGHT, padx=(10, 5), pady=10)
        

        self.update_label = tk.Label(
            self.header,
            text=self.last_text,
            font=("Arial", 11),
            bg="#1e293b",
            fg="#c4b5fd",
        )
        self.update_label.pack(side=tk.RIGHT, padx=(0, 10), pady=10)

        self.back_btn = tk.Button(
            self.header,
            text="← Back",
            font=("Arial", 11),
            bg="#334155",
            fg="white",
            relief=tk.FLAT,
            padx=10,
            pady=6,
            cursor="hand2",
            command=self.on_back_clicked
        )
        self.back_btn.pack(side=tk.RIGHT, padx=(10, 5), pady=10)
        self.update_label.pack(side=tk.RIGHT, padx=(0, 10), pady=10)

        # Main body configurations
        self.main_container.config(bg="#0f172a")
        self.main_frame.config(bg="#0f172a")

        self.map_frame = tk.Frame(
            self.main_container,
            bg="#1e293b",
            relief=tk.RIDGE,
            bd=3,
        )
        self.map_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))

        # Sidebar configurations
        self.sidebar_frame = tk.Frame(
            self.main_container,
            bg="#1e293b",
            width=350,
            relief=tk.RIDGE,
            bd=3,
        )
        self.sidebar_frame.pack(side=tk.RIGHT, fill=tk.Y)
        self.sidebar_frame.pack_propagate(False)

        # Sidebar legend label
        tk.Label(
            self.sidebar_frame,
            text="📊 Crowdedness Levels",
            font=("Arial", 14, "bold"),
            bg="#1e293b",
            fg="#e0e7ff",
        ).pack(pady=(10, 5))

        # Sidebar legend columns
        crowd_levels = {
            "empty":    {"color": "#10b981", "label": "Empty",    "range": "0-20%",   "icon": "😴"},
            "quiet":    {"color": "#34d399", "label": "Quiet",    "range": "20-40%",  "icon": "🍃"},
            "moderate": {"color": "#fbbf24", "label": "Moderate", "range": "40-60%",  "icon": "👥"},
            "busy":     {"color": "#fb923c", "label": "Busy",     "range": "60-80%",  "icon": "🔥"},
            "packed":   {"color": "#ef4444", "label": "Packed",   "range": "80-100%", "icon": "🚫"},
        }

        for level in crowd_levels.values():
            frame = tk.Frame(
                self.sidebar_frame,
                bg="#334155",
                bd=1,
                relief=tk.RAISED,
            )
            frame.pack(fill=tk.X, padx=10, pady=3)

            tk.Label(
                frame,
                text=level["icon"],
                font=("Arial", 16),
                bg=level["color"],
                width=3,
                bd=2,
                relief=tk.RAISED,
            ).pack(side=tk.LEFT, padx=5, pady=5)

            text = tk.Frame(frame, bg="#334155")
            text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)

            tk.Label(
                text,
                text=level["label"],
                font=("Arial", 11, "bold"),
                bg="#334155",
                fg="white",
                anchor=tk.W,
            ).pack(fill=tk.X)

            tk.Label(
                text,
                text=level["range"],
                font=("Arial", 9),
                bg="#334155",
                fg="#c4b5fd",
                anchor=tk.W,
            ).pack(fill=tk.X)

        # Bar list scroll area
        tk.Label(
            self.sidebar_frame,
            text="📍 All Bars",
            font=("Arial", 14, "bold"),
            bg="#1e293b",
            fg="#e0e7ff",
        ).pack(pady=(20, 10))

        list_container = tk.Frame(self.sidebar_frame, bg="#ffffff")
        list_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        scrollbar = Scrollbar(list_container)
        scrollbar.pack(side="right", fill="y")

        bars = self.controller.load_bars_from_json()

        mylist = Listbox(list_container, yscrollcommand=scrollbar.set)
        for bar in bars:
            mylist.insert(END, bar.get("name"))
        mylist.pack(side="left", fill="both")

        scrollbar.config(command=mylist.yview)

        # Map area
        tk.Label(
            self.map_frame,
            text="Map",
            bg="#1e293b",
            fg="white"
        ).pack()

    def on_back_clicked(self):
        self.controller.nav.go_back(fallback="Customer")