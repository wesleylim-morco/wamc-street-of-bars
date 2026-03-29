import tkinter as tk
import customtkinter as ctk
from Views.BaseView import BaseView

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


# ── colour helpers — exact palette from CrowdednessMapView ────────────────────

def _occupancy_color(pct: int) -> str:
    if pct < 20: return "#10b981"
    if pct < 40: return "#34d399"
    if pct < 60: return "#fbbf24"
    if pct < 80: return "#fb923c"
    return "#ef4444"


def _light_color(lux: int) -> str:
    if lux < 40:  return "#fecaca"
    if lux <= 70: return "#fef08a"
    return "#bbf7d0"


def _bar_status(occupancy: int, light: int) -> str:
    if occupancy >= 80 or light < 40:  return "alert"
    if occupancy >= 60 or light < 70:  return "warning"
    return "normal"


# ── view ──────────────────────────────────────────────────────────────────────

class CityCouncilView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("City Council Loaded")

        self.sub_role_label.config(text="Smart City")
        self.role_label.config(text="City Council")
        self.subtitle_label.config(
            text="Monitor occupancy and lighting levels across all registered venues"
        )

        self._add_report_buttons()

        self.active_tab  = "All Bars"
        self._bars_cache: list[dict] = []

        self.clear_main()
        self._build_stats_row()
        self._build_sidebar()       # pack right first
        self._build_content_area()  # left expands into remaining space
        self.reload_bars()

    # ── report buttons ────────────────────────────────────────────────────────

    def _add_report_buttons(self):
        right_frame = self.map_button.master
        self.map_button.pack_forget()

        btn_row = tk.Frame(right_frame, bg="#4da6ff")
        btn_row.pack(anchor="e")

        ctk.CTkButton(
            btn_row, text="📋  3-Day Report",
            fg_color="#22c55e", hover_color="#16a34a",
            text_color="white", corner_radius=12, height=36,
            font=("Helvetica", 12), command=self._on_3day_report,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            btn_row, text="📊  Weekly Report",
            fg_color="#22c55e", hover_color="#16a34a",
            text_color="white", corner_radius=12, height=36,
            font=("Helvetica", 12), command=self._on_weekly_report,
        ).pack(side="left", padx=(0, 8))

        self.map_button = ctk.CTkButton(
            btn_row, text="Crowdedness Map",
            fg_color="#1e88e5", hover_color="#1669c1",
            text_color="white", corner_radius=12, height=36,
            border_width=1, border_color="#90caf9",
            font=("Helvetica", 12),
            command=lambda: self.controller.nav.route("Map"),
        )
        self.map_button.pack(side="left")

    # ── stats row ─────────────────────────────────────────────────────────────

    def _build_stats_row(self):
        stats_row = tk.Frame(self.main_container, bg="#f0f4f8")
        stats_row.pack(fill="x", pady=(0, 16))

        self._stat_labels: dict[str, tk.Label] = {}

        for i, (title, key, color) in enumerate([
            ("Total Bars", "total",    "#4a5568"),
            ("Alerts",     "alerts",   "#ef4444"),
            ("Warnings",   "warnings", "#fbbf24"),
        ]):
            card = ctk.CTkFrame(stats_row, fg_color="white",
                                corner_radius=12, border_width=1,
                                border_color="#e2e8f0")
            card.grid(row=0, column=i, sticky="nsew",
                      padx=(0 if i == 0 else 12, 0))

            tk.Label(card, text=title, fg="#a0aec0", bg="white",
                     font=("Helvetica", 11)).pack(pady=(16, 2))

            lbl = tk.Label(card, text="—", fg=color, bg="white",
                           font=("Helvetica", 28, "bold"))
            lbl.pack(pady=(0, 16))
            self._stat_labels[key] = lbl

        stats_row.columnconfigure(0, weight=1)
        stats_row.columnconfigure(1, weight=1)
        stats_row.columnconfigure(2, weight=1)

    # ── sidebar ───────────────────────────────────────────────────────────────
    # Plain tk.Frame, no canvas, no pack_propagate — identical pattern to
    # CustomerView.build_side_bar(). Content is compact enough to always fit.
    # The Refresh button is packed last with no spacer above it.

    def _build_sidebar(self):
        self.info_box = tk.Frame(
            self.main_container,
            bg="white",
            width=300,
            relief="solid",
            borderwidth=1,
        )
        self.info_box.pack(side="right", fill="y")
        # No pack_propagate(False) — let children determine height naturally

        tk.Label(self.info_box, text="Signals & Thresholds",
                 fg="#2d3748", bg="white",
                 font=("Helvetica", 13, "bold"),
                 ).pack(anchor="w", padx=20, pady=(20, 12))

        # ── Occupancy ─────────────────────────────────────────────────────
        occ_wrap = tk.Frame(self.info_box, bg="white")
        occ_wrap.pack(fill="x", padx=20, pady=(0, 4))

        tk.Label(occ_wrap, text="👥  Occupancy", fg="#2d3748", bg="white",
                 font=("Helvetica", 11, "bold")).pack(anchor="w", pady=(0, 4))

        for color, label, rng in [
            ("#10b981", "Empty",    "0–20%"),
            ("#34d399", "Quiet",    "20–40%"),
            ("#fbbf24", "Moderate", "40–60%"),
            ("#fb923c", "Busy",     "60–80%"),
            ("#ef4444", "Packed",   "80–100%"),
        ]:
            row = tk.Frame(occ_wrap, bg="white")
            row.pack(fill="x", pady=1)

            dot = tk.Canvas(row, width=10, height=10, bg="white",
                            highlightthickness=0)
            dot.pack(side="left", padx=(0, 6))
            dot.create_oval(1, 1, 9, 9, fill=color, outline="")

            tk.Label(row, text=label, fg="#2d3748", bg="white",
                     font=("Helvetica", 10, "bold")).pack(side="left")
            tk.Label(row, text=rng, fg="#a0aec0", bg="white",
                     font=("Helvetica", 10)).pack(side="right")

            tk.Frame(occ_wrap, bg="#e2e8f0", height=1).pack(fill="x", pady=(1, 0))

        # ── Light Level ───────────────────────────────────────────────────
        ll_wrap = tk.Frame(self.info_box, bg="white")
        ll_wrap.pack(fill="x", padx=20, pady=(10, 4))

        tk.Label(ll_wrap, text="💡  Light Level", fg="#2d3748", bg="white",
                 font=("Helvetica", 11, "bold")).pack(anchor="w", pady=(0, 4))

        for color, label, rng in [
            ("#fecaca", "Low",    "<40"),
            ("#fef08a", "Medium", "40–70"),
            ("#bbf7d0", "High",   ">70"),
        ]:
            row = tk.Frame(ll_wrap, bg="white")
            row.pack(fill="x", pady=1)

            dot = tk.Canvas(row, width=10, height=10, bg="white",
                            highlightthickness=0)
            dot.pack(side="left", padx=(0, 6))
            dot.create_oval(1, 1, 9, 9, fill=color, outline="")

            tk.Label(row, text=label, fg="#2d3748", bg="white",
                     font=("Helvetica", 10, "bold")).pack(side="left")
            tk.Label(row, text=rng, fg="#a0aec0", bg="white",
                     font=("Helvetica", 10)).pack(side="right")

            tk.Frame(ll_wrap, bg="#e2e8f0", height=1).pack(fill="x", pady=(1, 0))

        # ── Divider ───────────────────────────────────────────────────────
        tk.Frame(self.info_box, bg="#e2e8f0", height=1).pack(
            fill="x", padx=16, pady=(12, 0))

        # ── Refresh button — packed directly, no spacer, always visible ───
        ctk.CTkButton(
            self.info_box,
            text="🔄  Refresh Data",
            fg_color="#4da6ff",
            hover_color="#3d96ef",
            text_color="white",
            corner_radius=10,
            height=38,
            font=("Helvetica", 12),
            command=self.reload_bars,
        ).pack(fill="x", padx=16, pady=14)

    # ── content area ──────────────────────────────────────────────────────────

    def _build_content_area(self):
        self.content_wrap = tk.Frame(self.main_container, bg="#f0f4f8")
        self.content_wrap.pack(side="left", fill="both", expand=True,
                               padx=(0, 20))

        self._build_tabs()

        self.canvas = tk.Canvas(self.content_wrap, bg="#f0f4f8",
                                highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True)

        self.scroll_bar = tk.Scrollbar(self.content_wrap, orient="vertical",
                                       command=self.canvas.yview)
        self.scroll_bar.pack(side="right", fill="y")
        self.canvas.configure(yscrollcommand=self.scroll_bar.set)

        self.cards_container = tk.Frame(self.canvas, bg="#f0f4f8")
        self.cards_window = self.canvas.create_window(
            (0, 0), window=self.cards_container, anchor="nw")

        self.cards_container.bind("<Configure>", self._on_cards_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _on_cards_configure(self, _e):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, e):
        self.canvas.itemconfig(self.cards_window, width=e.width)

    def _on_mousewheel(self, e):
        self.canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")

    # ── tabs ──────────────────────────────────────────────────────────────────

    def _build_tabs(self):
        tab_row = tk.Frame(self.content_wrap, bg="#f0f4f8")
        tab_row.pack(fill="x", pady=(0, 8))

        self._tab_btns: dict[str, ctk.CTkButton] = {}

        for name in ("All Bars", "Alerts", "Warnings"):
            active = name == self.active_tab
            btn = ctk.CTkButton(
                tab_row, text=name,
                fg_color="#4da6ff" if active else "#f0f4f8",
                text_color="white"  if active else "#718096",
                hover_color="#3d96ef",
                corner_radius=20, height=32, width=110,
                border_width=1,
                border_color="#4da6ff" if active else "#cbd5e0",
                font=("Helvetica", 11),
                command=lambda n=name: self._on_tab_click(n),
            )
            btn.pack(side="left", padx=(0, 8))
            self._tab_btns[name] = btn

    def _on_tab_click(self, name: str):
        self.active_tab = name
        for n, btn in self._tab_btns.items():
            active = n == name
            btn.configure(
                fg_color="#4da6ff" if active else "#f0f4f8",
                text_color="white"  if active else "#718096",
                border_color="#4da6ff" if active else "#cbd5e0",
            )
        self._render_cards()

    # ── data loading ──────────────────────────────────────────────────────────

    def reload_bars(self):
        # ── DISTRICT FILTER ───────────────────────────────────────────────
        # Each city council member is linked to exactly one district.
        # We read that district from the logged-in user and restrict the
        # bar list to only that district.  If for any reason the district
        # is unknown (e.g. user not yet linked in DB) we fall back to all bars.
        user = self.controller.model.current_user
        district = (user.district if user and hasattr(user, "district")
                    else "") or ""

        if district:
            raw = self.controller.load_bars_by_district(district)
        else:
            raw = self.controller.load_bars_from_json()

        enriched: list[dict] = []
        for b in raw:
            sensor = self.controller.get_sensor_data_by_district(
                b.get("district", ""))
            try:
                occupancy = int(sensor.get("crowd_density", 0))
            except (TypeError, ValueError):
                occupancy = 0
            try:
                light = int(sensor.get("air_quality", 75))
            except (TypeError, ValueError):
                light = 75

            enriched.append({
                **b,
                "occupancy":   occupancy,
                "light_level": light,
                "status":      _bar_status(occupancy, light),
            })

        self._bars_cache = enriched
        self._refresh_stats()
        self._refresh_tab_labels()
        self._render_cards()

    def _refresh_stats(self):
        alerts   = sum(1 for b in self._bars_cache if b["status"] == "alert")
        warnings = sum(1 for b in self._bars_cache if b["status"] == "warning")
        self._stat_labels["total"].config(text=str(len(self._bars_cache)))
        self._stat_labels["alerts"].config(text=str(alerts))
        self._stat_labels["warnings"].config(text=str(warnings))

    def _refresh_tab_labels(self):
        alerts   = sum(1 for b in self._bars_cache if b["status"] == "alert")
        warnings = sum(1 for b in self._bars_cache if b["status"] == "warning")
        self._tab_btns["All Bars"].configure(text="All Bars")
        self._tab_btns["Alerts"].configure(text=f"Alerts ({alerts})")
        self._tab_btns["Warnings"].configure(text=f"Warnings ({warnings})")

    # ── card rendering ────────────────────────────────────────────────────────

    def _render_cards(self):
        for w in self.cards_container.winfo_children():
            w.destroy()

        if self.active_tab == "Alerts":
            bars = [b for b in self._bars_cache if b["status"] == "alert"]
        elif self.active_tab == "Warnings":
            bars = [b for b in self._bars_cache if b["status"] == "warning"]
        else:
            bars = self._bars_cache

        if not bars:
            tk.Label(self.cards_container,
                     text="No bars to display for this filter.",
                     fg="#718096", bg="#f0f4f8",
                     font=("Helvetica", 11)
                     ).pack(anchor="w", pady=(20, 0))
            return

        for i, bar in enumerate(bars):
            r, c = divmod(i, 2)
            self._build_bar_card(bar, r, c)

        self.cards_container.columnconfigure(0, weight=1)
        self.cards_container.columnconfigure(1, weight=1)

    def _build_bar_card(self, bar: dict, row: int, col: int):
        occupancy: int = bar["occupancy"]
        light: int     = bar["light_level"]
        status: str    = bar["status"]

        badge_cfg = {
            "alert":   ("🚨  ALERT",   "#c53030", "#fed7d7"),
            "warning": ("⚠️  WARNING",  "#d69e2e", "#fef3c7"),
            "normal":  ("✔  NORMAL",   "#276749", "#c6f6d5"),
        }
        badge_text, badge_fg, badge_bg = badge_cfg[status]
        occ_pct   = min(occupancy, 100) / 100
        light_pct = min(light, 200) / 200

        card = ctk.CTkFrame(self.cards_container, fg_color="white",
                            corner_radius=14, border_width=1,
                            border_color="#e2e8f0")
        card.grid(row=row, column=col, sticky="nsew",
                  padx=(0 if col == 0 else 10, 0), pady=(0, 12))

        # Name + badge
        header = tk.Frame(card, bg="white")
        header.pack(fill="x", padx=20, pady=(16, 3))
        tk.Label(header, text=bar["name"], fg="#2d3748", bg="white",
                 font=("Helvetica", 13, "bold")).pack(side="left")
        tk.Label(header, text=badge_text, fg=badge_fg, bg=badge_bg,
                 font=("Helvetica", 10), padx=8, pady=3).pack(side="right")

        # Address · district
        tk.Label(card,
                 text=f"{bar.get('address', '')} · {bar.get('district', '')}",
                 fg="#a0aec0", bg="white",
                 font=("Helvetica", 10)).pack(anchor="w", padx=20, pady=(0, 12))

        # Occupancy
        occ_hdr = tk.Frame(card, bg="white")
        occ_hdr.pack(fill="x", padx=20)
        tk.Label(occ_hdr, text="👥  Occupancy", fg="#2d3748", bg="white",
                 font=("Helvetica", 11, "bold")).pack(side="left")
        tk.Label(occ_hdr, text=f"{occupancy}%", fg="#a0aec0", bg="white",
                 font=("Helvetica", 10)).pack(side="right")

        occ_bg = tk.Frame(card, bg="#e2e8f0", height=6)
        occ_bg.pack(fill="x", padx=20, pady=(4, 2))
        occ_bg.pack_propagate(False)
        tk.Frame(occ_bg, bg=_occupancy_color(occupancy),
                 height=6).place(relwidth=occ_pct, relheight=1)

        tk.Label(card,
                 text="Popular time" if occupancy >= 50 else "Relaxed atmosphere",
                 fg="#a0aec0", bg="white",
                 font=("Helvetica", 10)).pack(anchor="w", padx=20, pady=(0, 10))

        # Light Level
        ll_hdr = tk.Frame(card, bg="white")
        ll_hdr.pack(fill="x", padx=20)
        tk.Label(ll_hdr, text="💡  Light Level", fg="#2d3748", bg="white",
                 font=("Helvetica", 11, "bold")).pack(side="left")
        tk.Label(ll_hdr, text=str(light), fg="#a0aec0", bg="white",
                 font=("Helvetica", 10)).pack(side="right")

        ll_bg = tk.Frame(card, bg="#e2e8f0", height=6)
        ll_bg.pack(fill="x", padx=20, pady=(4, 2))
        ll_bg.pack_propagate(False)
        tk.Frame(ll_bg, bg=_light_color(light),
                 height=6).place(relwidth=light_pct, relheight=1)

        # Divider
        tk.Frame(card, bg="#e2e8f0", height=1).pack(fill="x", padx=20,
                                                     pady=(8, 8))

        # Status footer
        tk.Label(card, text=f"Status: {status.title()} • Just now",
                 fg="#a0aec0", bg="white",
                 font=("Helvetica", 10)).pack(anchor="w", padx=20, pady=(0, 14))

    # ── lifecycle ─────────────────────────────────────────────────────────────

    def on_show(self):
        super().on_show()
        self.update_district_badge()
        self.reload_bars()

    def _on_3day_report(self):
        pass  # TODO

    def _on_weekly_report(self):
        pass  # TODO