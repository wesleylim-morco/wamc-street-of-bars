import tkinter as tk
import customtkinter as ctk
import functools
from compat import scroll_delta, bind_mousewheel_all, unbind_mousewheel_all

BLUE = "#4da6ff"
BLUE_DARK = "#1e88e5"
BLUE_DARKER = "#1565C0"
HEADER_BG = "#4da6ff"
BG = "#f0f4f8"
WHITE = "white"
BORDER = "#e2e8f0"
TEXT_DARK = "#2d3748"
TEXT_MID = "#4a5568"
TEXT_LIGHT = "#718096"
TEXT_MUTED = "#a0aec0"

OCC_COLORS = {
    "empty":    "#10b981",
    "quiet":    "#34d399",
    "moderate": "#fbbf24",
    "busy":     "#fb923c",
    "packed":   "#ef4444",
    "n/a":      "#a0aec0",
}


def _occ_color(occ):
    return OCC_COLORS.get((occ or "").lower(), "#a0aec0")


def _aq_color(val):
    if not val:
        return TEXT_MUTED
    if val <= 50:
        return "#38a169"
    if val <= 100:
        return "#d69e2e"
    return "#e53e3e"


def _occ_label(pct):
    if pct == 0:
        return "no_data"
    if pct <= 20:
        return "empty_label"
    if pct <= 40:
        return "quiet_label"
    if pct <= 60:
        return "moderate_label"
    if pct <= 80:
        return "busy_label"
    return "packed_label"


