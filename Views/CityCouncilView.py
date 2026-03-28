import tkinter as tk
import customtkinter as ctk
from Views.BaseView import BaseView

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


# ── helpers ───────────────────────────────────────────────────────────────────

def _occupancy_color(pct: int) -> str:
    if pct < 20: return "#10b981"
    if pct < 40: return "#34d399"
    if pct < 60: return "#fbbf24"
    if pct < 80: return "#fb923c"
    return "#ef4444"


def _bar_status(occupancy: int, light: int) -> str:
    if occupancy >= 80 or light < 40:
        return "alert"
    if occupancy >= 60 or light < 70:
        return "warning"
    return "normal"


# ── view ──────────────────────────────────────────────────────────────────────

class CityCouncilView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("City Council Loaded")

        # Configure the labels BaseView already created — same pattern as CustomerView
        self.sub_role_label.config(text="Smart City")
        self.role_label.config(text="City Council")
        self.subtitle_label.config(
            text="Monitor occupancy and lighting levels across all registered venues"
        )

        # Add report buttons into the right-side frame BaseView already built.
        # We do NOT touch map_button at all — it stays exactly as BaseView made it.
        self._add_report_buttons()

        # State
        self.active_tab  = "All Bars"
        self._bars_cache: list[dict] = []

        # Build content — same call order as CustomerView
        self.clear_main()
        self._build_stats_row()
        self._build_sidebar()       # sidebar packed right first, so content fills left
        self._build_content_area()  # tabs + scrollable cards
        self.reload_bars()

    # ── report buttons ────────────────────────────────────────────────────────
    # The map_button lives inside a `right` tk.Frame inside self.inner.
    # We add our buttons into that same parent frame, then re-pack map_button
    # so it stays at the bottom. No visual change to map_button whatsoever.

    def _add_report_buttons(self):
        parent = self.map_button.master  # the `right` frame from BaseView

        ctk.CTkButton(
            parent,
            text="📋  3-Day Report",
            fg_color="#22c55e",
            hover_color="#16a34a",
            text_color="white",
            corner_radius=12,
            height=36,
            font=("Helvetica", 12),
            command=self._on_3day_report,
        ).pack(anchor="e", pady=(0, 6))

        ctk.CTkButton(
            parent,
            text="📊  Weekly Report",
            fg_color="#22c55e",
            hover_color="#16a34a",
            text_color="white",
            corner_radius=12,
            height=36,
            font=("Helvetica", 12),
            command=self._on_weekly_report,
        ).pack(anchor="e", pady=(0, 6))

        # Re-pack map_button so it appears after the two new buttons
        self.map_button.pack_forget()
        self.map_button.pack(anchor="e")

    # ── stats row ─────────────────────────────────────────────────────────────

    def _build_stats_row(self):
        stats_row = tk.Frame(self.main_container, bg="#f0f4f8")
        stats_row.pack(fill="x", pady=(0, 16))

        self._stat_labels: dict[str, tk.Label] = {}

        for i, (title, key, color) in enumerate([
            ("Total Bars", "total",    "#4a5568"),
            ("Alerts",     "alerts",   "#e53e3e"),
            ("Warnings",   "warnings", "#d69e2e"),
        ]):
            card = ctk.CTkFrame(
                stats_row,
                fg_color="white",
                corner_radius=12,
                border_width=1,
                border_color="#e2e8f0",
            )
            card.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 12, 0))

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
    # Same structure as CustomerView.build_side_bar() — tk.Frame, side="right"

    def _build_sidebar(self):
        self.info_box = tk.Frame(
            self.main_container,
            bg="white",
            width=260,
            relief="solid",
            borderwidth=1,
        )
        self.info_box.pack(side="right", fill="y")
        self.info_box.pack_propagate(False)

        tk.Label(
            self.info_box,
            text="Signals & Thresholds",
            fg="#2d3748", bg="white",
            font=("Helvetica", 13, "bold"),
        ).pack(anchor="w", padx=20, pady=(25, 20))

        # Occupancy legend
        item_occ = tk.Frame(self.info_box, bg="white")
        item_occ.pack(fill="x", padx=20, pady=(0, 4))
        tk.Label(item_occ, text="👥", bg="white",
                 font=("Helvetica", 16)).pack(side="left", padx=(0, 10))
        occ_text = tk.Frame(item_occ, bg="white")
        occ_text.pack(side="left")
        tk.Label(occ_text, text="Occupancy", fg="#2d3748", bg="white",
                 font=("Helvetica", 11, "bold")).pack(anchor="w")
        for color, label in [
            ("#10b981", "Empty: 0–20%"),
            ("#34d399", "Quiet: 20–40%"),
            ("#fbbf24", "Moderate: 40–60%"),
            ("#fb923c", "Busy: 60–80%"),
            ("#ef4444", "Packed: 80–100%"),
        ]:
            row = tk.Frame(occ_text, bg="white")
            row.pack(fill="x", pady=1)
            tk.Frame(row, bg=color, width=12, height=12).pack(side="left", padx=(0, 6))
            tk.Label(row, text=label, fg="#a0aec0", bg="white",
                     font=("Helvetica", 10)).pack(side="left", anchor="w")

        # Light level legend
        item_ll = tk.Frame(self.info_box, bg="white")
        item_ll.pack(fill="x", padx=20, pady=(16, 4))
        tk.Label(item_ll, text="💡", bg="white",
                 font=("Helvetica", 16)).pack(side="left", padx=(0, 10))
        ll_text = tk.Frame(item_ll, bg="white")
        ll_text.pack(side="left")
        tk.Label(ll_text, text="Light Level", fg="#2d3748", bg="white",
                 font=("Helvetica", 11, "bold")).pack(anchor="w")
        for color, label in [
            ("#fecaca", "Low: <40"),
            ("#fef08a", "Medium: 40–70"),
            ("#bbf7d0", "High: >70"),
        ]:
            row = tk.Frame(ll_text, bg="white")
            row.pack(fill="x", pady=1)
            tk.Frame(row, bg=color, width=12, height=12).pack(side="left", padx=(0, 6))
            tk.Label(row, text=label, fg="#a0aec0", bg="white",
                     font=("Helvetica", 10)).pack(side="left", anchor="w")

        # Spacer + Refresh button at bottom
        tk.Frame(self.info_box, bg="white").pack(fill="both", expand=True)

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
        ).pack(fill="x", padx=16, pady=16)

    # ── content area ──────────────────────────────────────────────────────────
    # Mirrors CustomerView.build_scroll_area() exactly

    def _build_content_area(self):
        self.content_wrap = tk.Frame(self.main_container, bg="#f0f4f8")
        self.content_wrap.pack(side="left", fill="both", expand=True, padx=(0, 20))

        self._build_tabs()

        self.canvas = tk.Canvas(self.content_wrap, bg="#f0f4f8", highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True)

        self.scroll_bar = tk.Scrollbar(
            self.content_wrap, orient="vertical", command=self.canvas.yview
        )
        self.scroll_bar.pack(side="right", fill="y")
        self.canvas.configure(yscrollcommand=self.scroll_bar.set)

        self.cards_container = tk.Frame(self.canvas, bg="#f0f4f8")
        self.cards_window = self.canvas.create_window(
            (0, 0), window=self.cards_container, anchor="nw"
        )

        self.cards_container.bind("<Configure>", self._on_cards_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _on_cards_configure(self, _event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self.canvas.itemconfig(self.cards_window, width=event.width)

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    # ── tabs ──────────────────────────────────────────────────────────────────

    def _build_tabs(self):
        tab_row = tk.Frame(self.content_wrap, bg="#f0f4f8")
        tab_row.pack(fill="x", pady=(0, 8))

        self._tab_btns: dict[str, ctk.CTkButton] = {}

        for name in ("All Bars", "Alerts", "Warnings"):
            active = name == self.active_tab
            btn = ctk.CTkButton(
                tab_row,
                text=name,
                fg_color="#4da6ff" if active else "#f0f4f8",
                text_color="white"  if active else "#718096",
                hover_color="#3d96ef",
                corner_radius=20,
                height=32,
                width=110,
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
    # Uses only controller methods that already exist — nothing new needed

    def reload_bars(self):
        raw = self.controller.load_bars_from_json()

        enriched: list[dict] = []
        for b in raw:
            sensor = self.controller.get_sensor_data_by_district(b.get("district", ""))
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
            tk.Label(
                self.cards_container,
                text="No bars to display for this filter.",
                fg="#718096", bg="#f0f4f8",
                font=("Helvetica", 11),
            ).pack(anchor="w", pady=(20, 0))
            return

        # Two-column grid
        for i, bar in enumerate(bars):
            row, col = divmod(i, 2)
            self._build_bar_card(bar, row, col)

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
        occ_pct = min(occupancy, 100) / 100

        card = ctk.CTkFrame(
            self.cards_container,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0",
        )
        card.grid(
            row=row, column=col, sticky="nsew",
            padx=(0 if col == 0 else 10, 0),
            pady=(0, 12),
        )

        # Name + badge
        header = tk.Frame(card, bg="white")
        header.pack(fill="x", padx=20, pady=(16, 3))
        tk.Label(header, text=bar["name"],
                 fg="#2d3748", bg="white",
                 font=("Helvetica", 13, "bold")).pack(side="left")
        tk.Label(header, text=badge_text,
                 fg=badge_fg, bg=badge_bg,
                 font=("Helvetica", 10), padx=8, pady=3).pack(side="right")

        # Address
        tk.Label(card, text=bar.get("address", ""),
                 fg="#a0aec0", bg="white",
                 font=("Helvetica", 10)).pack(anchor="w", padx=20, pady=(0, 12))

        # Occupancy
        occ_frame = tk.Frame(card, bg="white")
        occ_frame.pack(fill="x", padx=20, pady=(0, 4))
        occ_hdr = tk.Frame(occ_frame, bg="white")
        occ_hdr.pack(fill="x")
        tk.Label(occ_hdr, text="👥  Occupancy",
                 fg="#2d3748", bg="white",
                 font=("Helvetica", 11, "bold")).pack(side="left")
        tk.Label(occ_hdr, text=f"{occupancy}%",
                 fg="#a0aec0", bg="white",
                 font=("Helvetica", 10)).pack(side="right")

        occ_bar_bg = tk.Frame(card, bg="#e2e8f0", height=6)
        occ_bar_bg.pack(fill="x", padx=20, pady=(4, 2))
        occ_bar_bg.pack_propagate(False)
        tk.Frame(occ_bar_bg, bg=_occupancy_color(occupancy),
                 height=6).place(relwidth=occ_pct, relheight=1)

        # Light Level
        ll_frame = tk.Frame(card, bg="white")
        ll_frame.pack(fill="x", padx=20, pady=(8, 4))
        ll_hdr = tk.Frame(ll_frame, bg="white")
        ll_hdr.pack(fill="x")
        tk.Label(ll_hdr, text="💡  Light Level",
                 fg="#2d3748", bg="white",
                 font=("Helvetica", 11, "bold")).pack(side="left")
        tk.Label(ll_hdr, text=str(light),
                 fg="#a0aec0", bg="white",
                 font=("Helvetica", 10)).pack(side="right")

        # Status footer
        tk.Label(card, text=f"Status: {status.title()} • Just now",
                 fg="#a0aec0", bg="white",
                 font=("Helvetica", 10)).pack(anchor="w", padx=20, pady=(4, 14))

    # ── lifecycle ─────────────────────────────────────────────────────────────

    def on_show(self):
        super().on_show()   # BaseView updates welcome_text
        self.reload_bars()

    # ── report stubs ──────────────────────────────────────────────────────────

    def _on_3day_report(self):
        pass  # TODO

    def _on_weekly_report(self):
        pass  # TODO