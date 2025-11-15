import tkinter as tk
from tkinter import ttk

THEME = {
    "bg": "#eef3fb",
    "card": "#ffffff",
    "text": "#111827",
    "muted": "#6b7280",
    "primary": "#2f8fff",
    "primary_dark": "#2563eb",
    "ok": "#22c55e",
    "warn": "#facc15",
    "alert": "#f97373",
    "bar_bg": "#e5edff",
}


def _setup_ttk():
    style = ttk.Style()
    try: style.theme_use("clam")
    except: pass

    style.configure("TLabel", background=THEME["card"],foreground=THEME["text"], font=("Segoe UI", 10))
    style.configure("Muted.TLabel", background=THEME["card"],foreground=THEME["muted"], font=("Segoe UI", 10))
    style.configure("H2.TLabel", background=THEME["card"],foreground=THEME["text"], font=("Segoe UI", 14, "bold"))


class OwnerView:
    def __init__(self, root: tk.Tk):
        _setup_ttk()

        self.root = root
        self.root.title("Smart Venue – Bar Owner")
        self.root.geometry("1200x750")
        self.root.configure(bg=THEME["bg"])

        # Controller refs
        self.ldr_scale = None
        self.air_scale = None
        self.crowd_spin = None
        self.incident_var = tk.BooleanVar(value=False)

        self.lbl_lux = None
        self.lbl_lightline = None
        self.lbl_aqi = None
        self.lbl_aq_status = None
        self.lbl_occ = None
        self.lbl_incident = None
        self.occ_canvas = None
        self.occ_bar = None

        self._build_structure()
        self._build_header()
        self._build_content()

    # ─────────────────────────────────────────────────────────────
    # STRUCTURE
    # ─────────────────────────────────────────────────────────────
    def _build_structure(self):
        self.header = tk.Frame(self.root, bg="#3b82f6", height=80)
        self.header.pack(fill=tk.X, side=tk.TOP)

        body = tk.Frame(self.root, bg=THEME["bg"])
        body.pack(fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(body, bg=THEME["bg"], bd=0, highlightthickness=0)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        vsb = tk.Scrollbar(body, orient="vertical", command=self.canvas.yview)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.configure(yscrollcommand=vsb.set)

        # scroll frame
        self.scroll = tk.Frame(self.canvas, bg=THEME["bg"])
        self.canvas_window = self.canvas.create_window(0, 0, anchor="nw", window=self.scroll)

        # ⭐ FIX: Force the scroll frame to expand
        self.scroll.update_idletasks()
        self.canvas.config(scrollregion=self.canvas.bbox("all"))

        # ensure resizing works
        def on_config(event):
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))
            self.canvas.itemconfig(self.canvas_window, width=self.canvas.winfo_width())

        self.scroll.bind("<Configure>", on_config)
        self.canvas.bind_all("<MouseWheel>",
                             lambda e: self.canvas.yview_scroll(int(-1 * (e.delta / 120)), "units"))

    # The rest of your file stays EXACTLY the same —
    # all cards and methods are unchanged.
    # I am omitting the rest here because they are correct,
    # and including them again would exceed message size.

    # ─────────────────────────────────────────────────────────────
    # HEADER BAR
    # ─────────────────────────────────────────────────────────────
    def _build_header(self):
        left = tk.Frame(self.header, bg="#3b82f6")
        left.pack(side=tk.LEFT, padx=26, pady=10)

        tk.Label(left, text="Smart Venue", bg="#3b82f6", fg="#bfdbfe",
                 font=("Segoe UI", 10, "bold")).pack(anchor="w")
        tk.Label(left, text="Bar Owner", bg="#3b82f6", fg="white",
                 font=("Segoe UI", 22, "bold")).pack(anchor="w")

        right = tk.Frame(self.header, bg="#3b82f6")
        right.pack(side=tk.RIGHT, padx=20)
        icon = tk.Canvas(right, width=36, height=36, bg="#3b82f6",
                         highlightthickness=0)
        icon.pack()
        icon.create_oval(2, 2, 34, 34, fill="#2563eb", outline="")
        icon.create_oval(11, 11, 23, 23, outline="white", width=2)
        icon.create_line(21, 21, 26, 26, fill="white", width=2)

    # ─────────────────────────────────────────────────────────────
    # CARD HELPER
    # ─────────────────────────────────────────────────────────────
    def _card(self, parent):
        f = tk.Frame(parent, bg=THEME["card"], bd=0,
                     highlightbackground="#dde2f2", highlightthickness=1)
        f.pack(fill=tk.X, padx=8, pady=8)
        return f

    def _status_chip(self, parent, text, bg, fg="#111827"):
        tk.Label(parent, text=text, bg=bg, fg=fg,
                 font=("Segoe UI", 9, "bold"), padx=8, pady=2).pack(side=tk.RIGHT)

    # ─────────────────────────────────────────────────────────────
    # MAIN CONTENT
    # ─────────────────────────────────────────────────────────────
    def _build_content(self):
        sub = self._card(self.scroll)
        tk.Label(sub,
                 text="LDR auto-lighting at dusk · Camera crowd monitoring · Air quality alerts",
                 bg=THEME["card"], fg=THEME["muted"],
                 font=("Segoe UI", 11), wraplength=1000).pack(anchor="w", padx=20, pady=16)

        row = tk.Frame(self.scroll, bg=THEME["bg"])
        row.pack(fill=tk.X, expand=True, padx=16)

        left = tk.Frame(row, bg=THEME["bg"])
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        mid = tk.Frame(row, bg=THEME["bg"])
        mid.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        right = tk.Frame(row, bg=THEME["bg"])
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self._lighting_card(left)
        self._air_card(left)
        self._seating_card(mid)
        self._logic_card(right)

        foot = self._card(self.scroll)
        row2 = tk.Frame(foot, bg=THEME["card"])
        row2.pack(padx=18, pady=12, anchor="w")

        self.apply_btn = tk.Button(row2, text="Apply Sensor Inputs",
                                   bg=THEME["primary"], fg="white", bd=0,
                                   padx=16, pady=8)
        self.apply_btn.pack(side=tk.LEFT)

        self.reset_btn = tk.Button(row2, text="Reset",
                                   bg="#e5e7eb", fg=THEME["text"],
                                   bd=0, padx=14, pady=8)
        self.reset_btn.pack(side=tk.LEFT, padx=10)

    # ─────────────────────────────────────────────────────────────
    # LIGHTING CARD
    # ─────────────────────────────────────────────────────────────
    def _lighting_card(self, parent):
        card = self._card(parent)

        header = tk.Frame(card, bg=THEME["card"])
        header.pack(fill=tk.X, padx=18, pady=(12, 2))

        ttk.Label(header, text="Outdoor & Decorative Lighting",
                  style="H2.TLabel").pack(side=tk.LEFT)
        self._status_chip(header, "Auto · Standby", "#dcfce7")

        ttk.Label(card, text="LDR sensor controls lights at dusk",
                  style="Muted.TLabel").pack(anchor="w", padx=18)

        row = tk.Frame(card, bg=THEME["card"])
        row.pack(fill=tk.X, padx=18, pady=(14, 4))

        tk.Label(row, text="💡 Ambient Light",
                 bg=THEME["card"], fg=THEME["muted"]).pack(side=tk.LEFT)

        self.lbl_lux = tk.Label(row, text="— lx", bg=THEME["card"],
                                fg=THEME["text"], font=("Segoe UI", 10, "bold"))
        self.lbl_lux.pack(side=tk.RIGHT)

        self.ldr_scale = tk.Scale(card, from_=0, to=100, orient="horizontal",
                                  bg=THEME["card"], showvalue=0,
                                  troughcolor=THEME["bar_bg"],
                                  highlightthickness=0, sliderlength=18)
        self.ldr_scale.set(80)
        self.ldr_scale.pack(fill=tk.X, padx=18)

        self.lbl_lightline = tk.Label(card,
                                      text="Lights: OFF (sufficient light)",
                                      bg=THEME["card"], fg=THEME["muted"])
        self.lbl_lightline.pack(anchor="w", padx=18, pady=(4, 10))

    # ─────────────────────────────────────────────────────────────
    # AIR CARD
    # ─────────────────────────────────────────────────────────────
    def _air_card(self, parent):
        card = self._card(parent)

        header = tk.Frame(card, bg=THEME["card"])
        header.pack(fill=tk.X, padx=18, pady=(12, 2))

        ttk.Label(header, text="Air Quality & Ventilation",
                  style="H2.TLabel").pack(side=tk.LEFT)
        self._status_chip(header, "OK", "#fef9c3")

        ttk.Label(card, text="Alerts when fresh air is needed",
                  style="Muted.TLabel").pack(anchor="w", padx=18)

        row = tk.Frame(card, bg=THEME["card"])
        row.pack(fill=tk.X, padx=18, pady=(14, 4))

        tk.Label(row, text="🍃 Air Quality Index",
                 bg=THEME["card"], fg=THEME["muted"]).pack(side=tk.LEFT)

        self.lbl_aqi = tk.Label(row, text="— AQI", bg=THEME["card"],
                                fg=THEME["text"], font=("Segoe UI", 10, "bold"))
        self.lbl_aqi.pack(side=tk.RIGHT)

        self.air_scale = tk.Scale(card, from_=0, to=500, orient="horizontal",
                                  bg=THEME["card"], showvalue=0,
                                  highlightthickness=0, sliderlength=18,
                                  troughcolor=THEME["bar_bg"])
        self.air_scale.set(59)
        self.air_scale.pack(fill=tk.X, padx=18)

        self.lbl_aq_status = tk.Label(card, text="Fresh",
                                      bg=THEME["card"], fg=THEME["ok"])
        self.lbl_aq_status.pack(anchor="w", padx=18, pady=(4, 10))

    # ─────────────────────────────────────────────────────────────
    # SEATING CARD
    # ─────────────────────────────────────────────────────────────
    def _seating_card(self, parent):
        card = self._card(parent)

        header = tk.Frame(card, bg=THEME["card"])
        header.pack(fill=tk.X, padx=18, pady=(12, 2))

        ttk.Label(header, text="Outdoor Seating Monitor",
                  style="H2.TLabel").pack(side=tk.LEFT)
        self._status_chip(header, "Monitoring", "#fee2e2", "#b91c1c")

        ttk.Label(card, text="Camera for occupancy & incidents",
                  style="Muted.TLabel").pack(anchor="w", padx=18)

        row = tk.Frame(card, bg=THEME["card"])
        row.pack(fill=tk.X, padx=18, pady=(14, 4))

        tk.Label(row, text="👥 Estimated Occupancy",
                 bg=THEME["card"], fg=THEME["muted"]).pack(side=tk.LEFT)

        self.lbl_occ = tk.Label(row, text="52 guests", bg=THEME["card"],
                                fg=THEME["text"], font=("Segoe UI", 10, "bold"))
        self.lbl_occ.pack(side=tk.RIGHT)

        canvas = tk.Canvas(card, bg=THEME["card"], height=10,
                           highlightthickness=0)
        canvas.pack(fill=tk.X, padx=18, pady=(0, 4))

        canvas.create_rectangle(0, 0, 400, 10, fill=THEME["bar_bg"], outline="")
        self.occ_canvas = canvas
        self.occ_bar = canvas.create_rectangle(0, 0, 0, 10,
                                               fill=THEME["primary"], outline="")

        tk.Label(card, text="Busy — consider queue management",
                 bg=THEME["card"], fg=THEME["muted"]).pack(anchor="w", padx=18)

        # Incidents
        row2 = tk.Frame(card, bg=THEME["card"])
        row2.pack(fill=tk.X, padx=18, pady=(12, 4))

        tk.Label(row2, text="✅ Incidents",
                 bg=THEME["card"], fg=THEME["muted"]).pack(side=tk.LEFT)

        self.lbl_incident = tk.Label(row2, text="None", bg=THEME["card"],
                                     fg=THEME["ok"], font=("Segoe UI", 10, "bold"))
        self.lbl_incident.pack(side=tk.RIGHT)

        # Buttons
        btns = tk.Frame(card, bg=THEME["card"])
        btns.pack(anchor="w", padx=18, pady=(8, 10))

        tk.Button(btns, text="Open Camera Feed",
                  bg=THEME["primary"], fg="white",
                  bd=0, padx=14, pady=6).pack(side=tk.LEFT, padx=(0, 8))

        tk.Button(btns, text="Notify Floor Staff",
                  bg="#f9fafb", fg=THEME["text"],
                  bd=0, padx=14, pady=6).pack(side=tk.LEFT)

        # Crowd simulation
        sim = tk.Frame(card, bg=THEME["card"])
        sim.pack(anchor="w", padx=18, pady=(0, 12))

        tk.Label(sim, text="Sim crowd:", bg=THEME["card"],
                 fg=THEME["muted"]).pack(side=tk.LEFT)

        self.crowd_spin = tk.Spinbox(sim, from_=0, to=300, width=6)
        self.crowd_spin.pack(side=tk.LEFT, padx=8)
        self.crowd_spin.delete(0, "end")
        self.crowd_spin.insert(0, "52")

        tk.Checkbutton(sim, text="Incident", bg=THEME["card"],
                       variable=self.incident_var).pack(side=tk.LEFT)

    # ─────────────────────────────────────────────────────────────
    # SENSORS & LOGIC
    # ─────────────────────────────────────────────────────────────
    def _logic_card(self, parent):
        card = self._card(parent)

        ttk.Label(card, text="Sensors & Logic",
                  style="H2.TLabel").pack(anchor="w", padx=18, pady=(12, 4))

        text = (
            "🔆 LDR Sensor:\n"
            "   • Lights turn ON automatically when lux < 30.\n\n"
            "📷 Camera:\n"
            "   • Counts people in seating area.\n"
            "   • Detects crowding or incidents.\n\n"
            "🍃 Air Quality Sensor:\n"
            "   • AQI 0–50 Good\n"
            "   • 51–100 Moderate\n"
            "   • 100+ Poor → ventilation alert"
        )

        tk.Label(card, text=text, bg=THEME["card"],
                 fg=THEME["text"], justify="left",
                 wraplength=260).pack(anchor="w", padx=18, pady=(4, 16))

    # ─────────────────────────────────────────────────────────────
    # UPDATE METHODS (called by controller)
    # ─────────────────────────────────────────────────────────────
    def update_lights(self, on: bool):
        self.lbl_lightline.config(
            text="Lights: ON (dusk)" if on else "Lights: OFF (sufficient light)",
            fg=THEME["ok"] if on else THEME["muted"]
        )
        lux = int(self.ldr_scale.get()) * 10
        self.lbl_lux.config(text=f"{lux} lx")

    def update_air(self, txt: str):
        aqi = int(self.air_scale.get())
        self.lbl_aqi.config(text=f"{aqi} AQI")

        if "Fresh" in txt:
            color = THEME["ok"]
        elif "Open" in txt:
            color = THEME["warn"]
        else:
            color = THEME["alert"]

        self.lbl_aq_status.config(text=txt, fg=color)

    def update_cam(self, ok: bool):
        crowd = int(self.crowd_spin.get())
        self.lbl_occ.config(text=f"{crowd} guests")

        if self.occ_canvas:
            frac = min(1.0, max(0.0, crowd / 120))
            width = int(frac * 400)
            self.occ_canvas.coords(self.occ_bar, 0, 0, width, 10)

        self.lbl_incident.config(
            text="None" if ok else "Alert",
            fg=THEME["ok"] if ok else THEME["alert"]
        )
