import tkinter as tk
import customtkinter as ctk
from tkinter import messagebox
from Views.BaseView import BaseView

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

        self.sub_role_label.config(text="Smart City")
        self.role_label.config(text="City Council")
        self.subtitle_label.config(
            text="Monitor occupancy and lighting levels across all registered venues"
        )

        # Must be set before _add_report_buttons so the badge label can reference it
        self._badge_var = tk.StringVar(value="")

        self._add_report_buttons()

        self.active_tab = "All Bars"
        self._bars_cache: list[dict] = []

        self._rebuild_after_inbox()

    def _add_report_buttons(self):
        right_frame = self.map_button.master

        for widget in right_frame.winfo_children():
            widget.destroy()

        right_frame.grid_columnconfigure(0, weight=0)
        right_frame.grid_columnconfigure(1, weight=0)
        right_frame.grid_columnconfigure(2, weight=0)
        right_frame.grid_columnconfigure(3, weight=0)
        right_frame.grid_columnconfigure(4, weight=0)

        ctk.CTkButton(
            right_frame,
            text="Incoming Requests",
            fg_color="#f59e0b",
            hover_color="#d97706",
            text_color="white",
            corner_radius=12,
            height=36,
            font=("Helvetica", 12),
            command=self.open_requests_popup,
        ).grid(row=0, column=0, padx=(0, 8), pady=10)

        ctk.CTkButton(
            right_frame,
            text="📋  All-Time Report",
            fg_color="#22c55e",
            hover_color="#16a34a",
            text_color="white",
            corner_radius=12,
            height=36,
            font=("Helvetica", 12),
            command=self._on_all_time_report,
        ).grid(row=0, column=1, padx=(0, 8), pady=10)

        ctk.CTkButton(
            right_frame,
            text="📊  Weekly Report",
            fg_color="#22c55e",
            hover_color="#16a34a",
            text_color="white",
            corner_radius=12,
            height=36,
            font=("Helvetica", 12),
            command=self._on_weekly_report,
        ).grid(row=0, column=2, padx=(0, 8), pady=10)

        # Inbox button with unread badge — fixed to column 3 (was clashing with Weekly Report at column 2)
        inbox_container = tk.Frame(right_frame, bg="#4da6ff")
        inbox_container.grid(row=0, column=3, padx=(0, 8), pady=10)

        self.inbox_button = ctk.CTkButton(
            inbox_container,
            text="✉  Inbox",
            fg_color="#1e88e5",
            hover_color="#1669c1",
            text_color="white",
            corner_radius=12,
            height=36,
            border_width=1,
            border_color="#90caf9",
            font=("Helvetica", 12),
            command=self._on_inbox_click
        )
        self.inbox_button.pack()

        self._badge_label = tk.Label(
            inbox_container,
            textvariable=self._badge_var,
            fg="white",
            bg="#e74c3c",
            font=("Helvetica", 8, "bold"),
            padx=4,
            pady=0
        )
        self._badge_label.place_forget()

        self.logout_button = ctk.CTkButton(
            right_frame,
            text="Logout",
            fg_color="#e74c3c",
            hover_color="#c0392b",
            text_color="white",
            corner_radius=12,
            height=36,
            border_width=1,
            border_color="#ec7063",
            font=("Helvetica", 12),
            command=self.logout
        )
        self.logout_button.grid(row=0, column=4, padx=(8, 0), pady=10, sticky="e")

    # --------------------------------------------------
    # Override: fully rebuild dashboard after returning
    # from inbox, so _stat_labels always points to fresh
    # widgets (clear_main() destroys the old ones)
    # --------------------------------------------------
    def _rebuild_after_inbox(self):
        self.clear_main()

        self.main_container.grid_rowconfigure(0, weight=0)
        self.main_container.grid_rowconfigure(1, weight=1)
        self.main_container.grid_columnconfigure(0, weight=4)
        self.main_container.grid_columnconfigure(1, weight=1)

        self._stat_labels = {}
        self._build_stats_row()
        self._build_sidebar()
        self._build_content_area()
        self.reload_bars()
        self.update_district_badge()
        self.update_inbox_badge()

    def _build_stats_row(self):
        stats_row = tk.Frame(self.main_container, bg="#f0f4f8")
        stats_row.grid(
            row=0,
            column=0,
            columnspan=2,
            sticky="ew",
            pady=(0, 16)
        )

        stats_row.columnconfigure(0, weight=1)
        stats_row.columnconfigure(1, weight=1)
        stats_row.columnconfigure(2, weight=1)

        self._stat_labels: dict[str, tk.Label] = {}

        for i, (title, key, color) in enumerate([
            ("Total Bars", "total", "#4a5568"),
            ("Alerts", "alerts", "#ef4444"),
            ("Warnings", "warnings", "#fbbf24"),
        ]):
            card = ctk.CTkFrame(
                stats_row,
                fg_color="white",
                corner_radius=12,
                border_width=1,
                border_color="#e2e8f0"
            )
            card.grid(
                row=0,
                column=i,
                sticky="nsew",
                padx=(0 if i == 0 else 12, 0)
            )

            tk.Label(
                card,
                text=title,
                fg="#a0aec0",
                bg="white",
                font=("Helvetica", 11)
            ).pack(pady=(16, 2))

            lbl = tk.Label(
                card,
                text="—",
                fg=color,
                bg="white",
                font=("Helvetica", 28, "bold")
            )
            lbl.pack(pady=(0, 16))

            self._stat_labels[key] = lbl

    def _build_sidebar(self):
        self.info_box = tk.Frame(
            self.main_container,
            bg="white",
            relief="solid",
            borderwidth=1,
        )

        self.info_box.grid(
            row=1,
            column=1,
            sticky="nsew"
        )

        self.info_box.grid_rowconfigure(0, weight=1)
        self.info_box.grid_columnconfigure(0, weight=1)

        # Scroll canvas
        sidebar_canvas = tk.Canvas(
            self.info_box,
            bg="white",
            highlightthickness=0
        )
        sidebar_canvas.grid(row=0, column=0, sticky="nsew")

        sidebar_scroll = tk.Scrollbar(
            self.info_box,
            orient="vertical",
            command=sidebar_canvas.yview
        )
        sidebar_scroll.grid(row=0, column=1, sticky="ns")

        sidebar_canvas.configure(yscrollcommand=sidebar_scroll.set)

        content = tk.Frame(sidebar_canvas, bg="white")

        sidebar_window = sidebar_canvas.create_window(
            (0, 0),
            window=content,
            anchor="nw"
        )

        def on_sidebar_configure(event):
            sidebar_canvas.configure(
                scrollregion=sidebar_canvas.bbox("all")
            )

        def on_sidebar_canvas(event):
            sidebar_canvas.itemconfig(
                sidebar_window,
                width=event.width
            )

        content.bind("<Configure>", on_sidebar_configure)
        sidebar_canvas.bind("<Configure>", on_sidebar_canvas)

        tk.Label(
            content,
            text="Signals & Thresholds",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 13, "bold"),
        ).pack(anchor="w", padx=20, pady=(20, 12))

        occ_wrap = tk.Frame(content, bg="white")
        occ_wrap.pack(fill="x", padx=20, pady=(0, 4))

        tk.Label(
            occ_wrap,
            text="👥  Occupancy",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 11, "bold")
        ).pack(anchor="w", pady=(0, 4))

        for color, label, rng in [
            ("#10b981", "Empty", "0–20%"),
            ("#34d399", "Quiet", "20–40%"),
            ("#fbbf24", "Moderate", "40–60%"),
            ("#fb923c", "Busy", "60–80%"),
            ("#ef4444", "Packed", "80–100%"),
        ]:
            row = tk.Frame(occ_wrap, bg="white")
            row.pack(fill="x", pady=1)

            dot = tk.Canvas(row, width=10, height=10, bg="white", highlightthickness=0)
            dot.pack(side="left", padx=(0, 6))
            dot.create_oval(1, 1, 9, 9, fill=color, outline="")

            tk.Label(
                row,
                text=label,
                fg="#2d3748",
                bg="white",
                font=("Helvetica", 10, "bold")
            ).pack(side="left")

            tk.Label(
                row,
                text=rng,
                fg="#a0aec0",
                bg="white",
                font=("Helvetica", 10)
            ).pack(side="right")

            tk.Frame(occ_wrap, bg="#e2e8f0", height=1).pack(fill="x", pady=(1, 0))

        aq_wrap = tk.Frame(content, bg="white")
        aq_wrap.pack(fill="x", padx=20, pady=(10, 4))

        tk.Label(
            aq_wrap,
            text="🌿  Air Quality (AQI)",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 11, "bold")
        ).pack(anchor="w", pady=(0, 4))

        for color, label, rng in [
            ("#bbf7d0", "Good", "≤ 50"),
            ("#fef08a", "Moderate", "51–100"),
            ("#fecaca", "Poor", "> 100"),
        ]:
            row = tk.Frame(aq_wrap, bg="white")
            row.pack(fill="x", pady=1)

            dot = tk.Canvas(row, width=10, height=10, bg="white", highlightthickness=0)
            dot.pack(side="left", padx=(0, 6))
            dot.create_oval(1, 1, 9, 9, fill=color, outline="")

            tk.Label(
                row,
                text=label,
                fg="#2d3748",
                bg="white",
                font=("Helvetica", 10, "bold")
            ).pack(side="left")

            tk.Label(
                row,
                text=rng,
                fg="#a0aec0",
                bg="white",
                font=("Helvetica", 10)
            ).pack(side="right")

            tk.Frame(aq_wrap, bg="#e2e8f0", height=1).pack(fill="x", pady=(1, 0))

        tk.Frame(content, bg="#e2e8f0", height=1).pack(fill="x", padx=16, pady=(12, 0))

        ctk.CTkButton(
            content,
            text="🔄  Refresh Data",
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

        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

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

    def _build_tabs(self):
        tab_row = tk.Frame(self.content_wrap, bg="#f0f4f8")
        tab_row.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))

        self._tab_btns: dict[str, ctk.CTkButton] = {}

        for i, name in enumerate(("All Bars", "Alerts", "Warnings")):
            active = name == self.active_tab

            btn = ctk.CTkButton(
                tab_row,
                text=name,
                fg_color="#4da6ff" if active else "#f0f4f8",
                text_color="white" if active else "#718096",
                hover_color="#3d96ef",
                corner_radius=20,
                height=32,
                width=110,
                border_width=1,
                border_color="#4da6ff" if active else "#cbd5e0",
                font=("Helvetica", 11),
                command=lambda n=name: self._on_tab_click(n),
            )

            btn.grid(row=0, column=i, padx=(0, 8), sticky="w")
            self._tab_btns[name] = btn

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
        for b in raw:
            sensor = self.controller.load_bar_sensor_data(b["id"])
            occupancy_label = (sensor.get("occupancy") or "empty").strip().lower()
            occupancy = occupancy_pct_map.get(occupancy_label, 0)
            # aqi_value: lower is better (good ≤50, moderate ≤100, poor >100)
            # light_level reused as aqi for the card display; keep field name as-is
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
        self._tab_btns["All Bars"].configure(text="All Bars")
        self._tab_btns["Alerts"].configure(text=f"Alerts ({alerts})")
        self._tab_btns["Warnings"].configure(text=f"Warnings ({warnings})")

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
                fg="#718096",
                bg="#f0f4f8",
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
        status: str = bar["status"]

        aqi: int = bar["light_level"]   # holds aqi_value from real sensor data

        badge_cfg = {
            "alert": ("🚨  ALERT", "#c53030", "#fed7d7"),
            "warning": ("⚠️  WARNING", "#d69e2e", "#fef3c7"),
            "normal": ("✔  NORMAL", "#276749", "#c6f6d5"),
        }
        badge_text, badge_fg, badge_bg = badge_cfg[status]
        occ_pct = min(occupancy, 100) / 100
        aqi_pct = min(aqi, 200) / 200

        card = ctk.CTkFrame(
            self.cards_container,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0"
        )
        card.grid(row=row, column=col, sticky="nsew", padx=(0 if col == 0 else 10, 0), pady=(0, 12))

        header = tk.Frame(card, bg="white")
        header.pack(fill="x", padx=20, pady=(16, 3))
        tk.Label(
            header,
            text=bar["name"],
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(side="left")
        tk.Label(
            header,
            text=badge_text,
            fg=badge_fg,
            bg=badge_bg,
            font=("Helvetica", 10),
            padx=8,
            pady=3
        ).pack(side="right")

        tk.Label(
            card,
            text=f"{bar.get('address', '')} · {bar.get('district', '')}",
            fg="#a0aec0",
            bg="white",
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=20, pady=(0, 12))

        occ_hdr = tk.Frame(card, bg="white")
        occ_hdr.pack(fill="x", padx=20)
        tk.Label(
            occ_hdr,
            text="👥  Occupancy",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 11, "bold")
        ).pack(side="left")
        tk.Label(
            occ_hdr,
            text=f"{occupancy}%",
            fg="#a0aec0",
            bg="white",
            font=("Helvetica", 10)
        ).pack(side="right")

        occ_bg = tk.Frame(card, bg="#e2e8f0", height=6)
        occ_bg.pack(fill="x", padx=20, pady=(4, 2))
        occ_bg.pack_propagate(False)
        tk.Frame(occ_bg, bg=_occupancy_color(occupancy), height=6).place(relwidth=occ_pct, relheight=1)

        tk.Label(
            card,
            text="Popular time" if occupancy >= 50 else "Relaxed atmosphere",
            fg="#a0aec0",
            bg="white",
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=20, pady=(0, 10))

        # Air Quality row
        if aqi <= 50:
            aqi_color = "#38a169"
            aqi_note = "Good"
        elif aqi <= 100:
            aqi_color = "#d69e2e"
            aqi_note = "Moderate"
        else:
            aqi_color = "#e53e3e"
            aqi_note = "Poor"

        aq_hdr = tk.Frame(card, bg="white")
        aq_hdr.pack(fill="x", padx=20)
        tk.Label(
            aq_hdr,
            text="🌿  Air Quality",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 11, "bold")
        ).pack(side="left")
        tk.Label(
            aq_hdr,
            text=f"{aqi} AQI  ({aqi_note})",
            fg="#a0aec0",
            bg="white",
            font=("Helvetica", 10)
        ).pack(side="right")

        aq_bg = tk.Frame(card, bg="#e2e8f0", height=6)
        aq_bg.pack(fill="x", padx=20, pady=(4, 2))
        aq_bg.pack_propagate(False)
        tk.Frame(aq_bg, bg=aqi_color, height=6).place(relwidth=aqi_pct, relheight=1)

        tk.Frame(card, bg="#e2e8f0", height=1).pack(fill="x", padx=20, pady=(8, 8))

        tk.Label(
            card,
            text=f"Status: {status.title()} • Just now",
            fg="#a0aec0",
            bg="white",
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=20, pady=(0, 14))

    def on_show(self):
        super().on_show()
        self.update_district_badge()
        self.reload_bars()

    def _on_all_time_report(self):
        self.controller.nav.route("ReportAll")

    def _on_weekly_report(self):
        self.controller.nav.route("Report7")

    def open_requests_popup(self):
        self.requests_popup = ctk.CTkToplevel(self.winfo_toplevel())
        self.requests_popup.title("Incoming Requests")
        self.requests_popup.geometry("900x600")
        self.requests_popup.transient(self.winfo_toplevel())
        self.requests_popup.grab_set()

        popup_wrap = tk.Frame(self.requests_popup, bg="#f7fafc")
        popup_wrap.pack(fill="both", expand=True, padx=20, pady=20)

        header_row = tk.Frame(popup_wrap, bg="#f7fafc")
        header_row.pack(fill="x", pady=(0, 12))

        tk.Label(
            header_row,
            text="Incoming Requests",
            fg="#2d3748",
            bg="#f7fafc",
            font=("Helvetica", 18, "bold")
        ).pack(side="left")

        ctk.CTkButton(
            header_row,
            text="Refresh",
            width=100,
            height=36,
            command=self.load_requests
        ).pack(side="right")

        self.requests_count_label = tk.Label(
            popup_wrap,
            text="",
            fg="#718096",
            bg="#f7fafc",
            font=("Helvetica", 10)
        )
        self.requests_count_label.pack(anchor="w", pady=(0, 8))

        self.requests_canvas = tk.Canvas(popup_wrap, bg="#f7fafc", highlightthickness=0)
        self.requests_canvas.pack(side="left", fill="both", expand=True)

        requests_scrollbar = tk.Scrollbar(
            popup_wrap,
            orient="vertical",
            command=self.requests_canvas.yview
        )
        requests_scrollbar.pack(side="right", fill="y")

        self.requests_canvas.configure(yscrollcommand=requests_scrollbar.set)

        self.requests_cards_container = tk.Frame(self.requests_canvas, bg="#f7fafc")
        self.requests_cards_window = self.requests_canvas.create_window(
            (0, 0),
            window=self.requests_cards_container,
            anchor="nw"
        )

        self.requests_cards_container.bind("<Configure>", self._on_request_cards_configure)
        self.requests_canvas.bind("<Configure>", self._on_request_canvas_configure)
        self.requests_canvas.bind_all("<MouseWheel>", self._on_request_mousewheel)

        self.load_requests()

    def _on_request_cards_configure(self, _event):
        self.requests_canvas.configure(scrollregion=self.requests_canvas.bbox("all"))

    def _on_request_canvas_configure(self, event):
        self.requests_canvas.itemconfig(self.requests_cards_window, width=event.width)

    def _on_request_mousewheel(self, event):
        self.requests_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def load_requests(self):
        for widget in self.requests_cards_container.winfo_children():
            widget.destroy()

        bar_requests = self.controller.get_pending_bar_requests()
        transfer_requests = self.controller.get_pending_transfer_requests()
        update_requests = self.controller.get_pending_update_requests()

        total_count = len(bar_requests) + len(transfer_requests) + len(update_requests)
        self.requests_count_label.config(
            text=f"{total_count} pending request{'s' if total_count != 1 else ''}"
        )

        if not bar_requests and not transfer_requests and not update_requests:
            tk.Label(
                self.requests_cards_container,
                text="No pending requests.",
                fg="#718096",
                bg="#f7fafc",
                font=("Helvetica", 11)
            ).pack(anchor="w", pady=(20, 0))
            return

        if bar_requests:
            tk.Label(
                self.requests_cards_container,
                text="Bar Creation Requests",
                fg="#2d3748",
                bg="#f7fafc",
                font=("Helvetica", 14, "bold")
            ).pack(anchor="w", pady=(0, 10))

            for request in bar_requests:
                self.build_request_card(request)

        if transfer_requests:
            tk.Label(
                self.requests_cards_container,
                text="Bar Transfer Requests",
                fg="#2d3748",
                bg="#f7fafc",
                font=("Helvetica", 14, "bold")
            ).pack(anchor="w", pady=(16, 10))

            for request in transfer_requests:
                self.build_transfer_request_card(request)

        if update_requests:
            tk.Label(
                self.requests_cards_container,
                text="Bar Update Requests",
                fg="#2d3748",
                bg="#f7fafc",
                font=("Helvetica", 14, "bold")
            ).pack(anchor="w", pady=(16, 10))

            for request in update_requests:
                self.build_update_request_card(request)

    def build_request_card(self, request):
        card = ctk.CTkFrame(
            self.requests_cards_container,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0"
        )
        card.pack(fill="x", pady=(0, 12))

        top_row = tk.Frame(card, bg="white")
        top_row.pack(fill="x", padx=20, pady=(16, 8))

        tk.Label(
            top_row,
            text=request["bar_name"],
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 14, "bold")
        ).pack(side="left")

        tk.Label(
            top_row,
            text="Pending",
            fg="#975a16",
            bg="#fefcbf",
            font=("Helvetica", 10),
            padx=8,
            pady=3
        ).pack(side="right")

        tk.Label(
            card,
            text=f"Customer Email: {request['customer_email']}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"Bar Address: {request['bar_address']}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"License Type: {request['license_type']}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"District: {request['district_name']}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=20, pady=(0, 10))

        button_row = tk.Frame(card, bg="white")
        button_row.pack(fill="x", padx=20, pady=(0, 16))

        ctk.CTkButton(
            button_row,
            text="Approve",
            fg_color="#38a169",
            hover_color="#2f855a",
            width=120,
            command=lambda r=request["request_id"]: self.approve_request(r)
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            button_row,
            text="Reject",
            fg_color="#e53e3e",
            hover_color="#c53030",
            width=120,
            command=lambda r=request["request_id"]: self.reject_request(r)
        ).pack(side="left")

    def build_transfer_request_card(self, request):
        card = ctk.CTkFrame(
            self.requests_cards_container,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0"
        )
        card.pack(fill="x", pady=(0, 12))

        top_row = tk.Frame(card, bg="white")
        top_row.pack(fill="x", padx=20, pady=(16, 8))

        tk.Label(
            top_row,
            text=f"{request['bar_name']} ({request['bar_id']})",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 14, "bold")
        ).pack(side="left")

        tk.Label(
            top_row,
            text="Transfer Pending",
            fg="#975a16",
            bg="#fefcbf",
            font=("Helvetica", 10),
            padx=8,
            pady=3
        ).pack(side="right")

        tk.Label(
            card,
            text=f"Current Owner: {request['current_owner_name']} ({request['current_owner_email']})",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"New Owner: {request['new_owner_name']} ({request['new_owner_email']})",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"Requested At: {request['requested_at']}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=20, pady=(0, 10))

        button_row = tk.Frame(card, bg="white")
        button_row.pack(fill="x", padx=20, pady=(0, 16))

        ctk.CTkButton(
            button_row,
            text="Approve",
            fg_color="#38a169",
            hover_color="#2f855a",
            width=120,
            command=lambda r=request["transfer_id"]: self.approve_transfer_request(r)
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            button_row,
            text="Reject",
            fg_color="#e53e3e",
            hover_color="#c53030",
            width=120,
            command=lambda r=request["transfer_id"]: self.reject_transfer_request(r)
        ).pack(side="left")

    def build_update_request_card(self, request):
        card = ctk.CTkFrame(
            self.requests_cards_container,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0"
        )
        card.pack(fill="x", pady=(0, 12))

        top_row = tk.Frame(card, bg="white")
        top_row.pack(fill="x", padx=20, pady=(16, 8))

        tk.Label(
            top_row,
            text=f"{request['current_bar_name']} ({request['bar_id']})",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 14, "bold")
        ).pack(side="left")

        tk.Label(
            top_row,
            text="Update Pending",
            fg="#975a16",
            bg="#fefcbf",
            font=("Helvetica", 10),
            padx=8,
            pady=3
        ).pack(side="right")

        tk.Label(
            card,
            text=f"Owner: {request['owner_name']} ({request['owner_email']})",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"New Name: {request['new_name'] or '-'}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"New Address: {request['new_address'] or '-'}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"New Capacity: {request['new_capacity'] if request['new_capacity'] is not None else '-'}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"Reason: {request['reason'] or '-'}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=20, pady=(0, 10))

        button_row = tk.Frame(card, bg="white")
        button_row.pack(fill="x", padx=20, pady=(0, 16))

        ctk.CTkButton(
            button_row,
            text="Approve",
            fg_color="#38a169",
            hover_color="#2f855a",
            width=120,
            command=lambda r=request["update_id"]: self.approve_update_request(r)
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            button_row,
            text="Reject",
            fg_color="#e53e3e",
            hover_color="#c53030",
            width=120,
            command=lambda r=request["update_id"]: self.reject_update_request(r)
        ).pack(side="left")

    def approve_request(self, request_id):
        success, message = self.controller.approve_bar_request(request_id)
        if success:
            messagebox.showinfo("Success", message)
            self.load_requests()
        else:
            messagebox.showerror("Error", message)

    def reject_request(self, request_id):
        success, message = self.controller.reject_bar_request(request_id)
        if success:
            messagebox.showinfo("Success", message)
            self.load_requests()
        else:
            messagebox.showerror("Error", message)

    def approve_transfer_request(self, transfer_id):
        success, message = self.controller.approve_transfer_request(transfer_id)
        if success:
            messagebox.showinfo("Success", message)
            self.load_requests()
        else:
            messagebox.showerror("Error", message)

    def reject_transfer_request(self, transfer_id):
        success, message = self.controller.reject_transfer_request(transfer_id)
        if success:
            messagebox.showinfo("Success", message)
            self.load_requests()
        else:
            messagebox.showerror("Error", message)

    def approve_update_request(self, update_id):
        success, message = self.controller.approve_update_request(update_id)
        if success:
            messagebox.showinfo("Success", message)
            self.load_requests()
        else:
            messagebox.showerror("Error", message)

    def reject_update_request(self, update_id):
        success, message = self.controller.reject_update_request(update_id)
        if success:
            messagebox.showinfo("Success", message)
            self.load_requests()
        else:
            messagebox.showerror("Error", message)