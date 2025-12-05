import tkinter as tk
from tkinter import ttk
from tkinter import messagebox

THEME = {
    "bg": "#eef3fb",
    "card": "#ffffff",
    "primary": "#2563eb",
    "primary_hover": "#1d4ed8",
    "border": "#d1d5db",
    "text": "#111827",
    "muted": "#6b7280",
    "success": "#16a34a",
    "danger": "#dc2626",
    "warning": "#f59e0b",
}


class OwnerView:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Smart Bar Dashboard")
        self.root.configure(bg=THEME["bg"])
        self.root.geometry("1024x640")

        # Callbacks (wired by controller)
        self.on_apply = None
        self.on_reset = None
        self.on_notify = None
        self.on_open_map = None

        # Main layout
        self._build_layout()

    # ─────────────────────────────────────────────────────────────
    # PUBLIC API used by controller
    # ─────────────────────────────────────────────────────────────
    def set_callbacks(self, on_apply, on_reset, on_notify, on_open_map):
        self.on_apply = on_apply
        self.on_reset = on_reset
        self.on_notify = on_notify
        self.on_open_map = on_open_map

    def get_inputs(self):
        try:
            return {
                "dusk_threshold": int(self.dusk_entry.get()),
                "ldr": int(self.ldr_scale.get()),
                "air": int(self.air_scale.get()),
                "crowd": int(self.crowd_scale.get()),
            }
        except ValueError:
            messagebox.showerror("Invalid input", "Please enter valid numeric values.")
            return None

    def update_lights(self, lights_on: bool):
        if lights_on:
            self.light_status_label.configure(
                text="Lights: ON", fg=THEME["success"]
            )
        else:
            self.light_status_label.configure(
                text="Lights: OFF", fg=THEME["muted"]
            )

    def update_air(self, air_status: str):
        self.air_status_label.configure(text=f"Air quality: {air_status}")

        if air_status == "Good":
            self.air_status_label.configure(fg=THEME["success"])
        elif air_status == "Moderate":
            self.air_status_label.configure(fg=THEME["warning"])
        else:
            self.air_status_label.configure(fg=THEME["danger"])

    def update_cam(self, active: bool):
        if active:
            self.cam_status_label.configure(
                text="Camera Feed: ACTIVE", fg=THEME["primary"]
            )
        else:
            self.cam_status_label.configure(
                text="Camera Feed: OFFLINE", fg=THEME["danger"]
            )

    def show_air_quality_notification(self, bar_name, air_value):
        """
        Show a central notification window when air quality is high (AQI threshold exceeded).
        This is called by the controller when the AQI crosses the threshold from below.
        """
        popup = tk.Toplevel(self.root)
        popup.title("Air Quality Alert")
        popup.configure(bg=THEME["card"])
        popup.geometry("360x180")
        popup.transient(self.root)
        popup.grab_set()

        tk.Label(
            popup,
            text="High Air Pollution Detected",
            font=("Segoe UI", 12, "bold"),
            bg=THEME["card"],
            fg=THEME["danger"],
        ).pack(pady=(20, 10))

        tk.Label(
            popup,
            text=f"Location: {bar_name}",
            font=("Segoe UI", 10),
            bg=THEME["card"],
            fg=THEME["text"],
        ).pack()

        tk.Label(
            popup,
            text=f"AQI: {air_value}",
            font=("Segoe UI", 10),
            bg=THEME["card"],
            fg=THEME["text"],
        ).pack(pady=(0, 10))

        tk.Button(
            popup,
            text="Acknowledge",
            command=popup.destroy,
            bg=THEME["primary"],
            fg="white",
            font=("Segoe UI", 10, "bold"),
            bd=0,
            padx=12,
            pady=6,
            activebackground=THEME["primary_hover"],
        ).pack(pady=(0, 15))

    # ─────────────────────────────────────────────────────────────
    # LAYOUT
    # ─────────────────────────────────────────────────────────────
    def _build_layout(self):
        # Root grid
        self.root.columnconfigure(0, weight=3)
        self.root.columnconfigure(1, weight=2)
        self.root.rowconfigure(0, weight=1)

        # Left: main controls and live status
        left_frame = tk.Frame(self.root, bg=THEME["bg"])
        left_frame.grid(row=0, column=0, sticky="nsew", padx=16, pady=16)

        # Right: charts / info
        right_frame = tk.Frame(self.root, bg=THEME["bg"])
        right_frame.grid(row=0, column=1, sticky="nsew", padx=(0, 16), pady=16)

        left_frame.rowconfigure(1, weight=1)
        right_frame.rowconfigure(1, weight=1)

        # Header
        self._build_header(left_frame)

        # Content
        content = tk.Frame(left_frame, bg=THEME["bg"])
        content.grid(row=1, column=0, sticky="nsew", pady=(8, 0))
        content.columnconfigure(0, weight=1)
        content.columnconfigure(1, weight=1)

        # Left column: inputs
        self._build_inputs_card(content)

        # Right column: live status
        self._build_status_card(content)

        # Right side: info and charts
        self._build_info_card(right_frame)
        self._build_bar_chart_card(right_frame)

    # ─────────────────────────────────────────────────────────────
    # HEADER
    # ─────────────────────────────────────────────────────────────
    def _build_header(self, parent):
        card = tk.Frame(parent, bg=THEME["card"], bd=1, relief="solid")
        card.grid(row=0, column=0, sticky="ew")

        # Layout configuration
        card.columnconfigure(0, weight=1)
        card.columnconfigure(1, weight=0)

        title_frame = tk.Frame(card, bg=THEME["card"])
        title_frame.grid(row=0, column=0, sticky="w", padx=16, pady=12)

        tk.Label(
            title_frame,
            text="Smart Bar Owner Dashboard",
            font=("Segoe UI", 14, "bold"),
            bg=THEME["card"],
            fg=THEME["text"],
        ).pack(anchor="w")

        tk.Label(
            title_frame,
            text="Adjust sensors and monitor your bar in real time.",
            font=("Segoe UI", 10),
            bg=THEME["card"],
            fg=THEME["muted"],
        ).pack(anchor="w", pady=(2, 0))

        # Map button
        self.map_button = tk.Button(
            card,
            text="Crowdedness Map",
            font=("Segoe UI", 10, "bold"),
            bg=THEME["primary"],
            fg="white",
            bd=0,
            padx=10,
            pady=6,
            activebackground=THEME["primary_hover"],
        )
        self.map_button.grid(row=0, column=1, padx=16, pady=12)

    # ─────────────────────────────────────────────────────────────
    # INPUTS CARD
    # ─────────────────────────────────────────────────────────────
    def _build_inputs_card(self, parent):
        card = tk.Frame(parent, bg=THEME["card"], bd=1, relief="solid")
        card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        card.columnconfigure(1, weight=1)

        tk.Label(
            card,
            text="Sensor Inputs",
            font=("Segoe UI", 11, "bold"),
            bg=THEME["card"],
            fg=THEME["text"],
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=12, pady=(10, 6))

        # Dusk threshold
        tk.Label(
            card,
            text="Dusk threshold (LDR):",
            font=("Segoe UI", 10),
            bg=THEME["card"],
            fg=THEME["muted"],
        ).grid(row=1, column=0, sticky="w", padx=12, pady=(0, 4))

        self.dusk_entry = ttk.Entry(card, width=8)
        self.dusk_entry.insert(0, "30")
        self.dusk_entry.grid(row=1, column=1, sticky="w", pady=(0, 4))

        # LDR
        tk.Label(
            card,
            text="Ambient light (LDR value):",
            font=("Segoe UI", 10),
            bg=THEME["card"],
            fg=THEME["muted"],
        ).grid(row=2, column=0, sticky="w", padx=12, pady=(4, 0))

        self.ldr_scale = tk.Scale(
            card, from_=0, to=100, orient="horizontal", bg=THEME["card"], length=200
        )
        self.ldr_scale.set(50)
        self.ldr_scale.grid(row=2, column=1, sticky="w", pady=(4, 0))

        # Air quality
        tk.Label(
            card,
            text="Air quality (AQI):",
            font=("Segoe UI", 10),
            bg=THEME["card"],
            fg=THEME["muted"],
        ).grid(row=3, column=0, sticky="w", padx=12, pady=(4, 0))

        self.air_scale = tk.Scale(
            card, from_=0, to=200, orient="horizontal", bg=THEME["card"], length=200
        )
        self.air_scale.set(50)
        self.air_scale.grid(row=3, column=1, sticky="w", pady=(4, 0))

        # Crowd
        tk.Label(
            card,
            text="Crowd level (people):",
            font=("Segoe UI", 10),
            bg=THEME["card"],
            fg=THEME["muted"],
        ).grid(row=4, column=0, sticky="w", padx=12, pady=(4, 0))

        self.crowd_scale = tk.Scale(
            card, from_=0, to=120, orient="horizontal", bg=THEME["card"], length=200
        )
        self.crowd_scale.set(40)
        self.crowd_scale.grid(row=4, column=1, sticky="w", pady=(4, 8))

        # Buttons
        btn_frame = tk.Frame(card, bg=THEME["card"])
        btn_frame.grid(row=5, column=0, columnspan=2, sticky="e", padx=12, pady=(4, 10))

        self.apply_btn = tk.Button(
            btn_frame,
            text="Apply",
            font=("Segoe UI", 10, "bold"),
            bg=THEME["primary"],
            fg="white",
            bd=0,
            padx=14,
            pady=6,
            activebackground=THEME["primary_hover"],
        )
        self.apply_btn.pack(side="left", padx=(0, 6))

        self.reset_btn = tk.Button(
            btn_frame,
            text="Reset",
            font=("Segoe UI", 10),
            bg=THEME["card"],
            fg=THEME["text"],
            bd=1,
            padx=12,
            pady=5,
        )
        self.reset_btn.pack(side="left")

    # ─────────────────────────────────────────────────────────────
    # STATUS CARD
    # ─────────────────────────────────────────────────────────────
    def _build_status_card(self, parent):
        card = tk.Frame(parent, bg=THEME["card"], bd=1, relief="solid")
        card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        card.columnconfigure(0, weight=1)

        tk.Label(
            card,
            text="Live Status",
            font=("Segoe UI", 11, "bold"),
            bg=THEME["card"],
            fg=THEME["text"],
        ).grid(row=0, column=0, sticky="w", padx=12, pady=(10, 6))

        # Lights
        self.light_status_label = tk.Label(
            card,
            text="Lights: OFF",
            font=("Segoe UI", 10, "bold"),
            bg=THEME["card"],
            fg=THEME["muted"],
        )
        self.light_status_label.grid(row=1, column=0, sticky="w", padx=12, pady=(4, 0))

        # Air
        self.air_status_label = tk.Label(
            card,
            text="Air quality: Good",
            font=("Segoe UI", 10, "bold"),
            bg=THEME["card"],
            fg=THEME["success"],
        )
        self.air_status_label.grid(row=2, column=0, sticky="w", padx=12, pady=(4, 0))

        # Camera
        self.cam_status_label = tk.Label(
            card,
            text="Camera Feed: ACTIVE",
            font=("Segoe UI", 10, "bold"),
            bg=THEME["card"],
            fg=THEME["primary"],
        )
        self.cam_status_label.grid(row=3, column=0, sticky="w", padx=12, pady=(4, 8))

        # Notify floor staff
        self.notify_btn = tk.Button(
            card,
            text="Notify Floor Staff",
            font=("Segoe UI", 10, "bold"),
            bg=THEME["warning"],
            fg="white",
            bd=0,
            padx=12,
            pady=6,
        )
        self.notify_btn.grid(row=4, column=0, sticky="e", padx=12, pady=(8, 12))

    # ─────────────────────────────────────────────────────────────
    # RIGHT SIDE: INFO + BAR CHART
    # ─────────────────────────────────────────────────────────────
    def _build_info_card(self, parent):
        card = tk.Frame(parent, bg=THEME["card"], bd=1, relief="solid")
        card.grid(row=0, column=0, sticky="ew")
        card.columnconfigure(0, weight=1)

        tk.Label(
            card,
            text="Smart Bar Recommendations",
            font=("Segoe UI", 11, "bold"),
            bg=THEME["card"],
            fg=THEME["text"],
        ).grid(row=0, column=0, sticky="w", padx=12, pady=(10, 4))

        text = (
            "• Keep lights ON when ambient LDR is below the dusk threshold.\n"
            "• Monitor AQI: maintain good ventilation when AQI rises.\n"
            "• Watch crowd levels to avoid excessive noise or discomfort.\n"
            "• Use the crowdedness map to compare your bar with others."
        )
        tk.Label(
            card,
            text=text,
            justify="left",
            font=("Segoe UI", 9),
            bg=THEME["card"],
            fg=THEME["muted"],
        ).grid(row=1, column=0, sticky="w", padx=12, pady=(0, 10))

    def _build_bar_chart_card(self, parent):
        card = tk.Frame(parent, bg=THEME["card"], bd=1, relief="solid")
        card.grid(row=1, column=0, sticky="nsew", pady=(8, 0))
        card.columnconfigure(0, weight=1)
        card.rowconfigure(1, weight=1)

        tk.Label(
            card,
            text="Current Readings Overview",
            font=("Segoe UI", 11, "bold"),
            bg=THEME["card"],
            fg=THEME["text"],
        ).grid(row=0, column=0, sticky="w", padx=12, pady=(10, 4))

        # Simple bar-like visual using canvas
        self.chart_canvas = tk.Canvas(card, bg=THEME["card"], height=180, highlightthickness=0)
        self.chart_canvas.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 10))

        self._draw_chart_axes()

        # Bars for LDR, Air, Crowd
        self.ldr_bar = self.chart_canvas.create_rectangle(60, 180, 120, 180, fill=THEME["primary"])
        self.air_bar = self.chart_canvas.create_rectangle(160, 180, 220, 180, fill=THEME["success"])
        self.crowd_bar = self.chart_canvas.create_rectangle(260, 180, 320, 180, fill=THEME["warning"])

        # Labels
        self.chart_canvas.create_text(90, 190, text="LDR", font=("Segoe UI", 9))
        self.chart_canvas.create_text(190, 190, text="AQI", font=("Segoe UI", 9))
        self.chart_canvas.create_text(290, 190, text="Crowd", font=("Segoe UI", 9))

    def _draw_chart_axes(self):
        c = self.chart_canvas
        c.create_line(40, 20, 40, 180)
        c.create_line(40, 180, 340, 180)

    def update_chart(self, ldr, air, crowd):
        # Normalise for 0–100, 0–200, 0–120
        ldr_h = 160 * (1 - min(max(ldr, 0), 100) / 100)
        air_h = 160 * (1 - min(max(air, 0), 200) / 200)
        crowd_h = 160 * (1 - min(max(crowd, 0), 120) / 120)

        self.chart_canvas.coords(self.ldr_bar, 60, ldr_h + 20, 120, 180)
        self.chart_canvas.coords(self.air_bar, 160, air_h + 20, 220, 180)
        self.chart_canvas.coords(self.crowd_bar, 260, crowd_h + 20, 320, 180)
