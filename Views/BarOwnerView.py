import tkinter as tk
import customtkinter as ctk
from Views.BaseView import BaseView

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

class BarOwnerView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Bar Owner Loaded")

        self.sub_role_label.config(text="Smart Venue Dashboard")
        self.role_label.config(text="Bar Owner")
        self.subtitle_label.config(
            text="📡 Automatic monitoring from the sensor hub. Display-only dashboard."
        )

    def on_show(self):
        super().on_show()
        self.clear_main()
        self.build_dashboard()

    def build_dashboard(self):
        bar = self.controller.get_bar_by_owner()
        sensor_data = self.controller.get_bar_sensor_data_for_owner()

        lux_value = sensor_data.get("lux_value", 1000)
        aqi_value = sensor_data.get("aqi_value", 50)
        distance_cm = sensor_data.get("distance_cm", 100)
        people_count = sensor_data.get("people_count", 0)
        capacity = 160

        if bar:
            capacity = bar.get("capacity") or 160
            self.role_label.config(text=f"Bar Owner — {bar['name']}")
            self.sub_role_label.config(
                text=f"Smart Venue Dashboard · {bar['district']}"
            )

        max_dist = 200
        occupancy_pct = max(0, min(1, (max_dist - distance_cm) / max_dist))
        guests = int(occupancy_pct * capacity)

        grid = tk.Frame(self.main_container, bg="#f0f4f8")
        grid.pack(fill="x", pady=(0, 16))
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)
        grid.columnconfigure(2, weight=1)

        self.build_light_card(grid, lux_value)
        self.build_air_card(grid, aqi_value)
        self.build_crowd_card(grid, guests, capacity, people_count)
        self.build_info_card()

    # -----------------------
    # Ambient Light Card
    # -----------------------
    def build_light_card(self, parent, lux_value: float = 1000):
        card = ctk.CTkFrame(
            parent,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0"
        )
        card.grid(row=0, column=0, padx=(0, 8), sticky="nsew")

        tk.Label(
            card, text="Ambient Light & Outdoor Lights",
            fg="#2d3748", bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(anchor="w", padx=16, pady=(16, 2))

        tk.Label(
            card, text="LDR sensor decides when facade lights turn on.",
            fg="#a0aec0", bg="white", font=("Helvetica", 10)
        ).pack(anchor="w", padx=16, pady=(0, 12))

        metric = tk.Frame(card, bg="white")
        metric.pack(fill="x", padx=16)

        tk.Label(metric, text="💡", bg="white",
                 font=("Helvetica", 16)).pack(side="left", padx=(0, 6))
        tk.Label(metric, text="Ambient light:",
                 fg="#4a5568", bg="white",
                 font=("Helvetica", 11)).pack(side="left")

        tk.Label(metric, text=f"{int(lux_value)} lx",
                 fg="#0C447C", bg="#E6F1FB",
                 font=("Helvetica", 11, "bold"),
                 padx=8, pady=3).pack(side="right")

        bar_bg = tk.Frame(card, bg="#e2e8f0", height=6)
        bar_bg.pack(fill="x", padx=16, pady=(8, 4))
        bar_bg.pack_propagate(False)
        pct = min(lux_value, 1000) / 1000
        tk.Frame(bar_bg, bg="#378ADD", height=6).place(relwidth=pct, relheight=1)

        is_on = lux_value < 30
        status_text = "Lights: ON (low light)" if is_on else "Lights: OFF (daylight)"
        status_color = "#A32D2D" if is_on else "#27500A"
        tk.Label(card, text=status_text,
                 fg=status_color, bg="white",
                 font=("Helvetica", 10, "bold")).pack(anchor="w", padx=16, pady=(0, 8))

        tk.Frame(card, bg="#e2e8f0", height=1).pack(fill="x", padx=16, pady=(0, 8))

        for dot_color, text in [
            ("#27500A", "Lights turn ON automatically when lux < 30"),
            ("#378ADD", f"Current: {'low light' if is_on else 'bright daylight'}")
        ]:
            row = tk.Frame(card, bg="white")
            row.pack(fill="x", padx=16, pady=(0, 4))
            c = tk.Canvas(row, width=8, height=8, bg="white", highlightthickness=0)
            c.pack(side="left", padx=(0, 6))
            c.create_oval(1, 1, 7, 7, fill=dot_color, outline="")
            tk.Label(row, text=text, fg="#718096", bg="white",
                     font=("Helvetica", 10),
                     wraplength=180, justify="left").pack(side="left")

        tk.Frame(card, bg="white", height=8).pack()

    # -----------------------
    # Air Quality Card
    # -----------------------
    def build_air_card(self, parent, aqi_value: float = 50):
        card = ctk.CTkFrame(
            parent,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0"
        )
        card.grid(row=0, column=1, padx=8, sticky="nsew")

        tk.Label(
            card, text="Indoor Air Quality",
            fg="#2d3748", bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(anchor="w", padx=16, pady=(16, 2))

        tk.Label(
            card, text="Live AQI from the interior sensor.",
            fg="#a0aec0", bg="white", font=("Helvetica", 10)
        ).pack(anchor="w", padx=16, pady=(0, 12))

        metric = tk.Frame(card, bg="white")
        metric.pack(fill="x", padx=16)

        tk.Label(metric, text="🌿", bg="white",
                 font=("Helvetica", 16)).pack(side="left", padx=(0, 6))
        tk.Label(metric, text="AQI:",
                 fg="#4a5568", bg="white",
                 font=("Helvetica", 11)).pack(side="left")

        if aqi_value <= 50:
            badge_fg, badge_bg = "#27500A", "#EAF3DE"
            bar_color = "#639922"
            status_text = "Air quality: Good"
            status_color = "#27500A"
        elif aqi_value <= 100:
            badge_fg, badge_bg = "#633806", "#FAEEDA"
            bar_color = "#EF9F27"
            status_text = "Moderate — monitor closely"
            status_color = "#633806"
        else:
            badge_fg, badge_bg = "#791F1F", "#FCEBEB"
            bar_color = "#E24B4A"
            status_text = "URGENT — Ventilate now!"
            status_color = "#A32D2D"

        tk.Label(metric, text=f"{int(aqi_value)} AQI",
                 fg=badge_fg, bg=badge_bg,
                 font=("Helvetica", 11, "bold"),
                 padx=8, pady=3).pack(side="right")

        bar_bg = tk.Frame(card, bg="#e2e8f0", height=6)
        bar_bg.pack(fill="x", padx=16, pady=(8, 4))
        bar_bg.pack_propagate(False)
        pct = min(aqi_value, 200) / 200
        tk.Frame(bar_bg, bg=bar_color, height=6).place(relwidth=pct, relheight=1)

        tk.Label(card, text=status_text,
                 fg=status_color, bg="white",
                 font=("Helvetica", 10, "bold")).pack(anchor="w", padx=16, pady=(0, 8))

        tk.Frame(card, bg="#e2e8f0", height=1).pack(fill="x", padx=16, pady=(0, 8))

        for dot_color, text in [
            ("#639922", "0–50: Good"),
            ("#EF9F27", "51–100: Moderate"),
            ("#E24B4A", "100+: Poor — ventilation needed")
        ]:
            row = tk.Frame(card, bg="white")
            row.pack(fill="x", padx=16, pady=(0, 4))
            c = tk.Canvas(row, width=8, height=8, bg="white", highlightthickness=0)
            c.pack(side="left", padx=(0, 6))
            c.create_oval(1, 1, 7, 7, fill=dot_color, outline="")
            tk.Label(row, text=text, fg="#718096", bg="white",
                     font=("Helvetica", 10)).pack(side="left")

        tk.Frame(card, bg="white", height=8).pack()

    # -----------------------
    # Crowd Card
    # -----------------------
    def build_crowd_card(self, parent, guests: int = 0,
                        capacity: int = 160, people_count: int = 0):
        card = ctk.CTkFrame(
            parent,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0"
        )
        card.grid(row=0, column=2, padx=(8, 0), sticky="nsew")

        tk.Label(
            card, text="Outdoor Seating & Crowd",
            fg="#2d3748", bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(anchor="w", padx=16, pady=(16, 2))

        tk.Label(
            card, text="Camera + ultrasonic crowd monitoring.",
            fg="#a0aec0", bg="white", font=("Helvetica", 10)
        ).pack(anchor="w", padx=16, pady=(0, 12))

        # Camera count row
        cam_row = tk.Frame(card, bg="white")
        cam_row.pack(fill="x", padx=16, pady=(0, 6))
        tk.Label(cam_row, text="📷", bg="white",
                font=("Helvetica", 16)).pack(side="left", padx=(0, 6))
        tk.Label(cam_row, text="Camera count:",
                fg="#4a5568", bg="white",
                font=("Helvetica", 11)).pack(side="left")
        tk.Label(cam_row, text=f"{people_count} people",
                fg="#0C447C", bg="#E6F1FB",
                font=("Helvetica", 11, "bold"),
                padx=8, pady=3).pack(side="right")

        # Divider
        tk.Frame(card, bg="#e2e8f0", height=1).pack(fill="x", padx=16, pady=(0, 8))

        # Ultrasonic occupancy row
        metric = tk.Frame(card, bg="white")
        metric.pack(fill="x", padx=16)
        tk.Label(metric, text="👥", bg="white",
                font=("Helvetica", 16)).pack(side="left", padx=(0, 6))
        tk.Label(metric, text="Occupancy:",
                fg="#4a5568", bg="white",
                font=("Helvetica", 11)).pack(side="left")

        pct = min(guests, capacity) / capacity if capacity > 0 else 0
        if pct < 0.6:
            badge_fg, badge_bg = "#27500A", "#EAF3DE"
        elif pct < 0.85:
            badge_fg, badge_bg = "#633806", "#FAEEDA"
        else:
            badge_fg, badge_bg = "#791F1F", "#FCEBEB"

        tk.Label(metric, text=f"{guests} guests",
                fg=badge_fg, bg=badge_bg,
                font=("Helvetica", 11, "bold"),
                padx=8, pady=3).pack(side="right")

        bar_bg = tk.Frame(card, bg="#e2e8f0", height=6)
        bar_bg.pack(fill="x", padx=16, pady=(8, 4))
        bar_bg.pack_propagate(False)
        tk.Frame(bar_bg, bg="#378ADD", height=6).place(relwidth=pct, relheight=1)

        tk.Label(card, text=f"Capacity: {capacity} guests",
                fg="#718096", bg="white",
                font=("Helvetica", 10)).pack(anchor="w", padx=16, pady=(0, 8))

        # Camera feed placeholder
        cam_frame = tk.Frame(card, bg="#f0f4f8", height=80)
        cam_frame.pack(fill="x", padx=16, pady=(4, 16))
        cam_frame.pack_propagate(False)
        tk.Label(cam_frame, text="📷  Camera feed loading...",
                fg="#a0aec0", bg="#f0f4f8",
                font=("Helvetica", 11)).place(relx=0.5, rely=0.5, anchor="center")

    # -----------------------
    # How the System Reacts
    # -----------------------
    def build_info_card(self):
        card = ctk.CTkFrame(
            self.main_container,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0"
        )
        card.pack(fill="x", pady=(0, 16))

        tk.Label(
            card, text="How the System Reacts",
            fg="#2d3748", bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(anchor="w", padx=16, pady=(16, 12))

        info_grid = tk.Frame(card, bg="white")
        info_grid.pack(fill="x", padx=16, pady=(0, 16))
        info_grid.columnconfigure(0, weight=1)
        info_grid.columnconfigure(1, weight=1)
        info_grid.columnconfigure(2, weight=1)

        items = [
            "LDR Sensor: Lights turn ON when lux < 30.",
            "Camera: Tracks terrace crowd in real time.",
            "Air Quality Sensor: AQI > 100 requires ventilation.",
        ]

        for i, text in enumerate(items):
            row = tk.Frame(info_grid, bg="white")
            row.grid(row=0, column=i, padx=(0, 12), sticky="w")
            c = tk.Canvas(row, width=8, height=8, bg="white", highlightthickness=0)
            c.pack(side="left", padx=(0, 6))
            c.create_oval(1, 1, 7, 7, fill="#378ADD", outline="")
            tk.Label(row, text=text, fg="#718096", bg="white",
                     font=("Helvetica", 10),
                     wraplength=200, justify="left").pack(side="left")