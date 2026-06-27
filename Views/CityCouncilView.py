import tkinter as tk
import customtkinter as ctk
from Views.BaseView import BaseView

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


#Thresholds 
def _occupancy_color(pct: int) -> str:
    if pct < 20:
        return "#10b981"
    if pct < 40:
        return "#34d399"
    if pct < 60:
        return "#fbbf24"
    if pct < 80:
        return "#fb923c"
    return "#ef4444"


def _bar_status(occupancy_pct: int, aqi: int) -> str:
    if occupancy_pct >= 80 or aqi > 150:
        return "alert"
    if occupancy_pct >= 60 or aqi > 100:
        return "warning"
    return "normal"


def _aqi_color_note(aqi: int):
    if aqi <= 50:
        return "#38a169", "Good"
    if aqi <= 100:
        return "#d69e2e", "Moderate"
    return "#e53e3e", "Poor"


class CityCouncilView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("City Council Loaded")

        self.sub_role_label.config(text="Smart City")
        self.role_label.config(text="City Council")
        self.subtitle_label.config(
            text="Monitor occupancy and air quality across all registered venues"
        )

        self.active_tab = "all"
        self._bars_cache: list[dict] = []

        # Report buttons live in the header and only need to be added once.
        self._add_report_buttons()

    # --------------------------------------------------
    # Lifecycle — body rebuilds on every show (fresh data)
    # --------------------------------------------------
    def on_show(self):
        super().on_show()
        self._build_body()

    def _build_body(self):
        self.clear_main()

        self.main_container.grid_rowconfigure(0, weight=0)
        self.main_container.grid_rowconfigure(1, weight=1)
        self.main_container.grid_columnconfigure(0, weight=4)
        self.main_container.grid_columnconfigure(1, weight=1)

        self._build_stats_row()
        self._build_sidebar()
        self._build_content_area()
        self.reload_bars()

    # --------------------------------------------------
    # Header: report buttons (top right)
    # --------------------------------------------------
    def _add_report_buttons(self):
        holder = tk.Frame(self.inner, bg="#4da6ff")
        holder.pack(side="right", padx=(0, 12))

        ctk.CTkButton(
            holder,
            text="📋  3-Day Report",
            fg_color="#22c55e",
            hover_color="#16a34a",
            text_color="white",
            corner_radius=12,
            height=36,
            font=("Helvetica", 12),
            command=lambda: self._open_report_popup(3, "3-Day Report"),
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            holder,
            text="📊  Weekly Report",
            fg_color="#22c55e",
            hover_color="#16a34a",
            text_color="white",
            corner_radius=12,
            height=36,
            font=("Helvetica", 12),
            command=lambda: self._open_report_popup(7, "Weekly Report"),
        ).pack(side="left")

    # --------------------------------------------------
    # Stats row (Total / Alerts / Warnings)
    # --------------------------------------------------
    def _build_stats_row(self):
        stats_row = tk.Frame(self.main_container, bg="#f0f4f8")
        stats_row.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 16))

        for i in range(3):
            stats_row.columnconfigure(i, weight=1)

        self._stat_labels: dict[str, tk.Label] = {}

        for i, (key, color, title) in enumerate([
            ("total", "#4a5568", "Total Bars"),
            ("alerts", "#ef4444", "Alerts"),
            ("warnings", "#fbbf24", "Warnings"),
        ]):
            card = ctk.CTkFrame(
                stats_row, fg_color="white", corner_radius=12,
                border_width=1, border_color="#e2e8f0",
            )
            card.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 12, 0))

            ctk.CTkLabel(
                card, text=title, text_color="#a0aec0",
                fg_color="transparent", font=("Helvetica", 11),
            ).pack(pady=(16, 2))

            lbl = tk.Label(card, text="—", fg=color, bg="white",
                           font=("Helvetica", 28, "bold"))
            lbl.pack(pady=(0, 16))
            self._stat_labels[key] = lbl

    # --------------------------------------------------
    # Sidebar: Signals & Thresholds
    # --------------------------------------------------
    def _build_sidebar(self):
        self.info_box = tk.Frame(self.main_container, bg="white", relief="solid", borderwidth=1)
        self.info_box.grid(row=1, column=1, sticky="nsew")
        self.info_box.grid_rowconfigure(0, weight=1)
        self.info_box.grid_columnconfigure(0, weight=1)

        canvas = tk.Canvas(self.info_box, bg="white", highlightthickness=0)
        canvas.grid(row=0, column=0, sticky="nsew")
        sb = tk.Scrollbar(self.info_box, orient="vertical", command=canvas.yview)
        sb.grid(row=0, column=1, sticky="ns")
        canvas.configure(yscrollcommand=sb.set)

        content = tk.Frame(canvas, bg="white")
        window = canvas.create_window((0, 0), window=content, anchor="nw")
        content.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(window, width=e.width))

        tk.Label(content, text="Signals & Thresholds", fg="#2d3748", bg="white",
                 font=("Helvetica", 13, "bold")).pack(anchor="w", padx=20, pady=(20, 12))

        # Occupancy legend
        occ_wrap = tk.Frame(content, bg="white")
        occ_wrap.pack(fill="x", padx=20, pady=(0, 4))
        tk.Label(occ_wrap, text="👥  Occupancy", fg="#2d3748", bg="white",
                 font=("Helvetica", 11, "bold")).pack(anchor="w", pady=(0, 4))

        for color, label, rng in [
            ("#10b981", "Empty", "0–20%"),
            ("#34d399", "Quiet", "20–40%"),
            ("#fbbf24", "Moderate", "40–60%"),
            ("#fb923c", "Busy", "60–80%"),
            ("#ef4444", "Packed", "80–100%"),
        ]:
            self._legend_row(occ_wrap, color, label, rng)

        # Air-quality legend
        aq_wrap = tk.Frame(content, bg="white")
        aq_wrap.pack(fill="x", padx=20, pady=(10, 4))
        tk.Label(aq_wrap, text="🌿  Air Quality (AQI)", fg="#2d3748", bg="white",
                 font=("Helvetica", 11, "bold")).pack(anchor="w", pady=(0, 4))

        for color, label, rng in [
            ("#bbf7d0", "Good", "≤ 50"),
            ("#fef08a", "Moderate", "51–100"),
            ("#fecaca", "Poor", "> 100"),
        ]:
            self._legend_row(aq_wrap, color, label, rng)

        tk.Frame(content, bg="#e2e8f0", height=1).pack(fill="x", padx=16, pady=(12, 0))

        ctk.CTkButton(
            content, text="🔄  Refresh Data", fg_color="#4da6ff", hover_color="#3d96ef",
            text_color="white", corner_radius=10, height=38, font=("Helvetica", 12),
            command=self.reload_bars,
        ).pack(fill="x", padx=16, pady=14)

    def _legend_row(self, parent, color, label, rng):
        row = tk.Frame(parent, bg="white")
        row.pack(fill="x", pady=1)
        dot = tk.Canvas(row, width=10, height=10, bg="white", highlightthickness=0)
        dot.pack(side="left", padx=(0, 6))
        dot.create_oval(1, 1, 9, 9, fill=color, outline="")
        tk.Label(row, text=label, fg="#2d3748", bg="white",
                 font=("Helvetica", 10, "bold")).pack(side="left")
        tk.Label(row, text=rng, fg="#a0aec0", bg="white",
                 font=("Helvetica", 10)).pack(side="right")
        tk.Frame(parent, bg="#e2e8f0", height=1).pack(fill="x", pady=(1, 0))

    # --------------------------------------------------
    # Content area: tabs + scrollable card grid
    # --------------------------------------------------
    def _build_content_area(self):
        self.content_wrap = tk.Frame(self.main_container, bg="#f0f4f8")
        self.content_wrap.grid(row=1, column=0, sticky="nsew", padx=(0, 20))
        self.content_wrap.grid_rowconfigure(1, weight=1)
        self.content_wrap.grid_columnconfigure(0, weight=1)

        self._build_tabs()

        self.canvas = tk.Canvas(self.content_wrap, bg="#f0f4f8", highlightthickness=0)
        self.canvas.grid(row=1, column=0, sticky="nsew")
        self.scroll_bar = tk.Scrollbar(self.content_wrap, orient="vertical", command=self.canvas.yview)
        self.scroll_bar.grid(row=1, column=1, sticky="ns")
        self.canvas.configure(yscrollcommand=self.scroll_bar.set)

        self.cards_container = tk.Frame(self.canvas, bg="#f0f4f8")
        self.cards_window = self.canvas.create_window((0, 0), window=self.cards_container, anchor="nw")
        self.cards_container.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(self.cards_window, width=e.width))
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _on_mousewheel(self, e):
        if hasattr(self, "canvas") and self.canvas.winfo_exists():
            self.canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")

    def _build_tabs(self):
        tab_row = tk.Frame(self.content_wrap, bg="#f0f4f8")
        tab_row.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))

        self._tab_btns: dict[str, ctk.CTkButton] = {}
        for i, (key, label) in enumerate([("all", "All Bars"), ("alerts", "Alerts"), ("warnings", "Warnings")]):
            active = key == self.active_tab
            btn = ctk.CTkButton(
                tab_row, text=label,
                fg_color="#4da6ff" if active else "#f0f4f8",
                text_color="white" if active else "#718096",
                hover_color="#3d96ef", corner_radius=20, height=32, width=110,
                border_width=1, border_color="#4da6ff" if active else "#cbd5e0",
                font=("Helvetica", 11),
                command=lambda n=key: self._on_tab_click(n),
            )
            btn.grid(row=0, column=i, padx=(0, 8), sticky="w")
            self._tab_btns[key] = btn

    def _on_tab_click(self, name: str):
        self.active_tab = name
        for n, btn in self._tab_btns.items():
            active = n == name
            btn.configure(
                fg_color="#4da6ff" if active else "#f0f4f8",
                text_color="white" if active else "#718096",
                border_color="#4da6ff" if active else "#cbd5e0",
            )
        self._render_cards()

    # --------------------------------------------------
    # Data load + render
    # --------------------------------------------------
    def reload_bars(self):
        bars = self.controller.get_council_bar_data()
        enriched: list[dict] = []
        for b in bars:
            pct = b["occupancy_pct"] if b["occupancy_pct"] is not None else 0
            aqi = b["aqi"] if b["aqi"] is not None else 0
            enriched.append({**b, "status": _bar_status(pct, aqi)})
        self._bars_cache = enriched
        self._refresh_stats()
        self._refresh_tab_labels()
        self._render_cards()

    def _refresh_stats(self):
        alerts = sum(1 for b in self._bars_cache if b["status"] == "alert")
        warnings = sum(1 for b in self._bars_cache if b["status"] == "warning")
        self._stat_labels["total"].config(text=str(len(self._bars_cache)))
        self._stat_labels["alerts"].config(text=str(alerts))
        self._stat_labels["warnings"].config(text=str(warnings))

    def _refresh_tab_labels(self):
        alerts = sum(1 for b in self._bars_cache if b["status"] == "alert")
        warnings = sum(1 for b in self._bars_cache if b["status"] == "warning")
        self._tab_btns["all"].configure(text="All Bars")
        self._tab_btns["alerts"].configure(text=f"Alerts ({alerts})")
        self._tab_btns["warnings"].configure(text=f"Warnings ({warnings})")

    def _render_cards(self):
        for w in self.cards_container.winfo_children():
            w.destroy()

        if self.active_tab == "alerts":
            bars = [b for b in self._bars_cache if b["status"] == "alert"]
        elif self.active_tab == "warnings":
            bars = [b for b in self._bars_cache if b["status"] == "warning"]
        else:
            bars = self._bars_cache

        if not bars:
            tk.Label(self.cards_container, text="No bars to display for this filter.",
                     fg="#718096", bg="#f0f4f8", font=("Helvetica", 11)).pack(anchor="w", pady=(20, 0))
            return

        for i, bar in enumerate(bars):
            r, c = divmod(i, 2)
            self._build_bar_card(bar, r, c)

        self.cards_container.columnconfigure(0, weight=1)
        self.cards_container.columnconfigure(1, weight=1)

    def _build_bar_card(self, bar: dict, row: int, col: int):
        card = ctk.CTkFrame(self.cards_container, fg_color="white", corner_radius=14,
                            border_width=1, border_color="#e2e8f0")
        card.grid(row=row, column=col, sticky="nsew", padx=(0 if col == 0 else 10, 0), pady=(0, 12))

        status = bar["status"]
        badge_cfg = {
            "alert": ("🚨  ALERT", "#c53030", "#fed7d7"),
            "warning": ("⚠️  WARNING", "#d69e2e", "#fef3c7"),
            "normal": ("✔  NORMAL", "#276749", "#c6f6d5"),
        }
        badge_text, badge_fg, badge_bg = badge_cfg[status]

        header = tk.Frame(card, bg="white")
        header.pack(fill="x", padx=20, pady=(16, 3))
        tk.Label(header, text=bar["name"], fg="#2d3748", bg="white",
                 font=("Helvetica", 13, "bold")).pack(side="left")
        tk.Label(header, text=badge_text, fg=badge_fg, bg=badge_bg,
                 font=("Helvetica", 10), padx=8, pady=3).pack(side="right")

        tk.Label(card, text=f"{bar.get('address', '')} · {bar.get('district', '')}",
                 fg="#a0aec0", bg="white", font=("Helvetica", 10)).pack(anchor="w", padx=20, pady=(0, 12))

        if not bar["has_reading"]:
            tk.Label(card, text="No sensor data available", fg="#a0aec0", bg="white",
                     font=("Helvetica", 10)).pack(anchor="w", padx=20, pady=(0, 16))
            return

        pct = bar["occupancy_pct"]
        occ = bar["occupancy"]
        cap = bar["capacity"]
        aqi = bar["aqi"]

        # Occupancy
        occ_hdr = tk.Frame(card, bg="white")
        occ_hdr.pack(fill="x", padx=20)
        tk.Label(occ_hdr, text="👥  Occupancy", fg="#2d3748", bg="white",
                 font=("Helvetica", 11, "bold")).pack(side="left")
        tk.Label(occ_hdr, text=f"{pct}%", fg="#a0aec0", bg="white",
                 font=("Helvetica", 10)).pack(side="right")

        occ_bg = tk.Frame(card, bg="#e2e8f0", height=6)
        occ_bg.pack(fill="x", padx=20, pady=(4, 2))
        occ_bg.pack_propagate(False)
        tk.Frame(occ_bg, bg=_occupancy_color(pct), height=6).place(relwidth=min(pct, 100) / 100, relheight=1)

        tk.Label(card, text=f"{occ} of {cap} people", fg="#a0aec0", bg="white",
                 font=("Helvetica", 10)).pack(anchor="w", padx=20, pady=(0, 10))

        # Air quality
        aqi_color, aqi_note = _aqi_color_note(aqi)
        aq_hdr = tk.Frame(card, bg="white")
        aq_hdr.pack(fill="x", padx=20)
        tk.Label(aq_hdr, text="🌿  Air Quality", fg="#2d3748", bg="white",
                 font=("Helvetica", 11, "bold")).pack(side="left")
        tk.Label(aq_hdr, text=f"{aqi} AQI  ({aqi_note})", fg="#a0aec0", bg="white",
                 font=("Helvetica", 10)).pack(side="right")

        aq_bg = tk.Frame(card, bg="#e2e8f0", height=6)
        aq_bg.pack(fill="x", padx=20, pady=(4, 2))
        aq_bg.pack_propagate(False)
        tk.Frame(aq_bg, bg=aqi_color, height=6).place(relwidth=min(aqi, 200) / 200, relheight=1)

        tk.Frame(card, bg="#e2e8f0", height=1).pack(fill="x", padx=20, pady=(10, 8))
        tk.Label(card, text=f"Status: {status.title()} • Just now", fg="#a0aec0", bg="white",
                 font=("Helvetica", 10)).pack(anchor="w", padx=20, pady=(0, 14))

    # --------------------------------------------------
    # Report popup (probably remove and make separate ReportView.py)
    # --------------------------------------------------
    def _open_report_popup(self, days: int, title: str):
        rep = self.controller.get_report_data(days)

        win = tk.Toplevel(self)
        win.title(title)
        win.configure(bg="#f0f4f8")
        win.geometry("540x620")
        win.transient(self.winfo_toplevel())

        tk.Label(win, text=title, fg="#2d3748", bg="#f0f4f8",
                 font=("Helvetica", 18, "bold")).pack(anchor="w", padx=24, pady=(20, 2))
        tk.Label(win, text=f"Based on {rep['reading_count']} readings from the last {days} days",
                 fg="#718096", bg="#f0f4f8", font=("Helvetica", 11)).pack(anchor="w", padx=24, pady=(0, 16))

        busiest = rep["busiest"]
        worst = rep["worst_air"]
        kpi = tk.Frame(win, bg="#f0f4f8")
        kpi.pack(fill="x", padx=24, pady=(0, 16))
        self._popup_kpi(kpi, "Busiest venue",
                        f"{busiest['name']}\n{busiest['peak_occupancy']} peak" if busiest else "—", "#4da6ff")
        self._popup_kpi(kpi, "Worst air (peak AQI)",
                        f"{worst['name']}\n{worst['peak_aqi']} AQI" if worst else "—", "#d69e2e")

        tk.Label(win, text="Per-venue peaks", fg="#2d3748", bg="#f0f4f8",
                 font=("Helvetica", 13, "bold")).pack(anchor="w", padx=24, pady=(0, 8))

        table = tk.Frame(win, bg="white", relief="solid", borderwidth=1)
        table.pack(fill="both", expand=True, padx=24, pady=(0, 16))

        head = tk.Frame(table, bg="#f7fafc")
        head.pack(fill="x")
        for text, w in [("Venue", 18), ("District", 16), ("Peak Occ", 9), ("Peak AQI", 9)]:
            tk.Label(head, text=text, fg="#718096", bg="#f7fafc", width=w, anchor="w",
                     font=("Helvetica", 10, "bold")).pack(side="left", padx=6, pady=6)

        for b in rep["per_bar"]:
            r = tk.Frame(table, bg="white")
            r.pack(fill="x")
            for text, w in [(b["name"], 18), (b["district"], 16),
                            (str(b["peak_occupancy"]), 9), (str(b["peak_aqi"]), 9)]:
                tk.Label(r, text=text, fg="#2d3748", bg="white", width=w, anchor="w",
                         font=("Helvetica", 10)).pack(side="left", padx=6, pady=3)

        ctk.CTkButton(win, text="Close", fg_color="#4da6ff", hover_color="#3d96ef",
                      text_color="white", corner_radius=10, height=38,
                      command=win.destroy).pack(padx=24, pady=(0, 18))

    def _popup_kpi(self, parent, label, value, accent):
        card = tk.Frame(parent, bg="white", relief="solid", borderwidth=1)
        card.pack(side="left", expand=True, fill="x", padx=(0, 8))
        tk.Frame(card, bg=accent, height=4).pack(fill="x")
        tk.Label(card, text=label, fg="#718096", bg="white",
                 font=("Helvetica", 10)).pack(anchor="w", padx=14, pady=(12, 2))
        tk.Label(card, text=value, fg="#2d3748", bg="white", justify="left",
                 font=("Helvetica", 12, "bold")).pack(anchor="w", padx=14, pady=(0, 12))