class ReportView(tk.Frame):
    def __init__(self, parent, controller, days: int):
        super().__init__(parent, bg=BG)
        self.controller = controller
        self.days = days

        if days == 0:
            self._label_key = "all_time_report"
            self._label = self._t("all_time_report", default="All-Time")
        elif days == 7:
            self._label_key = "weekly_report"
            self._label = self._t("weekly_report", default="Weekly")
        else:
            self._label_key = "report"
            self._label = self._t("report", default="Report")

        self._build_header()
        self._build_subtitle()
        self._build_scroll_area()

    def _t(self, key: str, default: str = "") -> str:
        try:
            return self.controller.t("report", key, default=default)
        except Exception:
            return default

    def _report_title(self) -> str:
        if self.days == 0:
            return self._t("all_time_report", default="📋  All-Time Report")
        if self.days == 7:
            return self._t("weekly_report", default="📊  Weekly Report")
        return self._t("historical_report", default="Historical Report")

    def _occ_label_t(self, pct: int) -> str:
        key = _occ_label(pct)
        default_map = {
            "no_data": "No data",
            "empty_label": "Empty",
            "quiet_label": "Quiet",
            "moderate_label": "Moderate",
            "busy_label": "Busy",
            "packed_label": "Packed",
        }
        return self._t(key, default=default_map.get(key, key))

    def _build_header(self):
        wrap = tk.Frame(self, bg=BG)
        wrap.pack(fill="x", padx=40, pady=(30, 0))

        header = ctk.CTkFrame(wrap, fg_color=HEADER_BG, corner_radius=16, height=100)
        header.pack(fill="x")
        header.pack_propagate(False)

        inner = tk.Frame(header, bg=HEADER_BG)
        inner.pack(fill="both", expand=True, padx=24, pady=16)

        left = tk.Frame(inner, bg=HEADER_BG)
        left.pack(side="left", fill="both", expand=True)

        self._welcome = tk.Label(left, text="", fg="white", bg=HEADER_BG, font=("Helvetica", 12))
        self._welcome.pack(anchor="w")

        self._title_label = tk.Label(
            left,
            text=self._report_title(),
            fg="white",
            bg=HEADER_BG,
            font=("Helvetica", 22, "bold")
        )
        self._title_label.pack(anchor="w")

        right = tk.Frame(inner, bg=HEADER_BG)
        right.pack(side="right", anchor="center")

        self.language_buttons: dict[str, ctk.CTkButton] = {}
        for code, label in [("en", "EN"), ("es", "ES")]:
            btn = ctk.CTkButton(
                right,
                text=label,
                command=functools.partial(self.controller.set_language, code),
                fg_color="#d1d5db",
                hover_color="#cbd5e1",
                text_color="#1f2937",
                corner_radius=14,
                width=40,
                height=30,
                font=("Helvetica", 12, "bold"),
            )
            btn.pack(side="left", padx=(0, 4))
            self.language_buttons[code] = btn

        self._back_button = ctk.CTkButton(
            right,
            text=self._t("back", default="← Back"),
            fg_color=BLUE_DARK,
            hover_color=BLUE_DARKER,
            text_color=WHITE,
            corner_radius=12,
            height=36,
            width=110,
            border_width=1,
            border_color="#90caf9",
            font=("Helvetica", 12),
            command=lambda: self.controller.nav.go_back("City")
        )
        self._back_button.pack(side="left", padx=(8, 0))

        self.update_language_buttons()

    def _build_subtitle(self):
        wrap = tk.Frame(self, bg=BG)
        wrap.pack(fill="x", padx=40, pady=(16, 0))

        card = ctk.CTkFrame(
            wrap,
            fg_color=WHITE,
            corner_radius=12,
            border_width=1,
            border_color=BORDER
        )
        card.pack(fill="x")

        self._subtitle_label = tk.Label(
            card,
            text="",
            fg="#5a6c7d",
            bg=WHITE,
            font=("Helvetica", 12),
            pady=10
        )
        self._subtitle_label.pack()

    def _build_scroll_area(self):
        container = tk.Frame(self, bg=BG)
        container.pack(fill="both", expand=True, padx=40, pady=20)

        self._canvas = tk.Canvas(container, bg=BG, highlightthickness=0)
        self._canvas.pack(side="left", fill="both", expand=True)

        vsb = tk.Scrollbar(container, orient="vertical", command=self._canvas.yview)
        vsb.pack(side="right", fill="y")
        self._canvas.configure(yscrollcommand=vsb.set)

        self._body = tk.Frame(self._canvas, bg=BG)
        self._win = self._canvas.create_window((0, 0), window=self._body, anchor="nw")

        self._body.bind(
            "<Configure>",
            lambda e: self._canvas.configure(scrollregion=self._canvas.bbox("all"))
        )
        self._canvas.bind(
            "<Configure>",
            lambda e: self._canvas.itemconfig(self._win, width=e.width)
        )
        self._scroll_handler = self._on_mousewheel

    def _on_mousewheel(self, event):
        try:
            if self._canvas and self._canvas.winfo_exists():
                self._canvas.yview_scroll(scroll_delta(event), "units")
        except Exception:
            pass

    def _bind_scroll(self):
        if self._canvas and self._canvas.winfo_exists():
            bind_mousewheel_all(self._canvas, self._scroll_handler)

    def _unbind_scroll(self):
        try:
            if self._canvas and self._canvas.winfo_exists():
                unbind_mousewheel_all(self._canvas)
        except Exception:
            pass

    def on_show(self):
        self._bind_scroll()
        self._welcome.config(text=self.controller.get_current_user())
        self._title_label.config(text=self._report_title())
        self._back_button.configure(text=self._t("back", default="← Back"))
        self.update_language_buttons()

        district = self.controller.get_current_user_district()
        if district:
            if self.days == 0:
                self._subtitle_label.config(
                    text=self._t("all_time_subtitle", default="All available historical sensor data for bars in {district}")
                        .format(district=district)
                )
            else:
                self._subtitle_label.config(
                    text=self._t("weekly_subtitle", default="Sensor data from the last {days} days for bars in {district}")
                        .format(days=self.days, district=district)
                )
        else:
            self._subtitle_label.config(text=self._t("historical_data", default="Historical sensor data"))

        self._render()

    def on_hide(self):
        self._unbind_scroll()

    def set_language(self, lang: str) -> None:
        self.on_show()

    def update_language_buttons(self) -> None:
        current = getattr(self.controller, "lang", "en")
        for code, btn in self.language_buttons.items():
            if code == current:
                btn.configure(fg_color=BLUE_DARK, text_color=WHITE)
            else:
                btn.configure(fg_color="#d1d5db", text_color="#1f2937")

    def _render(self):
        for w in self._body.winfo_children():
            w.destroy()

        district = self.controller.get_current_user_district()

        summary   = self.controller.report_get_summary(self.days, district)
        bar_stats = self.controller.report_get_bar_stats(self.days, district)
        hourly    = self.controller.report_get_hourly_trend(self.days, district)
        dist_stats = self.controller.report_get_district_stats(self.days, district)

        self._section_summary(summary)
        self._section_chart(hourly)
        self._section_districts(dist_stats)
        self._section_bars(bar_stats)

        tk.Frame(self._body, bg=BG, height=20).pack()

    def _section_summary(self, s):
        row = tk.Frame(self._body, bg=BG)
        row.pack(fill="x", pady=(0, 16))

        cards = [
            ("🏢", self._t("total_bars", default="Total Bars"), str(s["total_bars"]), TEXT_DARK),
            ("📡", self._t("total_readings", default="Total Readings"), str(s["total_readings"]), BLUE),
            ("👥", self._t("avg_occupancy", default="Avg Occupancy"), f"{s['avg_occupancy_pct']}%", BLUE_DARK),
            ("🌿", self._t("peak_aqi", default="Peak AQI"), f"{s['peak_aqi']} — {s['peak_aqi_label']}", s.get("peak_aqi_color", "#a0aec0")),
            ("⏰", self._t("peak_hour", default="Peak Hour"), s["peak_hour"], "#7c3aed"),
            ("🔥", self._t("busiest_bar", default="Busiest Bar"), s["busiest_bar"], "#c05621"),
        ]

        for icon, label, value, color in cards:
            card = ctk.CTkFrame(
                row,
                fg_color=WHITE,
                corner_radius=14,
                border_width=1,
                border_color=BORDER
            )
            card.pack(side="left", expand=True, fill="x", padx=(0, 10))

            tk.Label(card, text=icon,  font=("Helvetica", 20),           bg=WHITE).pack(pady=(14, 2))
            tk.Label(card, text=value, font=("Helvetica", 18, "bold"),   fg=color, bg=WHITE, wraplength=130).pack()
            tk.Label(card, text=label, font=("Helvetica", 10),           fg=TEXT_MUTED, bg=WHITE).pack(pady=(0, 14))

    def _section_chart(self, hourly):
        card = ctk.CTkFrame(
            self._body,
            fg_color=WHITE,
            corner_radius=14,
            border_width=1,
            border_color=BORDER
        )
        card.pack(fill="x", pady=(0, 16))

        tk.Label(
            card,
            text=self._t("avg_occupancy_by_hour", default="⏱  Average Occupancy by Hour  (18:00 – 03:00, bar hours only)"),
            font=("Helvetica", 13, "bold"),
            fg=TEXT_DARK,
            bg=WHITE
        ).pack(anchor="w", padx=20, pady=(16, 2))

        tk.Label(
            card,
            text=self._t("night_time_note", default="Night-time readings only — daytime (04:00–17:59) excluded to reflect actual bar hours"),
            font=("Helvetica", 10),
            fg=TEXT_MUTED,
            bg=WHITE
        ).pack(anchor="w", padx=20, pady=(0, 10))

        chart_h = 150
        cv = tk.Canvas(card, bg=WHITE, height=chart_h + 36, highlightthickness=0)
        cv.pack(fill="x", padx=20, pady=(0, 16))
        cv.bind("<Configure>", lambda e, h=hourly, ch=chart_h: self._draw_chart(e.widget, h, ch))

    def _draw_chart(self, cv, hourly, chart_h):
        cv.delete("all")
        w = cv.winfo_width()
        if w < 50:
            return

        n = len(hourly)  # 10 night-hour bars
        pad_l = 8
        pad_r = 8
        bar_w = max(8, (w - pad_l - pad_r) // max(n, 1) - 4)

        for i, pt in enumerate(hourly):
            pct = pt["avg_pct"]
            bh  = int(pct / 100 * chart_h)

            x0 = pad_l + i * (bar_w + 4)
            x1 = x0 + bar_w
            y0 = chart_h - bh
            y1 = chart_h

            if pct == 0:       color = "#e2e8f0"
            elif pct <= 20:    color = "#10b981"
            elif pct <= 40:    color = "#34d399"
            elif pct <= 60:    color = "#fbbf24"
            elif pct <= 80:    color = "#fb923c"
            else:              color = "#ef4444"

            cv.create_rectangle(x0, y0, x1, y1, fill=color, outline="")

            # label every bar — only 10 of them now
            hour_str = f"{pt['hour']:02d}h"
            cv.create_text(
                (x0 + x1) // 2,
                chart_h + 14,
                text=hour_str,
                font=("Helvetica", 8),
                fill=TEXT_LIGHT
            )

    def _section_districts(self, dist_stats):
        card = ctk.CTkFrame(
            self._body,
            fg_color=WHITE,
            corner_radius=14,
            border_width=1,
            border_color=BORDER
        )
        card.pack(fill="x", pady=(0, 16))

        tk.Label(
            card,
            text=self._t("district_overview", default="🗺  District Overview"),
            font=("Helvetica", 13, "bold"),
            fg=TEXT_DARK,
            bg=WHITE
        ).pack(anchor="w", padx=20, pady=(16, 4))

        tk.Label(
            card,
            text=self._t("district_note", default="Bar filled to Peak occupancy — the busiest individual bar, not the district average."),
            font=("Helvetica", 10),
            fg=TEXT_MUTED,
            bg=WHITE
        ).pack(anchor="w", padx=20, pady=(0, 10))

        for ds in dist_stats:
            row = tk.Frame(card, bg=WHITE)
            row.pack(fill="x", padx=20, pady=(0, 10))

            # District name + counts
            info_row = tk.Frame(row, bg=WHITE)
            info_row.pack(fill="x")

            tk.Label(
                info_row,
                text=ds["district"],
                font=("Helvetica", 11, "bold"),
                fg=TEXT_DARK,
                bg=WHITE,
                width=18,
                anchor="w"
            ).pack(side="left")

            tk.Label(
                info_row,
                text=f"🏢 {ds['bar_count']} {self._t('bars', default='bars')}",
                font=("Helvetica", 10),
                fg=TEXT_LIGHT,
                bg=WHITE,
                width=12,
                anchor="w"
            ).pack(side="left")

            tk.Label(
                info_row,
                text=f"📡 {ds['total_readings']} {self._t('readings', default='readings')}",
                font=("Helvetica", 10),
                fg=TEXT_LIGHT,
                bg=WHITE,
                width=18,
                anchor="w"
            ).pack(side="left")

            # Peak bar score label (right-aligned)
            peak_pct = ds.get("peak_occupancy_pct", ds.get("avg_occupancy_pct", 0))
            peak_bar = ds.get("peak_bar_name", "")
            avg_pct  = ds.get("avg_occupancy_pct", 0)

            pct_label = tk.Label(
                info_row,
                text=self._t('peak_label', default='Peak') + f" {peak_pct}%  ({self._t('avg_label', default='avg')} {avg_pct}%)",
                font=("Helvetica", 10),
                fg=TEXT_MID,
                bg=WHITE
            )
            pct_label.pack(side="right")

            # Progress bar filled to PEAK — drawn on a Canvas so the coloured
            # fill rectangle has real pixel dimensions on first render and
            # redraws correctly on resize without stacking child frames.
            if peak_pct <= 20:
                fc = "#10b981"
            elif peak_pct <= 40:
                fc = "#34d399"
            elif peak_pct <= 60:
                fc = "#fbbf24"
            elif peak_pct <= 80:
                fc = "#fb923c"
            else:
                fc = "#ef4444"

            cv = tk.Canvas(row, bg="#e2e8f0", height=12,
                           highlightthickness=0, bd=0)
            cv.pack(fill="x", pady=(4, 2))

            def _draw_bar(event, pct=peak_pct, color=fc, canvas=cv):
                canvas.delete("fill")
                if pct > 0:
                    fill_w = max(1, int(pct / 100 * event.width))
                    canvas.create_rectangle(
                        0, 0, fill_w, event.height,
                        fill=color, outline="", tags="fill"
                    )

            cv.bind("<Configure>", _draw_bar)

            # Name of the bar that drove the peak
            if peak_bar:
                tk.Label(
                    row,
                    text=self._t("driven_by", default="↑ driven by {bar}").format(bar=peak_bar),
                    font=("Helvetica", 9, "italic"),
                    fg=TEXT_MUTED,
                    bg=WHITE
                ).pack(anchor="w")

        tk.Frame(card, bg=WHITE, height=8).pack()

    def _section_bars(self, bar_stats):
        tk.Label(
            self._body,
            text=self._t("bar_breakdown", default="🍺  Bar-by-Bar Breakdown"),
            font=("Helvetica", 13, "bold"),
            fg=TEXT_DARK,
            bg=BG
        ).pack(anchor="w", pady=(0, 8))

        grid = tk.Frame(self._body, bg=BG)
        grid.pack(fill="x")
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)

        if not bar_stats:
            tk.Label(
                grid,
                text=self._t("no_report_data", default="No report data available for this district."),
                font=("Helvetica", 11),
                fg=TEXT_LIGHT,
                bg=BG
            ).grid(row=0, column=0, sticky="w")
            return

        for i, bs in enumerate(bar_stats):
            self._bar_card(grid, bs, row=i // 2, col=i % 2)

    #  Bar card — summary metrics + hover/click interactions
    #  Combines BOTH branches:
    #  - cc-report-logic → visible historical metrics directly on card
    #  - Development-Semester-2 → tooltip + popup interactions

    def _bar_card(self, parent, bs, row, col):
        occ_pct = bs["avg_occupancy_pct"]
        peak_aqi = bs.get("peak_aqi", 0)
        peak_aqi_label = bs.get("peak_aqi_label", "N/A")
        peak_aqi_color = bs.get("peak_aqi_color", TEXT_MUTED)
        peak_occ = bs["peak_occupancy"]

        # occupancy color for metric bar
        occ_color = (
            "#10b981" if occ_pct <= 20 else
            "#34d399" if occ_pct <= 40 else
            "#fbbf24" if occ_pct <= 60 else
            "#fb923c" if occ_pct <= 80 else
            "#ef4444"
        )

        card = ctk.CTkFrame(
            parent,
            fg_color=WHITE,
            corner_radius=14,
            border_width=1,
            border_color=BORDER
        )
        card.grid(
            row=row,
            column=col,
            padx=(0, 10) if col == 0 else 0,
            pady=(0, 10),
            sticky="nsew"
        )

        # Name-only header
        hdr = tk.Frame(card, bg=WHITE)
        hdr.pack(fill="x", padx=16, pady=(14, 10))

        tk.Label(
            hdr,
            text=bs["bar_name"],
            font=("Helvetica", 13, "bold"),
            fg=TEXT_DARK,
            bg=WHITE
        ).pack(side="left")

        # Historical badge — always says "Peak: X", never "Live"
        badge_text = (
            f"{self._t('peak_label', default='Peak')}: {self._t(f'peak_{peak_occ}', default=peak_occ.title())}"
            if peak_occ != "N/A"
            else self._t('no_data', default='No Data')
        )

        tk.Label(
            hdr,
            text=badge_text,
            font=("Helvetica", 9),
            fg=WHITE,
            bg=_occ_color(peak_occ),
            padx=7,
            pady=2
        ).pack(side="right")

        cap_text = f"{self._t('capacity', default='Capacity')}: {bs.get('capacity', '?')}"

        tk.Label(
            card,
            text=f"{bs['district']}  ·  {bs['total_readings']} {self._t('readings', default='readings')}  ·  {cap_text}",
            font=("Helvetica", 10),
            fg=TEXT_MUTED,
            bg=WHITE
        ).pack(anchor="w", padx=16)

        tk.Frame(card, bg=WHITE, height=6).pack()

        # =========================
        # Visible historical metrics
        # =========================

        self._metric_row(
            card,
            self._t('hist_avg_occupancy', default='👥  Hist. Avg Occupancy'),
            f"{occ_pct}%  ({self._occ_label_t(occ_pct)})",
            occ_pct / 100,
            occ_color
        )

        # Peak AQI — worst historical reading
        aq_fill = min(peak_aqi, 300) / 300 if peak_aqi else 0
        aq_text = f"{peak_aqi} AQI — {peak_aqi_label}" if peak_aqi else self._t('no_data', default='No data')

        self._metric_row(
            card,
            self._t('peak_air_quality', default='🌿  Peak Air Quality'),
            aq_text,
            aq_fill,
            peak_aqi_color
        )

        # =========================
        # Hover + click interactions
        # =========================

        self._bind_card_interactions(card, bs)


    def _bind_card_interactions(self, card: tk.Frame, bs: dict):
        tooltip_win = None

        def show_tooltip(event):
            nonlocal tooltip_win

            if tooltip_win:
                return

            occ_pct = bs["avg_occupancy_pct"]
            aq_val = bs.get("peak_aqi", 0)
            peak_occ = bs["peak_occupancy"]

            if aq_val and aq_val <= 50:
                aq_text = f"{aq_val} AQI  ({self._t('aq_good', default='Good')})"
            elif aq_val and aq_val <= 100:
                aq_text = f"{aq_val} AQI  ({self._t('aq_moderate', default='Moderate')})"
            elif aq_val:
                aq_text = f"{aq_val} AQI  ({self._t('aq_poor', default='Poor')})"
            else:
                aq_text = self._t('no_data', default='No data')

            tooltip_win = tk.Toplevel(card)
            tooltip_win.wm_overrideredirect(True)
            tooltip_win.configure(bg="#1e293b")
            tooltip_win.attributes("-topmost", True)

            x = event.widget.winfo_rootx() + 20
            y = event.widget.winfo_rooty() + 20
            tooltip_win.geometry(f"+{x}+{y}")

            tk.Label(
                tooltip_win,
                text=bs["bar_name"],
                font=("Helvetica", 11, "bold"),
                fg="white",
                bg="#1e293b",
                padx=12,
                pady=8
            ).pack(anchor="w")

            tk.Frame(tooltip_win, bg="#334155", height=1).pack(fill="x", padx=8)

            lines = [
                (self._t('tooltip_district', default='📍 District'), bs["district"]),
                (self._t('tooltip_readings', default='📡 Readings'), str(bs["total_readings"])),
                (self._t('tooltip_avg_occ', default='👥 Avg Occ.'), f"{occ_pct}% ({self._occ_label_t(occ_pct)})"),
                (self._t('tooltip_air_quality', default='🌿 Air Quality'), aq_text),
                (self._t('tooltip_peak', default='🔥 Peak'), self._t(f'peak_{peak_occ}', default=(peak_occ.title() if peak_occ != "N/A" else self._t('no_data', default='No Data')))),
            ]

            for label, val in lines:
                row_f = tk.Frame(tooltip_win, bg="#1e293b")
                row_f.pack(fill="x", padx=12, pady=2)

                tk.Label(
                    row_f,
                    text=label,
                    font=("Helvetica", 9),
                    fg="#94a3b8",
                    bg="#1e293b",
                    width=13,
                    anchor="w"
                ).pack(side="left")

                tk.Label(
                    row_f,
                    text=val,
                    font=("Helvetica", 9, "bold"),
                    fg="white",
                    bg="#1e293b"
                ).pack(side="left")

            tk.Frame(tooltip_win, bg="#1e293b", height=6).pack()

        def hide_tooltip(event):
            nonlocal tooltip_win

            if tooltip_win:
                tooltip_win.destroy()
                tooltip_win = None

        def on_click(event):
            hide_tooltip(event)
            self._open_bar_detail_popup(bs)

        for widget in [card, *card.winfo_children()]:
            widget.bind("<Enter>", show_tooltip)
            widget.bind("<Leave>", hide_tooltip)
            widget.bind("<Button-1>", on_click)


    def _open_bar_detail_popup(self, bs: dict):
        occ_pct = bs["avg_occupancy_pct"]
        aq_val = bs.get("peak_aqi", 0)
        peak_occ = bs["peak_occupancy"]

        popup = tk.Toplevel(self)
        popup.title(bs["bar_name"])
        popup.geometry("460x420")
        popup.resizable(False, False)
        popup.configure(bg=WHITE)
        popup.grab_set()

        # Header strip
        hdr = tk.Frame(popup, bg=BLUE, height=70)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        tk.Label(
            hdr,
            text=bs["bar_name"],
            font=("Helvetica", 17, "bold"),
            fg=WHITE,
            bg=BLUE
        ).pack(side="left", padx=24, pady=18)

        tk.Label(
            hdr,
            text=self._t(f'peak_{peak_occ}', default=(peak_occ.title() if peak_occ != "N/A" else self._t('no_data', default='No Data'))),
            font=("Helvetica", 10),
            fg=WHITE,
            bg=_occ_color(peak_occ),
            padx=10,
            pady=4
        ).pack(side="right", padx=20, pady=20)

        # Body
        body = tk.Frame(popup, bg=WHITE)
        body.pack(fill="both", expand=True, padx=28, pady=20)

        if aq_val and aq_val <= 50:
            aq_text = f"{aq_val} AQI  ({self._t('aq_good', default='Good')})"
            aq_color = "#38a169"
        elif aq_val and aq_val <= 100:
            aq_text = f"{aq_val} AQI  ({self._t('aq_moderate', default='Moderate')})"
            aq_color = "#d69e2e"
        elif aq_val:
            aq_text = f"{aq_val} AQI  ({self._t('aq_poor', default='Poor')})"
            aq_color = "#e53e3e"
        else:
            aq_text = self._t('no_data', default='No data')
            aq_color = TEXT_MUTED

        occ_fill_color = (
            BLUE if occ_pct <= 60 else
            "#fb923c" if occ_pct <= 80 else
            "#ef4444"
        )

        fields = [
            (self._t('tooltip_district', default='🗺️  District'), bs["district"], None, None),
            (self._t('tooltip_readings', default='📡  Total Readings'), str(bs["total_readings"]), None, None),
            (self._t('tooltip_avg_occ', default='👥  Avg Occupancy'), f"{occ_pct}%  ({self._occ_label_t(occ_pct)})", occ_pct / 100, occ_fill_color),
            (self._t('peak_air_quality', default='🌿  Peak Air Quality'), aq_text, min(aq_val or 0, 200) / 200, aq_color),
            (self._t('tooltip_peak', default='🔥  Peak Occupancy'), self._t(f'peak_{peak_occ}', default=(peak_occ.title() if peak_occ != "N/A" else self._t('no_data', default='No Data'))), None, None),
        ]

        for label_text, value_text, fill_ratio, fill_color in fields:
            lbl_row = tk.Frame(body, bg=WHITE)
            lbl_row.pack(fill="x", pady=(6, 0))

            tk.Label(
                lbl_row,
                text=label_text,
                font=("Helvetica", 11, "bold"),
                fg=TEXT_MID,
                bg=WHITE,
                anchor="w",
                width=18
            ).pack(side="left")

            tk.Label(
                lbl_row,
                text=value_text,
                font=("Helvetica", 11),
                fg=TEXT_DARK,
                bg=WHITE
            ).pack(side="left", padx=(6, 0))

            if fill_ratio is not None:
                bar_bg = tk.Frame(body, bg="#e2e8f0", height=6)
                bar_bg.pack(fill="x", pady=(3, 0))
                bar_bg.pack_propagate(False)

                tk.Frame(bar_bg, bg=fill_color, height=6).place(
                    relwidth=min(fill_ratio, 1.0),
                    relheight=1
                )

        # Close button
        ctk.CTkButton(
            popup,
            text=self._t('close', default='Close'),
            fg_color="#e2e8f0",
            hover_color="#cbd5e0",
            text_color=TEXT_DARK,
            corner_radius=8,
            height=38,
            font=("Helvetica", 12),
            command=popup.destroy
        ).pack(fill="x", padx=28, pady=(0, 20))

    #  Shared metric row helper 
    @staticmethod
    def _metric_row(parent, title, value_text, fill_ratio, fill_color):
        row = tk.Frame(parent, bg=WHITE)
        row.pack(fill="x", padx=16, pady=(0, 2))

        tk.Label(row, text=title,      font=("Helvetica", 10, "bold"), fg=TEXT_DARK,  bg=WHITE).pack(side="left")
        tk.Label(row, text=value_text, font=("Helvetica", 10),         fg=TEXT_MUTED, bg=WHITE).pack(side="right")

        bar_bg = tk.Frame(parent, bg="#e2e8f0", height=6)
        bar_bg.pack(fill="x", padx=16, pady=(2, 6))
        bar_bg.pack_propagate(False)

        if fill_ratio > 0:
            tk.Frame(bar_bg, bg=fill_color, height=6).place(
                relwidth=min(fill_ratio, 1.0), relheight=1
            )
