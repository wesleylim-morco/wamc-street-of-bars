import tkinter as tk
import customtkinter as ctk
from tkinter import messagebox
from Views.BaseView import BaseView
from Views.RequestsView import RequestsView

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


# Thresholds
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


def _bar_status(occupancy: int, aqi: int) -> str:
    if occupancy >= 80 or aqi > 150:
        return "alert"
    if occupancy >= 60 or aqi > 100:
        return "warning"
    return "normal"


class CityCouncilView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("City Council Loaded")

        self.sub_role_label.config(text=self._t("sub_role", default="Smart City"))
        self.role_label.config(text=self._t("role", default="City Council"))
        self.subtitle_label.config(
            text=self._t(
                "subtitle",
                default="Monitor occupancy and lighting levels across all registered venues",
            )
        )

        # Badge must exist before _add_report_buttons because the inbox button uses it.
        self._badge_var = tk.StringVar(value="")

        self._bars_cache: list[dict] = []
        self.active_tab = "all"

        self._add_report_buttons()
        self._rebuild_after_inbox()

    # --------------------------------------------------
    # Translation helpers
    # --------------------------------------------------
    def _t(self, key: str, default: str = "") -> str:
        return self.controller.t("city_council", key, default=default)

    def set_language(self, lang: str) -> None:
        if hasattr(self, "welcome_text") and self.welcome_text.winfo_exists():
            self.welcome_text.config(text=self.controller.get_current_user())

        self.sub_role_label.config(text=self._t("sub_role", default="Smart City"))
        self.role_label.config(text=self._t("role", default="City Council"))
        self.subtitle_label.config(
            text=self._t(
                "subtitle",
                default="Monitor occupancy and lighting levels across all registered venues",
            )
        )

        if hasattr(self, "incoming_requests_button"):
            self.incoming_requests_button.configure(
                text=self._t("incoming_requests", default="Incoming Requests")
            )
        if hasattr(self, "all_time_report_button"):
            self.all_time_report_button.configure(
                text=self._t("all_time_report", default="📋  All-Time Report")
            )
        if hasattr(self, "weekly_report_button"):
            self.weekly_report_button.configure(
                text=self._t("weekly_report", default="📊  Weekly Report")
            )
        if hasattr(self, "create_council_button"):
            self.create_council_button.configure(
                text=self._t("create_council_account", default="Create Council Account")
            )
        if hasattr(self, "inbox_button"):
            self.inbox_button.configure(text=self._t("inbox", default="✉  Inbox"))
        if hasattr(self, "logout_button"):
            self.logout_button.configure(text=self._t("logout", default="Logout"))

        self._rebuild_after_inbox()

    # --------------------------------------------------
    # Top buttons: requests + reports + inbox + logout
    # --------------------------------------------------
    def _add_report_buttons(self):
        # Version A used map_button.master. Version B used button_left_frame.
        # Prefer the right header area if available so Inbox/Logout layout stays intact.
        if hasattr(self, "map_button") and self.map_button.winfo_exists():
            button_frame = self.map_button.master
            for widget in button_frame.winfo_children():
                widget.destroy()

            for col in range(6):
                button_frame.grid_columnconfigure(col, weight=0)

            self.incoming_requests_button = ctk.CTkButton(
                button_frame,
                text=self._t("incoming_requests", default="Incoming Requests"),
                fg_color="#f59e0b",
                hover_color="#d97706",
                text_color="white",
                corner_radius=12,
                height=36,
                font=("Helvetica", 12),
                command=self.open_requests_popup,
            )
            self.incoming_requests_button.grid(row=0, column=0, padx=(0, 8), pady=10)

            self.all_time_report_button = ctk.CTkButton(
                button_frame,
                text=self._t("all_time_report", default="📋  All-Time Report"),
                fg_color="#22c55e",
                hover_color="#16a34a",
                text_color="white",
                corner_radius=12,
                height=36,
                font=("Helvetica", 12),
                command=self._on_all_time_report,
            )
            self.all_time_report_button.grid(row=0, column=1, padx=(0, 8), pady=10)

            self.weekly_report_button = ctk.CTkButton(
                button_frame,
                text=self._t("weekly_report", default="📊  Weekly Report"),
                fg_color="#22c55e",
                hover_color="#16a34a",
                text_color="white",
                corner_radius=12,
                height=36,
                font=("Helvetica", 12),
                command=self._on_weekly_report,
            )
            self.weekly_report_button.grid(row=0, column=2, padx=(0, 8), pady=10)

            self.create_council_button = ctk.CTkButton(
                button_frame,
                text=self._t("create_council_account", default="Create Council Account"),
                fg_color="#378ADD",
                hover_color="#2b6cb0",
                text_color="white",
                corner_radius=12,
                height=36,
                font=("Helvetica", 12),
                command=self.open_create_council_modal,
            )
            self.create_council_button.grid(row=0, column=3, padx=(0, 8), pady=10)

            inbox_container = tk.Frame(button_frame, bg="#4da6ff")
            inbox_container.grid(row=0, column=4, padx=(0, 8), pady=10)

            self.inbox_button = ctk.CTkButton(
                inbox_container,
                text=self._t("inbox", default="✉  Inbox"),
                fg_color="#1e88e5",
                hover_color="#1669c1",
                text_color="white",
                corner_radius=12,
                height=36,
                border_width=1,
                border_color="#90caf9",
                font=("Helvetica", 12),
                command=self._on_inbox_click,
            )
            self.inbox_button.pack()

            self._badge_label = tk.Label(
                inbox_container,
                textvariable=self._badge_var,
                fg="white",
                bg="#e74c3c",
                font=("Helvetica", 8, "bold"),
                padx=4,
                pady=0,
            )
            self._badge_label.place_forget()

            self.logout_button = ctk.CTkButton(
                button_frame,
                text=self._t("logout", default="Logout"),
                fg_color="#e74c3c",
                hover_color="#c0392b",
                text_color="white",
                corner_radius=12,
                height=36,
                border_width=1,
                border_color="#ec7063",
                font=("Helvetica", 12),
                command=self.logout,
            )
            self.logout_button.grid(row=0, column=5, padx=(8, 0), pady=10, sticky="e")
            return

        # Fallback for layouts that only expose button_left_frame.
        report_frame = tk.Frame(self.button_left_frame, bg="#4da6ff")
        report_frame.pack(side="left", padx=(0, 8))

        self.incoming_requests_button = ctk.CTkButton(
            report_frame,
            text=self._t("incoming_requests", default="Incoming Requests"),
            fg_color="#f59e0b",
            hover_color="#d97706",
            text_color="white",
            corner_radius=12,
            height=36,
            font=("Helvetica", 12),
            command=self.open_requests_popup,
        )
        self.incoming_requests_button.pack(side="left", padx=(0, 8), pady=10)

        self.all_time_report_button = ctk.CTkButton(
            report_frame,
            text=self._t("all_time_report", default="📋  All-Time Report"),
            fg_color="#22c55e",
            hover_color="#16a34a",
            text_color="white",
            corner_radius=12,
            height=36,
            font=("Helvetica", 12),
            command=self._on_all_time_report,
        )
        self.all_time_report_button.pack(side="left", padx=(0, 8), pady=10)

        self.weekly_report_button = ctk.CTkButton(
            report_frame,
            text=self._t("weekly_report", default="📊  Weekly Report"),
            fg_color="#22c55e",
            hover_color="#16a34a",
            text_color="white",
            corner_radius=12,
            height=36,
            font=("Helvetica", 12),
            command=self._on_weekly_report,
        )
        self.weekly_report_button.pack(side="left", padx=(0, 8), pady=10)

        self.create_council_button = ctk.CTkButton(
            report_frame,
            text=self._t("create_council_account", default="Create Council Account"),
            fg_color="#378ADD",
            hover_color="#2b6cb0",
            text_color="white",
            corner_radius=12,
            height=36,
            font=("Helvetica", 12),
            command=self.open_create_council_modal,
        )
        self.create_council_button.pack(side="left", padx=(0, 8), pady=10)

    # --------------------------------------------------
    # Full rebuild after inbox/language changes
    # --------------------------------------------------
    def _rebuild_after_inbox(self):
        self.clear_main()

        self.main_container.grid_rowconfigure(0, weight=0)
        self.main_container.grid_rowconfigure(1, weight=1)
        self.main_container.grid_columnconfigure(0, weight=4)
        self.main_container.grid_columnconfigure(1, weight=1)

        self._stat_labels = {}
        self._stat_title_labels = {}
        self._build_stats_row()
        self._build_sidebar()
        self._build_content_area()
        self.reload_bars()
        self.update_district_badge()
        self.update_inbox_badge()

    def _build_stats_row(self):
        stats_row = tk.Frame(self.main_container, bg="#f0f4f8")
        stats_row.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 16))

        for i in range(3):
            stats_row.columnconfigure(i, weight=1)

        self._stat_labels: dict[str, tk.Label] = {}
        self._stat_title_labels: dict[str, tk.Label] = {}

        for i, (title_key, key, color, default_label) in enumerate([
            ("total_bars_card", "total", "#4a5568", "Total Bars"),
            ("alerts_card", "alerts", "#ef4444", "Alerts"),
            ("warnings_card", "warnings", "#fbbf24", "Warnings"),
        ]):
            card = ctk.CTkFrame(
                stats_row,
                fg_color="white",
                corner_radius=12,
                border_width=1,
                border_color="#e2e8f0",
            )
            card.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 12, 0))

            title_lbl = tk.Label(
                card,
                text=self._t(title_key, default=default_label),
                fg="#a0aec0",
                bg="white",
                font=("Helvetica", 11),
            )
            title_lbl.pack(pady=(16, 2))

            lbl = tk.Label(
                card,
                text="—",
                fg=color,
                bg="white",
                font=("Helvetica", 28, "bold"),
            )
            lbl.pack(pady=(0, 16))

            self._stat_title_labels[key] = title_lbl
            self._stat_labels[key] = lbl

    def _build_sidebar(self):
        self.info_box = tk.Frame(self.main_container, bg="white", relief="solid", borderwidth=1)
        self.info_box.grid(row=1, column=1, sticky="nsew")
        self.info_box.grid_rowconfigure(0, weight=1)
        self.info_box.grid_columnconfigure(0, weight=1)

        sidebar_canvas = tk.Canvas(self.info_box, bg="white", highlightthickness=0)
        sidebar_canvas.grid(row=0, column=0, sticky="nsew")

        sidebar_scroll = tk.Scrollbar(self.info_box, orient="vertical", command=sidebar_canvas.yview)
        sidebar_scroll.grid(row=0, column=1, sticky="ns")
        sidebar_canvas.configure(yscrollcommand=sidebar_scroll.set)

        content = tk.Frame(sidebar_canvas, bg="white")
        sidebar_window = sidebar_canvas.create_window((0, 0), window=content, anchor="nw")

        def on_sidebar_configure(_event):
            sidebar_canvas.configure(scrollregion=sidebar_canvas.bbox("all"))

        def on_sidebar_canvas(event):
            sidebar_canvas.itemconfig(sidebar_window, width=event.width)

        content.bind("<Configure>", on_sidebar_configure)
        sidebar_canvas.bind("<Configure>", on_sidebar_canvas)

        tk.Label(
            content,
            text=self._t("signals_thresholds", default="Signals & Thresholds"),
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 13, "bold"),
        ).pack(anchor="w", padx=20, pady=(20, 12))

        occ_wrap = tk.Frame(content, bg="white")
        occ_wrap.pack(fill="x", padx=20, pady=(0, 4))

        tk.Label(
            occ_wrap,
            text=self._t("occupancy_title", default="👥  Occupancy"),
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 11, "bold"),
        ).pack(anchor="w", pady=(0, 4))

        range_defaults = {
            "range_empty": "0–20%",
            "range_quiet": "20–40%",
            "range_moderate": "40–60%",
            "range_busy": "60–80%",
            "range_packed": "80–100%",
        }

        for color, label_key, label_default, rng_key in [
            ("#10b981", "empty_label", "Empty", "range_empty"),
            ("#34d399", "quiet_label", "Quiet", "range_quiet"),
            ("#fbbf24", "moderate_label", "Moderate", "range_moderate"),
            ("#fb923c", "busy_label", "Busy", "range_busy"),
            ("#ef4444", "packed_label", "Packed", "range_packed"),
        ]:
            row = tk.Frame(occ_wrap, bg="white")
            row.pack(fill="x", pady=1)

            dot = tk.Canvas(row, width=10, height=10, bg="white", highlightthickness=0)
            dot.pack(side="left", padx=(0, 6))
            dot.create_oval(1, 1, 9, 9, fill=color, outline="")

            tk.Label(
                row,
                text=self._t(label_key, default=label_default),
                fg="#2d3748",
                bg="white",
                font=("Helvetica", 10, "bold"),
            ).pack(side="left")

            tk.Label(
                row,
                text=self._t(rng_key, default=range_defaults[rng_key]),
                fg="#a0aec0",
                bg="white",
                font=("Helvetica", 10),
            ).pack(side="right")

            tk.Frame(occ_wrap, bg="#e2e8f0", height=1).pack(fill="x", pady=(1, 0))

        aq_wrap = tk.Frame(content, bg="white")
        aq_wrap.pack(fill="x", padx=20, pady=(10, 4))

        tk.Label(
            aq_wrap,
            text=self._t("air_quality_chart_title", default="🌿  Air Quality (AQI)"),
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 11, "bold"),
        ).pack(anchor="w", pady=(0, 4))

        aq_range_defaults = {
            "aq_range_good": "≤ 50",
            "aq_range_moderate": "51–100",
            "aq_range_poor": "> 100",
        }

        for color, label_key, label_default, rng_key in [
            ("#bbf7d0", "good_label", "Good", "aq_range_good"),
            ("#fef08a", "moderate_label", "Moderate", "aq_range_moderate"),
            ("#fecaca", "poor_label", "Poor", "aq_range_poor"),
        ]:
            row = tk.Frame(aq_wrap, bg="white")
            row.pack(fill="x", pady=1)

            dot = tk.Canvas(row, width=10, height=10, bg="white", highlightthickness=0)
            dot.pack(side="left", padx=(0, 6))
            dot.create_oval(1, 1, 9, 9, fill=color, outline="")

            tk.Label(
                row,
                text=self._t(label_key, default=label_default),
                fg="#2d3748",
                bg="white",
                font=("Helvetica", 10, "bold"),
            ).pack(side="left")

            tk.Label(
                row,
                text=self._t(rng_key, default=aq_range_defaults[rng_key]),
                fg="#a0aec0",
                bg="white",
                font=("Helvetica", 10),
            ).pack(side="right")

            tk.Frame(aq_wrap, bg="#e2e8f0", height=1).pack(fill="x", pady=(1, 0))

        tk.Frame(content, bg="#e2e8f0", height=1).pack(fill="x", padx=16, pady=(12, 0))

        ctk.CTkButton(
            content,
            text=self._t("refresh_data", default="🔄  Refresh Data"),
            fg_color="#4da6ff",
            hover_color="#3d96ef",
            text_color="white",
            corner_radius=10,
            height=38,
            font=("Helvetica", 12),
            command=self.reload_bars,
        ).pack(fill="x", padx=16, pady=14)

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

        self.cards_container.bind("<Configure>", self._on_cards_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)

    def _on_cards_configure(self, _e):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, e):
        self.canvas.itemconfig(self.cards_window, width=e.width)

    def _on_mousewheel(self, e):
        try:
            if self.canvas and self.canvas.winfo_exists():
                self.canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")
        except Exception:
            pass

    def _bind_scroll(self):
        if self.canvas and self.canvas.winfo_exists():
            self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _unbind_scroll(self):
        try:
            if self.canvas and self.canvas.winfo_exists():
                self.canvas.unbind_all("<MouseWheel>")
        except Exception:
            pass

    def _build_tabs(self):
        tab_row = tk.Frame(self.content_wrap, bg="#f0f4f8")
        tab_row.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))

        self._tab_btns: dict[str, ctk.CTkButton] = {}

        for i, (tab_key, label_key, default_label) in enumerate((
            ("all", "all_bars", "All Bars"),
            ("alerts", "alerts_tab", "Alerts"),
            ("warnings", "warnings_tab", "Warnings"),
        )):
            active = tab_key == self.active_tab
            btn = ctk.CTkButton(
                tab_row,
                text=self._t(label_key, default=default_label),
                fg_color="#4da6ff" if active else "#f0f4f8",
                text_color="white" if active else "#718096",
                hover_color="#3d96ef",
                corner_radius=20,
                height=32,
                width=110,
                border_width=1,
                border_color="#4da6ff" if active else "#cbd5e0",
                font=("Helvetica", 11),
                command=lambda n=tab_key: self._on_tab_click(n),
            )
            btn.grid(row=0, column=i, padx=(0, 8), sticky="w")
            self._tab_btns[tab_key] = btn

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

    def reload_bars(self):
        user = self.controller.model.current_user
        district = (user.district if user and hasattr(user, "district") else "") or ""

        if district:
            raw = []
            for d in district.split(","):
                d = d.strip()
                if d:
                    raw += self.controller.load_bars_by_district(d)
        else:
            raw = self.controller.load_bars_from_json()

        occupancy_pct_map = {
            "empty": 10,
            "quiet": 30,
            "moderate": 55,
            "busy": 75,
            "packed": 95,
        }

        enriched: list[dict] = []
        seen_ids = set()

        for b in raw:
            bar_id = b.get("id")
            if bar_id in seen_ids:
                continue
            seen_ids.add(bar_id)

            sensor = self.controller.load_bar_sensor_data(bar_id)
            occupancy_label = (sensor.get("occupancy") or "empty").strip().lower()
            occupancy = occupancy_pct_map.get(occupancy_label, 0)

            try:
                light = int(sensor.get("aqi_value", 75))
            except (TypeError, ValueError):
                light = 75

            enriched.append({
                **b,
                "occupancy": occupancy,
                "light_level": light,
                "status": _bar_status(occupancy, light),
            })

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
        self._tab_btns["all"].configure(text=self._t("all_bars", default="All Bars"))
        self._tab_btns["alerts"].configure(
            text=self._t("alerts_tab", default="Alerts") + f" ({alerts})"
        )
        self._tab_btns["warnings"].configure(
            text=self._t("warnings_tab", default="Warnings") + f" ({warnings})"
        )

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
            tk.Label(
                self.cards_container,
                text=self._t("no_bars_filtered", default="No bars to display for this filter."),
                fg="#718096",
                bg="#f0f4f8",
                font=("Helvetica", 11),
            ).pack(anchor="w", pady=(20, 0))
            return

        for i, bar in enumerate(bars):
            r, c = divmod(i, 2)
            self._build_bar_card(bar, r, c)

        self.cards_container.columnconfigure(0, weight=1)
        self.cards_container.columnconfigure(1, weight=1)

    def _build_bar_card(self, bar: dict, row: int, col: int):
        occupancy: int = bar["occupancy"]
        status: str = bar["status"]
        aqi: int = bar["light_level"]

        badge_cfg = {
            "alert": (self._t("status_alert", default="🚨  ALERT"), "#c53030", "#fed7d7"),
            "warning": (self._t("status_warning", default="⚠️  WARNING"), "#d69e2e", "#fef3c7"),
            "normal": (self._t("status_normal", default="✔  NORMAL"), "#276749", "#c6f6d5"),
        }
        badge_text, badge_fg, badge_bg = badge_cfg.get(status, badge_cfg["normal"])
        occ_pct = min(occupancy, 100) / 100
        aqi_pct = min(aqi, 200) / 200

        card = ctk.CTkFrame(
            self.cards_container,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0",
        )
        card.grid(row=row, column=col, sticky="nsew", padx=(0 if col == 0 else 10, 0), pady=(0, 12))

        header = tk.Frame(card, bg="white")
        header.pack(fill="x", padx=20, pady=(16, 3))

        tk.Label(
            header,
            text=bar["name"],
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 13, "bold"),
        ).pack(side="left")

        tk.Label(
            header,
            text=badge_text,
            fg=badge_fg,
            bg=badge_bg,
            font=("Helvetica", 10),
            padx=8,
            pady=3,
        ).pack(side="right")

        tk.Label(
            card,
            text=f"{bar.get('address', '')} · {bar.get('district', '')}",
            fg="#a0aec0",
            bg="white",
            font=("Helvetica", 10),
        ).pack(anchor="w", padx=20, pady=(0, 12))

        occ_hdr = tk.Frame(card, bg="white")
        occ_hdr.pack(fill="x", padx=20)
        tk.Label(
            occ_hdr,
            text=self._t("occupancy_title", default="👥  Occupancy"),
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 11, "bold"),
        ).pack(side="left")
        tk.Label(
            occ_hdr,
            text=f"{occupancy}%",
            fg="#a0aec0",
            bg="white",
            font=("Helvetica", 10),
        ).pack(side="right")

        occ_bg = tk.Frame(card, bg="#e2e8f0", height=6)
        occ_bg.pack(fill="x", padx=20, pady=(4, 2))
        occ_bg.pack_propagate(False)
        tk.Frame(occ_bg, bg=_occupancy_color(occupancy), height=6).place(relwidth=occ_pct, relheight=1)

        tk.Label(
            card,
            text=(
                self._t("crowd_desc_busy", default="Popular time")
                if occupancy >= 50
                else self._t("crowd_desc_quiet", default="Relaxed atmosphere")
            ),
            fg="#a0aec0",
            bg="white",
            font=("Helvetica", 10),
        ).pack(anchor="w", padx=20, pady=(0, 10))

        if aqi <= 50:
            aqi_color = "#38a169"
            aqi_note = self._t("aq_good", default="Good")
        elif aqi <= 100:
            aqi_color = "#d69e2e"
            aqi_note = self._t("aq_moderate", default="Moderate")
        else:
            aqi_color = "#e53e3e"
            aqi_note = self._t("aq_poor", default="Poor")

        aq_hdr = tk.Frame(card, bg="white")
        aq_hdr.pack(fill="x", padx=20)
        tk.Label(
            aq_hdr,
            text=self._t("aq_section_title", default="🌿  Air Quality"),
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 11, "bold"),
        ).pack(side="left")
        tk.Label(
            aq_hdr,
            text=f"{aqi} AQI  ({aqi_note})",
            fg="#a0aec0",
            bg="white",
            font=("Helvetica", 10),
        ).pack(side="right")

        aq_bg = tk.Frame(card, bg="#e2e8f0", height=6)
        aq_bg.pack(fill="x", padx=20, pady=(4, 2))
        aq_bg.pack_propagate(False)
        tk.Frame(aq_bg, bg=aqi_color, height=6).place(relwidth=aqi_pct, relheight=1)

        tk.Frame(card, bg="#e2e8f0", height=1).pack(fill="x", padx=20, pady=(8, 8))

        tk.Label(
            card,
            text=(
                f"{self._t('status_prefix', default='Status:')} "
                f"{self._t(f'status_{status}', default=status.title())} • "
                f"{self._t('just_now', default='Just now')}"
            ),
            fg="#a0aec0",
            bg="white",
            font=("Helvetica", 10),
        ).pack(anchor="w", padx=20, pady=(0, 14))

    def on_show(self):
        super().on_show()
        self.update_district_badge()
        self._bind_scroll()
        self.reload_bars()
        self.update_inbox_badge()

    def on_hide(self):
        self._unbind_scroll()

    def _on_all_time_report(self):
        self.controller.nav.route("ReportAll")

    def _on_weekly_report(self):
        self.controller.nav.route("Report7")

    def open_requests_popup(self):
        self.requests_popup = RequestsView.city_council(
            self.winfo_toplevel(),
            self.controller,
        )

    def open_create_council_modal(self):
        choices = self.controller.get_city_council_choices()
        self._council_choice_map = {
            choice["label"]: choice["council_id"]
            for choice in choices
            if choice.get("label") and choice.get("council_id") is not None
        }
        choice_labels = list(self._council_choice_map.keys())

        modal = tk.Toplevel(self)
        modal.title("Create City Council Account")
        modal.geometry("500x660")
        modal.resizable(False, False)
        modal.configure(bg="white")
        modal.grab_set()
        self._new_council_dropdown_open = False

        header = tk.Frame(modal, bg="white")
        header.pack(fill="x", padx=20, pady=(18, 0))

        tk.Label(
            header,
            text="Create City Council Account",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 15, "bold"),
        ).pack(side="left")

        tk.Button(
            header,
            text="X",
            fg="#718096",
            bg="white",
            font=("Helvetica", 12),
            bd=0,
            cursor="hand2",
            command=modal.destroy,
        ).pack(side="right")

        tk.Label(
            modal,
            text="Assign the new account to one or more existing city council districts.",
            fg="#718096",
            bg="white",
            font=("Helvetica", 10),
        ).pack(anchor="w", padx=20, pady=(4, 16))

        form = tk.Frame(modal, bg="white")
        form.pack(fill="x", padx=20)

        fields = [
            ("Name", "username", ""),
            ("Email", "email", ""),
            ("Password", "password", "*"),
            ("Confirm Password", "confirm", "*"),
        ]

        self._new_council_vars = {}
        for label, key, show in fields:
            tk.Label(
                form,
                text=label,
                fg="#4a5568",
                bg="white",
                font=("Helvetica", 11, "bold"),
            ).pack(anchor="w", pady=(0, 4))

            var = tk.StringVar()
            self._new_council_vars[key] = var
            entry = ctk.CTkEntry(
                form,
                textvariable=var,
                show=show,
                fg_color="white",
                border_color="#e2e8f0",
                text_color="#2d3748",
                height=38,
            )
            entry.pack(fill="x", pady=(0, 10))

        tk.Label(
            form,
            text="City Councils / Districts",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11, "bold"),
        ).pack(anchor="w", pady=(0, 4))

        self._new_council_choice_vars = {}
        self._new_council_dropdown_button = ctk.CTkButton(
            form,
            text="Select city councils  v" if choice_labels else "No councils available",
            fg_color="white",
            hover_color="#f0f4f8",
            text_color="#2d3748",
            corner_radius=10,
            border_width=1,
            border_color="#e2e8f0",
            height=38,
            font=("Helvetica", 12),
            anchor="w",
            state="normal" if choice_labels else "disabled",
            command=self._toggle_council_dropdown,
        )
        self._new_council_dropdown_button.pack(fill="x", pady=(0, 4))

        self._new_council_dropdown_frame = ctk.CTkScrollableFrame(
            form,
            fg_color="white",
            corner_radius=10,
            border_width=1,
            border_color="#e2e8f0",
            height=130,
        )

        if choice_labels:
            for label in choice_labels:
                var = tk.BooleanVar(value=False)
                self._new_council_choice_vars[label] = var
                ctk.CTkCheckBox(
                    self._new_council_dropdown_frame,
                    text=label,
                    variable=var,
                    fg_color="#378ADD",
                    hover_color="#f0f4f8",
                    checkmark_color="white",
                    text_color="#2d3748",
                    font=("Helvetica", 12),
                    command=self._update_council_dropdown_text,
                ).pack(anchor="w", padx=8, pady=5)

        self._new_council_status = tk.Label(
            modal,
            text="" if choice_labels else "No existing city councils were found.",
            fg="#e53e3e" if not choice_labels else "#718096",
            bg="white",
            font=("Helvetica", 10),
            wraplength=420,
            justify="left",
        )
        self._new_council_status.pack(anchor="w", padx=20, pady=(0, 10))

        footer = tk.Frame(modal, bg="white")
        footer.pack(fill="x", padx=20, pady=(0, 18))

        ctk.CTkButton(
            footer,
            text="Cancel",
            fg_color="#f0f4f8",
            hover_color="#e2e8f0",
            text_color="#4a5568",
            corner_radius=8,
            height=36,
            border_width=1,
            border_color="#e2e8f0",
            font=("Helvetica", 11),
            command=modal.destroy,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            footer,
            text="Create Account",
            fg_color="#378ADD",
            hover_color="#2b6cb0",
            text_color="white",
            corner_radius=8,
            height=36,
            font=("Helvetica", 11),
            state="normal" if choice_labels else "disabled",
            command=lambda: self._submit_new_council(modal),
        ).pack(side="right")

    def _toggle_council_dropdown(self):
        if self._new_council_dropdown_open:
            self._new_council_dropdown_frame.pack_forget()
            self._new_council_dropdown_open = False
            self._update_council_dropdown_text()
            return

        self._new_council_dropdown_frame.pack(fill="x", pady=(0, 12))
        self._new_council_dropdown_open = True
        self._update_council_dropdown_text()

    def _update_council_dropdown_text(self):
        selected = [
            label
            for label, var in self._new_council_choice_vars.items()
            if var.get()
        ]

        if not selected:
            text = "Select city councils  v"
        elif len(selected) == 1:
            text = "1 district selected  v"
        else:
            text = f"{len(selected)} districts selected  v"

        self._new_council_dropdown_button.configure(text=text)

    def _submit_new_council(self, modal):
        council_ids = [
            self._council_choice_map[label]
            for label, var in self._new_council_choice_vars.items()
            if var.get()
        ]

        result = self.controller.create_city_council_account(
            self._new_council_vars["username"].get(),
            self._new_council_vars["email"].get(),
            self._new_council_vars["password"].get(),
            self._new_council_vars["confirm"].get(),
            council_ids,
        )

        if result.get("ok"):
            messagebox.showinfo(
                "City Council Created",
                result.get("message", "City council account created."),
            )
            modal.destroy()
            return

        self._new_council_status.config(
            text=result.get("error", "Could not create city council account."),
            fg="#e53e3e",
        )
