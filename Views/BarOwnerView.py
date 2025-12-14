import tkinter as tk
from tkinter import ttk

THEME = {
    "bg": "#dde6f5",
    "card": "#f9fbff",
    "card_border": "#c7d3eb",
    "text": "#0f172a",
    "muted": "#6b7280",
    "primary": "#3b82f6",
    "primary_soft": "#e0edff",
    "ok": "#16a34a",
    "warn": "#f59e0b",
    "alert": "#ef4444",
    "bar_bg": "#e3ebff",
}

def _setup_ttk():
    style = ttk.Style()
    try: style.theme_use("clam")
    except: pass

    style.configure("TLabel",
        background=THEME["card"], foreground=THEME["text"], font=("Segoe UI", 10)
    )
    style.configure("Muted.TLabel",
        background=THEME["card"], foreground=THEME["muted"], font=("Segoe UI", 10)
    )
    style.configure("H2.TLabel",
        background=THEME["card"], foreground=THEME["text"], font=("Segoe UI", 14, "bold")
    )

class BarOwnerView(tk.Frame):
    def __init__(self, master: tk.Misc, controller):
        super().__init__(master, bg="white")
        self.controller = controller 

        _setup_ttk()

        # Display-only labels
        self.lbl_lux = None
        self.lbl_lightline = None
        self.lbl_aqi = None
        self.lbl_aq_status = None
        self.lbl_occ = None
        self.occ_canvas = None
        self.occ_bar = None

        # Buttons bound later by controller
        self.notify_btn = None
        self.open_cam_btn = None

        # Build full UI
        self._build_structure()
        self._build_header()
        self._build_content()

        # Fix canvas content width after building UI
        self.after(80, self._force_canvas_resize)

    def _build_structure(self):
        # Header
        self.header = tk.Frame(self, bg=THEME["primary"], height=100)
        self.header.pack(fill=tk.X, side=tk.TOP)
        self.header.pack_propagate(False)

        # Body wrapper
        body = tk.Frame(self, bg=THEME["bg"])
        body.pack(fill=tk.BOTH, expand=True)

        # Scroll canvas
        self.canvas = tk.Canvas(body, bg=THEME["bg"], bd=0, highlightthickness=0)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = tk.Scrollbar(body, orient="vertical", command=self.canvas.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.configure(yscrollcommand=scrollbar.set)

        # Scrollable content frame
        self.scroll = tk.Frame(self.canvas, bg=THEME["bg"])
        self.canvas_window = self.canvas.create_window(0, 0, anchor="nw", window=self.scroll)

        def update_scroll(event):
            self.canvas.itemconfig(self.canvas_window, width=self.canvas.winfo_width())
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))

        self.scroll.bind("<Configure>", update_scroll)
        
        # Enable mousewheel scrolling
        self.canvas.bind_all("<MouseWheel>", lambda e: self.canvas.yview_scroll(int(-1*(e.delta/120)), "units"))

    def _force_canvas_resize(self):
        try:
            self.canvas.itemconfig(self.canvas_window, width=self.canvas.winfo_width())
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        except:
            pass

    # ──────────────────────────────────────────────
    # HEADER BAR
    # ──────────────────────────────────────────────
    def _build_header(self):
        left = tk.Frame(self.header, bg=THEME["primary"])
        left.pack(side=tk.LEFT, padx=24, pady=10)

        tk.Label(left, text="Smart Venue Dashboard",
                    bg=THEME["primary"], fg="#dbeafe",
                    font=("Segoe UI", 10, "bold")).pack(anchor="w")

        tk.Label(left, text="Bar Owner View",
                    bg=THEME["primary"], fg="white",
                    font=("Segoe UI", 20, "bold")).pack(anchor="w")
        
        # Welcome label (updated in refresh)
        self.welcome_label = tk.Label(
            left,
            text="Hello Dear Guest",
            bg=THEME["primary"],
            fg="#e0f2fe",
            font=("Segoe UI", 11, "bold")
        )
        self.welcome_label.pack(anchor="w", pady=(6, 0))

    # ──────────────────────────────────────────────
    # CARD FACTORY
    # ──────────────────────────────────────────────
    def _card(self, parent):
        frame = tk.Frame(
            parent,
            bg=THEME["card"],
            bd=0,
            highlightbackground=THEME["card_border"],
            highlightthickness=1
        )
        frame.pack(fill=tk.X, padx=14, pady=10)
        return frame

    # ──────────────────────────────────────────────
    # FULL CONTENT
    # ──────────────────────────────────────────────
    def _build_content(self):

        # Intro card
        intro = self._card(self.scroll)
        tk.Label(
            intro,
            text="📡 Automatic monitoring from the sensor hub.\nDisplay-only dashboard.",
            bg=THEME["card"], fg=THEME["muted"],
            font=("Segoe UI", 11), justify="left"
        ).pack(anchor="w", padx=20, pady=14)

        # Three-column layout - use proper grid for better responsiveness
        row = tk.Frame(self.scroll, bg=THEME["bg"])
        row.pack(fill=tk.BOTH, expand=True, padx=10, pady=(4, 10))
        
        # Configure columns to have equal weight
        row.columnconfigure(0, weight=1, uniform="col")
        row.columnconfigure(1, weight=1, uniform="col")
        row.columnconfigure(2, weight=1, uniform="col")

        # Build 3 columns using grid
        left_frame = tk.Frame(row, bg=THEME["bg"])
        left_frame.grid(row=0, column=0, sticky="nsew", padx=5)
        
        middle_frame = tk.Frame(row, bg=THEME["bg"])
        middle_frame.grid(row=0, column=1, sticky="nsew", padx=5)
        
        right_frame = tk.Frame(row, bg=THEME["bg"])
        right_frame.grid(row=0, column=2, sticky="nsew", padx=5)

        self._lighting_card(left_frame)
        self._air_card(left_frame)
        self._seating_card(middle_frame)
        self._logic_card(right_frame)

        # Footer row
        footer = self._card(self.scroll)
        inner = tk.Frame(footer, bg=THEME["card"])
        inner.pack(fill=tk.X, padx=18, pady=12)

        self.notify_btn = tk.Button(
            inner,
            text="Notify floor staff",
            bg=THEME["primary"],
            fg="white",
            activebackground="#2563eb",
            font=("Segoe UI", 10, "bold"),
            bd=0,
            padx=18,
            pady=8,
            cursor="hand2"
        )
        self.notify_btn.pack(side=tk.LEFT)

    # ──────────────────────────────────────────────
    # LIGHT CARD
    # ──────────────────────────────────────────────
    def _lighting_card(self, parent):
        card = self._card(parent)

        tk.Label(
            card, text="Ambient Light & Outdoor Lights",
            bg=THEME["card"], fg=THEME["text"],
            font=("Segoe UI", 13, "bold")
        ).pack(anchor="w", padx=18, pady=(12, 2))

        tk.Label(
            card, text="LDR sensor decides when facade lights turn on.",
            bg=THEME["card"], fg=THEME["muted"],
            font=("Segoe UI", 9)
        ).pack(anchor="w", padx=18)

        # Light value
        row = tk.Frame(card, bg=THEME["card"])
        row.pack(fill=tk.X, padx=18, pady=(12, 4))

        tk.Label(row, text="💡 Ambient light:", bg=THEME["card"], fg=THEME["muted"]
        ).pack(side=tk.LEFT)

        self.lbl_lux = tk.Label(
            row, text="— lx",
            bg=THEME["primary_soft"], fg=THEME["primary"],
            font=("Segoe UI", 10, "bold")
        )
        self.lbl_lux.pack(side=tk.RIGHT, ipadx=10, ipady=2)

        self.lbl_lightline = tk.Label(
            card, text="Lights: —",
            bg=THEME["card"], fg=THEME["muted"],
            font=("Segoe UI", 10, "bold")
        )
        self.lbl_lightline.pack(anchor="w", padx=18, pady=(6, 14))

    # ──────────────────────────────────────────────
    # AIR CARD
    # ──────────────────────────────────────────────
    def _air_card(self, parent):
        card = self._card(parent)

        tk.Label(
            card, text="Indoor Air Quality",
            bg=THEME["card"], fg=THEME["text"],
            font=("Segoe UI", 13, "bold")
        ).pack(anchor="w", padx=18, pady=(12, 2))

        tk.Label(
            card, text="Live AQI from the interior sensor.",
            bg=THEME["card"], fg=THEME["muted"],
            font=("Segoe UI", 9)
        ).pack(anchor="w", padx=18)

        # AQI value
        row = tk.Frame(card, bg=THEME["card"])
        row.pack(fill=tk.X, padx=18, pady=(12, 4))

        tk.Label(
            row, text="🍃 AQI:", bg=THEME["card"], fg=THEME["muted"]
        ).pack(side=tk.LEFT)

        self.lbl_aqi = tk.Label(
            row, text="— AQI",
            bg=THEME["primary_soft"], fg=THEME["primary"],
            font=("Segoe UI", 10, "bold")
        )
        self.lbl_aqi.pack(side=tk.RIGHT, ipadx=10, ipady=2)

        self.lbl_aq_status = tk.Label(
            card, text="—",
            bg=THEME["card"], fg=THEME["muted"],
            font=("Segoe UI", 10, "bold")
        )
        self.lbl_aq_status.pack(anchor="w", padx=18, pady=(6, 14))

    # ──────────────────────────────────────────────
    # CROWD CARD (WITH CAMERA BUTTON)
    # ──────────────────────────────────────────────
    def _seating_card(self, parent):
        card = self._card(parent)

        tk.Label(
            card, text="Outdoor Seating & Crowd",
            bg=THEME["card"], fg=THEME["text"],
            font=("Segoe UI", 13, "bold")
        ).pack(anchor="w", padx=18, pady=(12, 2))

        tk.Label(
            card, text="Camera counts terrace occupancy.",
            bg=THEME["card"], fg=THEME["muted"],
            font=("Segoe UI", 9)
        ).pack(anchor="w", padx=18)

        # Count row
        row = tk.Frame(card, bg=THEME["card"])
        row.pack(fill=tk.X, padx=18, pady=(12, 4))

        tk.Label(
            row, text="👥 Occupancy:",
            bg=THEME["card"], fg=THEME["muted"]
        ).pack(side=tk.LEFT)

        self.lbl_occ = tk.Label(
            row, text="— guests",
            bg=THEME["primary_soft"], fg=THEME["primary"],
            font=("Segoe UI", 10, "bold")
        )
        self.lbl_occ.pack(side=tk.RIGHT, ipadx=10, ipady=2)

        # Occupancy bar
        bar_frame = tk.Frame(card, bg=THEME["card"])
        bar_frame.pack(fill=tk.X, padx=18, pady=(8, 6))

        canvas = tk.Canvas(bar_frame, bg=THEME["card"], height=12, bd=0, highlightthickness=0)
        canvas.pack(fill=tk.X)

        canvas.create_rectangle(0, 4, 400, 8, fill=THEME["bar_bg"], outline="")
        self.occ_canvas = canvas
        self.occ_bar = canvas.create_rectangle(0, 4, 0, 8, fill=THEME["primary"], outline="")

        # Open Camera Feed Button
        btn_frame = tk.Frame(card, bg=THEME["card"])
        btn_frame.pack(anchor="w", padx=18, pady=(10, 14))

        self.open_cam_btn = tk.Button(
            btn_frame,
            text="Open camera feed",
            bg=THEME["primary"],
            fg="white",
            activebackground="#2563eb",
            activeforeground="white",
            bd=0,
            font=("Segoe UI", 10, "bold"),
            padx=16,
            pady=6,
            cursor="hand2"
        )
        self.open_cam_btn.pack(side=tk.LEFT)

    # ──────────────────────────────────────────────
    # LOGIC CARD
    # ──────────────────────────────────────────────
    def _logic_card(self, parent):
        card = self._card(parent)

        tk.Label(
            card, text="How the System Reacts",
            bg=THEME["card"], fg=THEME["text"],
            font=("Segoe UI", 13, "bold")
        ).pack(anchor="w", padx=18, pady=10)

        tk.Label(
            card,
            text=(
                "• LDR Sensor: Lights turn ON when lux < 30.\n\n"
                "• Camera: Tracks terrace crowd in real time.\n\n"
                "• Air Quality Sensor: AQI > 100 requires ventilation."
            ),
            bg=THEME["card"],
            fg=THEME["muted"],
            justify="left",
            font=("Segoe UI", 10),
            wraplength=260
        ).pack(anchor="w", padx=18, pady=(0, 16))

    # ──────────────────────────────────────────────
    # UPDATE FUNCTIONS (called from controller)
    # ──────────────────────────────────────────────
    def update_lights(self, on: bool, ldr_value: int):
        lux = ldr_value * 10
        self.lbl_lux.config(text=f"{lux} lx")

        self.lbl_lightline.config(
            text="Lights: ON (dusk)" if on else "Lights: OFF (daylight)",
            fg=THEME["ok"] if on else THEME["muted"]
        )

    def update_air(self, status_text: str, aqi_value: int):
        self.lbl_aqi.config(text=f"{aqi_value} AQI")

        if "Fresh" in status_text:
            color = THEME["ok"]
        elif "Open" in status_text or "ventilation" in status_text.lower():
            color = THEME["warn"]
        else:
            color = THEME["alert"]

        self.lbl_aq_status.config(text=status_text, fg=color)

    def update_cam(self, crowd_value: int):
        self.lbl_occ.config(text=f"{crowd_value} guests")

        frac = min(1.0, max(0.0, crowd_value / 120))
        width = int(frac * 400)
        self.occ_canvas.coords(self.occ_bar, 0, 4, width, 8)
    
    def on_show(self):
        """Called when view becomes visible"""
        self.refresh()
        # Force geometry update
        self.after(100, self._force_canvas_resize)
    
    def refresh(self):
        user = getattr(self.controller.model, "current_user", None)

        if user is not None:
            text = f"Hello Dear {user.role.title()} {user.name}"
        else:
            text = "Hello Dear Guest"

        self.welcome_label.config(text=text)
        
        # Force update to ensure everything is visible
        self.update_idletasks()
        self._force_canvas_resize()