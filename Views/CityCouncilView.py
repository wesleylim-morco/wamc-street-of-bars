import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
import json
import csv
import os
import customtkinter as ctk
from PIL import Image, ImageOps
from Views.BaseView import BaseView

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


#Thresholds (mirrors the Sem 2 dashboard)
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
        self.active_incident_filter = "all"
        self._bars_cache: list[dict] = []
        self._image_refs: list[ctk.CTkImage] = []

        # Report buttons live in the header and only need to be added once.
        self._add_report_buttons()

    # --------------------------------------------------
    # Lifecycle: body rebuilds on every show (fresh data)
    # --------------------------------------------------
    def on_show(self):
        super().on_show()
        self._build_body()
        self._bind_mousewheel()

    def on_hide(self):
        self._unbind_mousewheel()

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
            text="📈 Historical Data",
            fg_color="#1e88e5",
            hover_color="#1669c1",
            text_color="white",
            corner_radius=12,
            height=36,
            font=("Helvetica", 12),
            command=lambda: self.controller.open_history(),
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            holder,
            text="📝 Incidents",
            fg_color="#7c3aed",
            hover_color="#6d28d9",
            text_color="white",
            corner_radius=12,
            height=36,
            font=("Helvetica", 12),
            command=self._open_incidents_popup,
        ).pack(side="left", padx=(0, 8))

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

        for i in range(4):
            stats_row.columnconfigure(i, weight=1)

        self._stat_labels: dict[str, tk.Label] = {}

        for i, (key, color, title) in enumerate([
            ("total", "#4a5568", "Total Bars"),
            ("alerts", "#ef4444", "Alerts"),
            ("warnings", "#fbbf24", "Warnings"),
            ("incidents", "#7c3aed", "Incidents"),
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

    def _on_mousewheel(self, e):
        if hasattr(self, "canvas") and self.canvas.winfo_exists():
            if getattr(e, "num", None) == 4:
                delta = -1
            elif getattr(e, "num", None) == 5:
                delta = 1
            else:
                delta = int(-1 * (e.delta / 120))
            self.canvas.yview_scroll(delta, "units")

    def _bind_mousewheel(self):
        self.bind_all("<MouseWheel>", self._on_mousewheel)
        self.bind_all("<Button-4>", self._on_mousewheel)
        self.bind_all("<Button-5>", self._on_mousewheel)

    def _unbind_mousewheel(self):
        self.unbind_all("<MouseWheel>")
        self.unbind_all("<Button-4>")
        self.unbind_all("<Button-5>")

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
        open_incidents = sum(
            1
            for item in self.controller.get_incidents()
            if (item.get("status") or "").strip().lower() != "resolved"
        )
        self._stat_labels["total"].config(text=str(len(self._bars_cache)))
        self._stat_labels["alerts"].config(text=str(alerts))
        self._stat_labels["warnings"].config(text=str(warnings))
        self._stat_labels["incidents"].config(text=str(open_incidents))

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

        if status in ("alert", "warning"):
            ctk.CTkButton(
                card,
                text="Open Incident",
                fg_color="#7c3aed",
                hover_color="#6d28d9",
                text_color="white",
                corner_radius=8,
                height=34,
                font=("Helvetica", 11),
                command=lambda selected=bar: self._open_create_incident(selected),
            ).pack(fill="x", padx=20, pady=(0, 16))

    def _incident_defaults(self, bar: dict) -> tuple[str, str]:
        pct = bar.get("occupancy_pct") or 0
        aqi = bar.get("aqi") or 0

        if pct >= 80:
            severity = "High" if pct >= 100 else "Medium"
            return "Overcrowding", severity
        if aqi > 100:
            severity = "High" if aqi > 150 else "Medium"
            return "Air Quality", severity
        return "General", "Low"

    def _open_create_incident(self, bar: dict):
        incident_type, severity = self._incident_defaults(bar)
        note = simpledialog.askstring(
            "Open Incident",
            (
                f"Create a {severity.lower()} {incident_type.lower()} incident for "
                f"{bar.get('name', 'this venue')}?\n\n"
                "Optional note:"
            ),
            parent=self,
        )
        if note is None:
            return

        result = self.controller.create_incident_for_bar(
            bar,
            incident_type,
            severity,
            note,
        )
        if result.get("ok"):
            messagebox.showinfo("Incident Created", result.get("message", "Incident created."))
        elif result.get("duplicate"):
            messagebox.showwarning("Incident Already Open", result.get("message", "Incident already exists."))
        else:
            messagebox.showerror("Incident Error", result.get("message", "Could not create incident."))

        self._refresh_stats()

    def _open_incidents_popup(self):
        win = tk.Toplevel(self)
        win.title("Incidents")
        win.configure(bg="#f0f4f8")
        win.geometry("720x560")
        win.minsize(620, 420)
        win.transient(self.winfo_toplevel())

        head = tk.Frame(win, bg="#f0f4f8")
        head.pack(fill="x", padx=22, pady=(18, 8))

        tk.Label(
            head,
            text="Incident Workflow",
            fg="#2d3748",
            bg="#f0f4f8",
            font=("Helvetica", 18, "bold"),
        ).pack(side="left")

        ctk.CTkButton(
            head,
            text="Close",
            fg_color="#4da6ff",
            hover_color="#3d96ef",
            text_color="white",
            corner_radius=8,
            height=34,
            width=90,
            command=win.destroy,
        ).pack(side="right")

        tk.Label(
            win,
            text="Filter incidents by current status, then open details to review notes and evidence.",
            fg="#718096",
            bg="#f0f4f8",
            font=("Helvetica", 10),
        ).pack(anchor="w", padx=22, pady=(0, 8))

        self._build_incident_filter_tabs(win)

        wrap = tk.Frame(win, bg="#f0f4f8")
        wrap.pack(fill="both", expand=True, padx=22, pady=(0, 18))

        canvas = tk.Canvas(wrap, bg="#f0f4f8", highlightthickness=0)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar = tk.Scrollbar(wrap, orient="vertical", command=canvas.yview)
        scrollbar.pack(side="right", fill="y")
        canvas.configure(yscrollcommand=scrollbar.set)

        body = tk.Frame(canvas, bg="#f0f4f8")
        window = canvas.create_window((0, 0), window=body, anchor="nw")
        body.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(window, width=e.width))
        canvas.bind("<MouseWheel>", lambda e: canvas.yview_scroll(int(-1 * (e.delta / 120)), "units"))
        body.bind("<MouseWheel>", lambda e: canvas.yview_scroll(int(-1 * (e.delta / 120)), "units"))
        canvas.bind("<Button-4>", lambda e: canvas.yview_scroll(-1, "units"))
        canvas.bind("<Button-5>", lambda e: canvas.yview_scroll(1, "units"))
        body.bind("<Button-4>", lambda e: canvas.yview_scroll(-1, "units"))
        body.bind("<Button-5>", lambda e: canvas.yview_scroll(1, "units"))

        self._incident_popup_canvas = canvas
        self._incident_rows_parent = body
        self._render_incident_rows(body)
        self._bind_incident_popup_scroll(body)

    def _incident_popup_scroll(self, event):
        canvas = getattr(self, "_incident_popup_canvas", None)
        if canvas is None or not canvas.winfo_exists():
            return
        if getattr(event, "num", None) == 4:
            canvas.yview_scroll(-1, "units")
        elif getattr(event, "num", None) == 5:
            canvas.yview_scroll(1, "units")
        else:
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _bind_incident_popup_scroll(self, widget):
        widget.bind("<MouseWheel>", self._incident_popup_scroll, add="+")
        widget.bind("<Button-4>", self._incident_popup_scroll, add="+")
        widget.bind("<Button-5>", self._incident_popup_scroll, add="+")
        for child in widget.winfo_children():
            self._bind_incident_popup_scroll(child)

    def _build_incident_filter_tabs(self, parent):
        tab_row = tk.Frame(parent, bg="#f0f4f8")
        tab_row.pack(fill="x", padx=22, pady=(0, 10))

        self._incident_tab_btns: dict[str, ctk.CTkButton] = {}
        for key, label in [
            ("all", "All"),
            ("open", "Open"),
            ("in progress", "In Progress"),
            ("resolved", "Resolved"),
        ]:
            active = key == self.active_incident_filter
            btn = ctk.CTkButton(
                tab_row,
                text=label,
                fg_color="#4da6ff" if active else "#f0f4f8",
                text_color="white" if active else "#718096",
                hover_color="#3d96ef",
                corner_radius=20,
                height=32,
                width=115,
                border_width=1,
                border_color="#4da6ff" if active else "#cbd5e0",
                font=("Helvetica", 11),
                command=lambda selected=key: self._on_incident_filter_click(selected),
            )
            btn.pack(side="left", padx=(0, 8))
            self._incident_tab_btns[key] = btn

        self._refresh_incident_tab_labels()

    def _on_incident_filter_click(self, selected: str):
        self.active_incident_filter = selected
        for key, btn in self._incident_tab_btns.items():
            active = key == selected
            btn.configure(
                fg_color="#4da6ff" if active else "#f0f4f8",
                text_color="white" if active else "#718096",
                border_color="#4da6ff" if active else "#cbd5e0",
            )
        self._refresh_incidents_popup()

    def _refresh_incident_tab_labels(self):
        buttons = getattr(self, "_incident_tab_btns", None)
        if not buttons:
            return

        incidents = self.controller.get_incidents()
        counts = {
            "all": len(incidents),
            "open": 0,
            "in progress": 0,
            "resolved": 0,
        }
        for incident in incidents:
            status = (incident.get("status") or "").strip().lower()
            if status in counts:
                counts[status] += 1

        labels = {
            "all": "All",
            "open": "Open",
            "in progress": "In Progress",
            "resolved": "Resolved",
        }
        for key, btn in buttons.items():
            btn.configure(text=f"{labels[key]} ({counts[key]})")

    def _refresh_incidents_popup(self):
        parent = getattr(self, "_incident_rows_parent", None)
        if parent is None or not parent.winfo_exists():
            return

        for widget in parent.winfo_children():
            widget.destroy()
        self._refresh_incident_tab_labels()
        self._render_incident_rows(parent)
        self._bind_incident_popup_scroll(parent)

    def _render_incident_rows(self, parent):
        incidents = self.controller.get_incidents()
        incidents.sort(key=lambda item: item.get("created_at", ""), reverse=True)
        if self.active_incident_filter != "all":
            incidents = [
                incident for incident in incidents
                if (incident.get("status") or "").strip().lower() == self.active_incident_filter
            ]

        if not incidents:
            label = self.active_incident_filter.title() if self.active_incident_filter != "all" else ""
            message = f"No {label.lower()} incidents to display." if label else "No incidents have been created yet."
            tk.Label(
                parent,
                text=message,
                fg="#718096",
                bg="#f0f4f8",
                font=("Helvetica", 11),
            ).pack(anchor="w", pady=(16, 0))
            return

        for incident in incidents:
            self._build_incident_row(parent, incident)

    def _build_incident_row(self, parent, incident: dict):
        card = ctk.CTkFrame(
            parent,
            fg_color="white",
            corner_radius=12,
            border_width=1,
            border_color="#e2e8f0",
        )
        card.pack(fill="x", pady=(0, 10))

        top = tk.Frame(card, bg="white")
        top.pack(fill="x", padx=16, pady=(14, 4))

        status = incident.get("status", "Open")
        status_colors = {
            "open": ("#c53030", "#fed7d7"),
            "acknowledged": ("#d69e2e", "#fef3c7"),
            "in progress": ("#2b6cb0", "#ebf8ff"),
            "resolved": ("#276749", "#c6f6d5"),
            "escalated": ("#7c2d12", "#ffedd5"),
        }
        fg, bg = status_colors.get(str(status).lower(), ("#4a5568", "#edf2f7"))

        tk.Label(
            top,
            text=f"#{incident.get('id')}  {incident.get('bar_name', 'Unknown Bar')}",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 13, "bold"),
        ).pack(side="left")

        tk.Label(
            top,
            text=status,
            fg=fg,
            bg=bg,
            font=("Helvetica", 10, "bold"),
            padx=8,
            pady=3,
        ).pack(side="right")

        detail = (
            f"{incident.get('type', 'General')} • {incident.get('severity', 'Medium')} "
            f"• {incident.get('district', '')} • Created {incident.get('created_at', '')}"
        )
        tk.Label(
            card,
            text=detail,
            fg="#718096",
            bg="white",
            font=("Helvetica", 10),
        ).pack(anchor="w", padx=16, pady=(0, 8))

        notes = incident.get("notes") if isinstance(incident.get("notes"), list) else []
        note_text = "No notes yet."
        if notes:
            latest = notes[-1]
            note_text = f"Latest note: {latest.get('text', '')}"

        tk.Label(
            card,
            text=note_text,
            fg="#4a5568",
            bg="white",
            justify="left",
            wraplength=610,
            font=("Helvetica", 10),
        ).pack(anchor="w", padx=16, pady=(0, 10))

        actions = tk.Frame(card, bg="white")
        actions.pack(fill="x", padx=16, pady=(0, 14))

        ctk.CTkButton(
            actions,
            text="View Details",
            fg_color="#7c3aed",
            hover_color="#6d28d9",
            text_color="white",
            corner_radius=8,
            height=32,
            width=105,
            command=lambda item=incident: self._open_incident_detail(item),
        ).pack(side="left")

        ctk.CTkButton(
            actions,
            text="Add Note",
            fg_color="#4da6ff",
            hover_color="#3d96ef",
            text_color="white",
            corner_radius=8,
            height=32,
            width=100,
            command=lambda item=incident: self._add_incident_note(item),
        ).pack(side="left", padx=(8, 0))

        if str(status).lower() != "resolved":
            ctk.CTkButton(
                actions,
                text="Mark Resolved",
                fg_color="#22c55e",
                hover_color="#16a34a",
                text_color="white",
                corner_radius=8,
                height=32,
                width=120,
                command=lambda item=incident: self._mark_incident_resolved(item),
            ).pack(side="left", padx=(8, 0))

    def _open_incident_detail(self, incident: dict):
        win = tk.Toplevel(self)
        win.title(f"Incident #{incident.get('id')}")
        win.configure(bg="#f0f4f8")
        win.geometry("760x640")
        win.minsize(620, 460)
        win.transient(self.winfo_toplevel())

        header = tk.Frame(win, bg="#f0f4f8")
        header.pack(fill="x", padx=24, pady=(20, 10))

        tk.Label(
            header,
            text=f"Incident #{incident.get('id')} - {incident.get('bar_name', 'Unknown Bar')}",
            fg="#2d3748",
            bg="#f0f4f8",
            font=("Helvetica", 18, "bold"),
        ).pack(side="left")

        ctk.CTkButton(
            header,
            text="Close",
            fg_color="#4da6ff",
            hover_color="#3d96ef",
            text_color="white",
            corner_radius=8,
            height=34,
            width=90,
            command=win.destroy,
        ).pack(side="right")

        body_wrap = tk.Frame(win, bg="#f0f4f8")
        body_wrap.pack(fill="both", expand=True, padx=24, pady=(0, 18))

        canvas = tk.Canvas(body_wrap, bg="#f0f4f8", highlightthickness=0)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar = tk.Scrollbar(body_wrap, orient="vertical", command=canvas.yview)
        scrollbar.pack(side="right", fill="y")
        canvas.configure(yscrollcommand=scrollbar.set)

        body = tk.Frame(canvas, bg="#f0f4f8")
        window = canvas.create_window((0, 0), window=body, anchor="nw")
        body.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(window, width=e.width))

        self._detail_summary(body, incident)
        self._detail_timeline(body, incident)
        self._detail_notes(body, incident)
        self._detail_captures(body, incident)

        footer = tk.Frame(body, bg="#f0f4f8")
        footer.pack(fill="x", pady=(4, 0))

        ctk.CTkButton(
            footer,
            text="Add Council Note",
            fg_color="#4da6ff",
            hover_color="#3d96ef",
            text_color="white",
            corner_radius=8,
            height=34,
            width=135,
            command=lambda: self._detail_add_note(win, incident),
        ).pack(side="left")

        if str(incident.get("status", "")).lower() != "resolved":
            ctk.CTkButton(
                footer,
                text="Resolve Incident",
                fg_color="#22c55e",
                hover_color="#16a34a",
                text_color="white",
                corner_radius=8,
                height=34,
                width=135,
                command=lambda: self._detail_resolve(win, incident),
            ).pack(side="left", padx=(8, 0))

    def _detail_card(self, parent, title: str):
        card = ctk.CTkFrame(
            parent,
            fg_color="white",
            corner_radius=12,
            border_width=1,
            border_color="#e2e8f0",
        )
        card.pack(fill="x", pady=(0, 12))
        tk.Label(
            card,
            text=title,
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 13, "bold"),
        ).pack(anchor="w", padx=16, pady=(14, 8))
        return card

    def _detail_summary(self, parent, incident: dict):
        card = self._detail_card(parent, "Summary")
        status = incident.get("status", "Open")
        status_fg, status_bg = self._incident_status_colors(status)

        rows = [
            ("Status", status),
            ("Issue", incident.get("type", "General")),
            ("Severity", incident.get("severity", "Medium")),
            ("District", incident.get("district", "")),
            ("Assigned role", incident.get("assigned_role", "City Council")),
            ("Created", incident.get("created_at", "")),
            ("Resolved", incident.get("resolved_at") or "Not resolved"),
        ]

        for label, value in rows:
            row = tk.Frame(card, bg="white")
            row.pack(fill="x", padx=16, pady=(0, 6))
            tk.Label(row, text=label, fg="#718096", bg="white",
                     font=("Helvetica", 10)).pack(side="left")
            if label == "Status":
                tk.Label(row, text=value, fg=status_fg, bg=status_bg,
                         font=("Helvetica", 10, "bold"), padx=8, pady=3).pack(side="right")
            else:
                tk.Label(row, text=str(value), fg="#2d3748", bg="white",
                         font=("Helvetica", 10, "bold")).pack(side="right")
        tk.Frame(card, bg="white", height=8).pack()

    def _detail_timeline(self, parent, incident: dict):
        card = self._detail_card(parent, "Timeline")
        items = [
            ("Created", incident.get("created_at", ""), "City Council opened the incident."),
            ("Current Status", "", incident.get("status", "Open")),
        ]
        if incident.get("resolved_at"):
            items.append(("Resolved", incident.get("resolved_at", ""), "City Council closed the incident."))

        for title, when, text in items:
            row = tk.Frame(card, bg="white")
            row.pack(fill="x", padx=16, pady=(0, 8))
            tk.Label(row, text="●", fg="#4da6ff", bg="white",
                     font=("Helvetica", 11)).pack(side="left", padx=(0, 8))
            copy = f"{title}"
            if when:
                copy += f" - {when}"
            copy += f"\n{text}"
            tk.Label(row, text=copy, fg="#4a5568", bg="white",
                     justify="left", font=("Helvetica", 10)).pack(side="left", fill="x", expand=True)
        tk.Frame(card, bg="white", height=4).pack()

    def _detail_notes(self, parent, incident: dict):
        card = self._detail_card(parent, "Notes")
        notes = incident.get("notes") if isinstance(incident.get("notes"), list) else []
        if not notes:
            tk.Label(card, text="No notes yet.", fg="#718096", bg="white",
                     font=("Helvetica", 10)).pack(anchor="w", padx=16, pady=(0, 14))
            return

        for note in notes:
            row = tk.Frame(card, bg="#f8fafc", relief="solid", borderwidth=1)
            row.pack(fill="x", padx=16, pady=(0, 8))
            tk.Label(
                row,
                text=f"{note.get('author_role', 'User')} - {note.get('created_at', '')}",
                fg="#2d3748",
                bg="#f8fafc",
                font=("Helvetica", 10, "bold"),
            ).pack(anchor="w", padx=10, pady=(8, 2))
            tk.Label(
                row,
                text=note.get("text", ""),
                fg="#4a5568",
                bg="#f8fafc",
                justify="left",
                wraplength=650,
                font=("Helvetica", 10),
            ).pack(anchor="w", padx=10, pady=(0, 8))
        tk.Frame(card, bg="white", height=4).pack()

    def _detail_captures(self, parent, incident: dict):
        card = self._detail_card(parent, "Attached Police Captures")
        capture_ids = incident.get("capture_ids") if isinstance(incident.get("capture_ids"), list) else []
        if not capture_ids:
            tk.Label(card, text="No camera captures attached.", fg="#718096", bg="white",
                     font=("Helvetica", 10)).pack(anchor="w", padx=16, pady=(0, 14))
            return

        captures = {item.get("capture_id"): item for item in self.controller.police.get_captures(0)}
        for capture_id in capture_ids:
            capture = captures.get(capture_id)
            row = tk.Frame(card, bg="white")
            row.pack(fill="x", padx=16, pady=(0, 8))

            if capture:
                details = (
                    f"{capture_id}\n"
                    f"{capture.get('camera_id', '')} - {capture.get('location', '')} - {capture.get('timestamp', '')}"
                )
                image_exists = capture.get("image_exists", False)
            else:
                details = f"{capture_id}\nCapture record not found."
                image_exists = False

            tk.Label(row, text=details, fg="#4a5568", bg="white",
                     justify="left", font=("Helvetica", 10)).pack(side="left", fill="x", expand=True)

            ctk.CTkButton(
                row,
                text="Preview",
                state="normal" if image_exists else "disabled",
                fg_color="#7c3aed" if image_exists else "#a0aec0",
                hover_color="#6d28d9" if image_exists else "#a0aec0",
                text_color="white",
                corner_radius=8,
                height=30,
                width=90,
                command=lambda item=capture: self._open_capture_preview(item),
            ).pack(side="right")
        tk.Frame(card, bg="white", height=6).pack()

    def _detail_add_note(self, detail_window, incident: dict):
        if self._add_incident_note(incident):
            detail_window.destroy()

    def _detail_resolve(self, detail_window, incident: dict):
        if self._mark_incident_resolved(incident):
            detail_window.destroy()

    def _incident_status_colors(self, status):
        status_colors = {
            "open": ("#c53030", "#fed7d7"),
            "acknowledged": ("#d69e2e", "#fef3c7"),
            "in progress": ("#2b6cb0", "#ebf8ff"),
            "resolved": ("#276749", "#c6f6d5"),
            "escalated": ("#7c2d12", "#ffedd5"),
        }
        return status_colors.get(str(status).lower(), ("#4a5568", "#edf2f7"))

    def _open_capture_preview(self, capture: dict):
        if not capture:
            return
        image = self._create_ctk_image(capture.get("image_path", ""), size=(700, 430))
        if image is None:
            messagebox.showerror("Preview Error", "Could not open the attached image.")
            return

        modal = ctk.CTkToplevel(self)
        modal.title(f"{capture.get('bar_name', 'Capture')} - Evidence")
        modal.geometry("760x560")
        modal.resizable(False, False)
        modal.configure(fg_color="white")
        modal.grab_set()

        ctk.CTkLabel(
            modal,
            text=f"{capture.get('bar_name', 'Unknown Bar')} - Attached Capture",
            text_color="#2d3748",
            font=("Helvetica", 14, "bold"),
            anchor="w",
        ).pack(fill="x", padx=20, pady=(16, 0))

        ctk.CTkLabel(
            modal,
            text=f"{capture.get('camera_id', '')} - {capture.get('location', '')} - {capture.get('timestamp', '')}",
            text_color="#718096",
            font=("Helvetica", 10),
            anchor="w",
        ).pack(fill="x", padx=20, pady=(3, 12))

        ctk.CTkLabel(
            modal,
            text="",
            image=image,
            fg_color="#131722",
            width=700,
            height=430,
        ).pack(padx=20)

        ctk.CTkButton(
            modal,
            text="Close",
            command=modal.destroy,
            fg_color="#378ADD",
            hover_color="#2b6cb0",
            text_color="white",
            corner_radius=8,
            height=32,
            width=90,
        ).pack(anchor="e", padx=20, pady=(10, 14))

    def _create_ctk_image(self, image_path, size):
        if not image_path or not os.path.isfile(image_path):
            return None

        try:
            with Image.open(image_path) as source:
                prepared = ImageOps.pad(
                    source.convert("RGB"),
                    size,
                    method=Image.Resampling.LANCZOS,
                    color="#131722",
                    centering=(0.5, 0.5),
                )

            ctk_image = ctk.CTkImage(
                light_image=prepared,
                dark_image=prepared,
                size=size,
            )
            self._image_refs.append(ctk_image)
            return ctk_image
        except OSError:
            return None

    def _add_incident_note(self, incident: dict):
        note = simpledialog.askstring(
            "Add Note",
            f"Add a City Council note for incident #{incident.get('id')}:",
            parent=self,
        )
        if note is None:
            return False

        if self.controller.add_incident_note(incident.get("id"), note):
            messagebox.showinfo("Note Added", "The note was saved.")
            self._refresh_incidents_popup()
            return True
        else:
            messagebox.showerror("Note Error", "Could not save the note.")
            return False

    def _mark_incident_resolved(self, incident: dict):
        ok = messagebox.askyesno(
            "Resolve Incident",
            f"Mark incident #{incident.get('id')} as resolved?",
        )
        if not ok:
            return False

        if self.controller.update_incident_status(incident.get("id"), "Resolved"):
            messagebox.showinfo("Incident Resolved", "The incident was marked as resolved.")
            self._refresh_stats()
            self._refresh_incidents_popup()
            return True
        else:
            messagebox.showerror("Incident Error", "Could not update the incident.")
            return False

    # --------------------------------------------------
    # Report popup: KPIs + charts + table + export
    # --------------------------------------------------
    def _open_report_popup(self, days: int, title: str):
        rep = self.controller.get_full_report(days)

        win = tk.Toplevel(self)
        win.title(title)
        win.configure(bg="#f0f4f8")
        screen_w = win.winfo_screenwidth()
        screen_h = win.winfo_screenheight()
        popup_w = min(620, max(520, screen_w - 100))
        popup_h = min(740, max(460, screen_h - 120))
        win.geometry(f"{popup_w}x{popup_h}")
        win.minsize(520, 460)
        win.resizable(True, True)
        win.transient(self.winfo_toplevel())

        # Header (fixed at top)
        head = tk.Frame(win, bg="#f0f4f8")
        head.pack(fill="x", padx=24, pady=(20, 0))
        tk.Label(head, text=title, fg="#2d3748", bg="#f0f4f8",
                 font=("Helvetica", 18, "bold")).pack(anchor="w")
        tk.Label(head, text=f"Based on {rep['reading_count']} readings from the last {days} days",
                 fg="#718096", bg="#f0f4f8", font=("Helvetica", 11)).pack(anchor="w", pady=(2, 0))

        # Footer (fixed at bottom) — packed before body so it reserves space
        footer = tk.Frame(win, bg="#f0f4f8")
        footer.pack(side="bottom", fill="x", padx=24, pady=(8, 16))
        ctk.CTkButton(footer, text="⬇  Download (JSON / CSV)", fg_color="#22c55e",
                      hover_color="#16a34a", text_color="white", corner_radius=10, height=38,
                      command=lambda: self._download_report(days)).pack(side="left")
        ctk.CTkButton(footer, text="Close", fg_color="#4da6ff", hover_color="#3d96ef",
                      text_color="white", corner_radius=10, height=38, width=100,
                      command=win.destroy).pack(side="right")

        # Scrollable body in between
        body_wrap = tk.Frame(win, bg="#f0f4f8")
        body_wrap.pack(fill="both", expand=True, padx=24, pady=(12, 0))
        canvas = tk.Canvas(body_wrap, bg="#f0f4f8", highlightthickness=0)
        canvas.pack(side="left", fill="both", expand=True)
        sb = tk.Scrollbar(body_wrap, orient="vertical", command=canvas.yview)
        sb.pack(side="right", fill="y")
        canvas.configure(yscrollcommand=sb.set)
        body = tk.Frame(canvas, bg="#f0f4f8")
        window = canvas.create_window((0, 0), window=body, anchor="nw")
        body.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(window, width=e.width))
        canvas.bind("<MouseWheel>", lambda e: canvas.yview_scroll(int(-1 * (e.delta / 120)), "units"))
        body.bind("<MouseWheel>", lambda e: canvas.yview_scroll(int(-1 * (e.delta / 120)), "units"))

        # KPIs
        kpi = tk.Frame(body, bg="#f0f4f8")
        kpi.pack(fill="x", pady=(0, 14))
        busiest = rep["busiest"]
        worst = rep["worst_air"]
        self._popup_kpi(kpi, "Busiest venue",
                        f"{busiest['name']}\n{busiest['peak_occupancy']} peak" if busiest else "—", "#4da6ff")
        self._popup_kpi(kpi, "Worst air (peak AQI)",
                        f"{worst['name']}\n{worst['peak_aqi']} AQI" if worst else "—", "#d69e2e")

        # Charts
        self._vbar_chart(body, "⏱  Average Occupancy by Hour", "Night hours 18:00–02:00",
                         rep["hourly"], "avg_occupancy_pct", _occupancy_color, 100, "%")
        self._vbar_chart(body, "🌫  Average AQI by Hour", "Night hours 18:00–02:00",
                         rep["hourly"], "avg_aqi", lambda v: _aqi_color_note(v)[0], 120, " AQI")
        self._venue_peak_chart(body, rep["per_bar"])

        # Table
        self._report_table(body, rep["per_bar"])

    def _popup_kpi(self, parent, label, value, accent):
        card = tk.Frame(parent, bg="white", relief="solid", borderwidth=1)
        card.pack(side="left", expand=True, fill="x", padx=(0, 8))
        tk.Frame(card, bg=accent, height=4).pack(fill="x")
        tk.Label(card, text=label, fg="#718096", bg="white",
                 font=("Helvetica", 10)).pack(anchor="w", padx=14, pady=(12, 2))
        tk.Label(card, text=value, fg="#2d3748", bg="white", justify="left",
                 font=("Helvetica", 12, "bold")).pack(anchor="w", padx=14, pady=(0, 12))

    # --------------------------------------------------
    # Vertical bar chart (by hour) with hover tooltips
    # --------------------------------------------------
    def _vbar_chart(self, parent, title, subtitle, points, value_key, color_fn, max_value, unit):
        card = ctk.CTkFrame(parent, fg_color="white", corner_radius=14,
                            border_width=1, border_color="#e2e8f0")
        card.pack(fill="x", pady=(0, 12))
        tk.Label(card, text=title, fg="#2d3748", bg="white",
                 font=("Helvetica", 12, "bold")).pack(anchor="w", padx=16, pady=(14, 2))
        if subtitle:
            tk.Label(card, text=subtitle, fg="#a0aec0", bg="white",
                     font=("Helvetica", 9)).pack(anchor="w", padx=16, pady=(0, 8))

        chart_h = 150
        cv = tk.Canvas(card, bg="white", height=chart_h + 28, highlightthickness=0)
        cv.pack(fill="x", padx=16, pady=(0, 14))
        cv._points = points
        cv._vk = value_key
        cv._cf = color_fn
        cv._max = max_value
        cv._unit = unit
        cv._ch = chart_h
        cv.bind("<Configure>", lambda e, c=cv: self._draw_vbar(c))
        cv.bind("<Motion>", lambda e, c=cv: self._vbar_hover(e, c))
        cv.bind("<Leave>", lambda e, c=cv: c.delete("tip"))

    def _draw_vbar(self, cv):
        cv.delete("all")
        w = cv.winfo_width()
        if w < 50:
            return
        pts, ch, maxv = cv._points, cv._ch, (cv._max or 1)
        n = len(pts)
        if n == 0:
            return
        pad = 8
        slot = (w - 2 * pad) / n
        bar_w = max(8, slot - 6)
        cv._bars = []
        for i, pt in enumerate(pts):
            val = pt[cv._vk]
            bh = int(min(val, maxv) / maxv * ch)
            x0 = pad + i * slot + (slot - bar_w) / 2
            x1 = x0 + bar_w
            y0, y1 = ch - bh, ch
            cv.create_rectangle(x0, y0, x1, y1, fill=cv._cf(val), outline="")
            cv.create_text((x0 + x1) / 2, ch + 13, text=f"{pt['hour']:02d}h",
                           font=("Helvetica", 8), fill="#a0aec0")
            cv._bars.append((x0, x1, f"{pt['hour']:02d}:00  —  {val}{cv._unit}"))

    def _vbar_hover(self, e, cv):
        cv.delete("tip")
        for x0, x1, text in getattr(cv, "_bars", []):
            if x0 <= e.x <= x1:
                t = cv.create_text(min(max(e.x, 40), cv.winfo_width() - 40), 8, text=text,
                                   font=("Helvetica", 9, "bold"), fill="#2d3748", anchor="n", tags="tip")
                bb = cv.bbox(t)
                if bb:
                    cv.create_rectangle(bb[0] - 5, bb[1] - 2, bb[2] + 5, bb[3] + 2,
                                        fill="#f7fafc", outline="#cbd5e0", tags="tip")
                    cv.tag_raise(t)
                break

    # --------------------------------------------------
    # Horizontal per-venue peak occupancy chart
    # --------------------------------------------------
    def _venue_peak_chart(self, parent, per_bar):
        card = ctk.CTkFrame(parent, fg_color="white", corner_radius=14,
                            border_width=1, border_color="#e2e8f0")
        card.pack(fill="x", pady=(0, 12))
        tk.Label(card, text="🏟  Peak Occupancy by Venue", fg="#2d3748", bg="white",
                 font=("Helvetica", 12, "bold")).pack(anchor="w", padx=16, pady=(14, 10))

        max_peak = max((b["peak_occupancy"] for b in per_bar), default=1) or 1
        for b in per_bar:
            cap = b.get("capacity") or 0
            pct = round(100 * b["peak_occupancy"] / cap) if cap else 0
            color = _occupancy_color(pct)

            row = tk.Frame(card, bg="white")
            row.pack(fill="x", padx=16, pady=(0, 8))
            tk.Label(row, text=b["name"], fg="#2d3748", bg="white", width=14, anchor="w",
                     font=("Helvetica", 10)).pack(side="left")

            track = tk.Frame(row, bg="#e2e8f0", height=16)
            track.pack(side="left", fill="x", expand=True, padx=(4, 8))
            track.pack_propagate(False)
            tk.Frame(track, bg=color, height=16).place(relwidth=b["peak_occupancy"] / max_peak, relheight=1)

            tk.Label(row, text=f"{b['peak_occupancy']}  ({pct}%)", fg="#5a6c7d", bg="white",
                     width=11, anchor="e", font=("Helvetica", 10, "bold")).pack(side="right")

        tk.Frame(card, bg="white", height=6).pack()

    # --------------------------------------------------
    # Per-venue table
    # --------------------------------------------------
    def _report_table(self, parent, per_bar):
        tk.Label(parent, text="Per-venue peaks", fg="#2d3748", bg="#f0f4f8",
                 font=("Helvetica", 13, "bold")).pack(anchor="w", pady=(0, 8))

        table = tk.Frame(parent, bg="white", relief="solid", borderwidth=1)
        table.pack(fill="x", pady=(0, 8))

        head = tk.Frame(table, bg="#f7fafc")
        head.pack(fill="x")
        for text, w in [("Venue", 16), ("District", 16), ("Peak Occ", 9), ("Peak AQI", 9)]:
            tk.Label(head, text=text, fg="#718096", bg="#f7fafc", width=w, anchor="w",
                     font=("Helvetica", 10, "bold")).pack(side="left", padx=6, pady=6)

        for b in per_bar:
            r = tk.Frame(table, bg="white")
            r.pack(fill="x")
            for text, w in [(b["name"], 16), (b["district"], 16),
                            (str(b["peak_occupancy"]), 9), (str(b["peak_aqi"]), 9)]:
                tk.Label(r, text=text, fg="#2d3748", bg="white", width=w, anchor="w",
                         font=("Helvetica", 10)).pack(side="left", padx=6, pady=3)

    # --------------------------------------------------
    # Export
    # --------------------------------------------------
    def _download_report(self, days: int):
        rep = self.controller.get_full_report(days)
        path = filedialog.asksaveasfilename(
            title="Save report",
            defaultextension=".json",
            initialfile=f"wamc_report_{days}day",
            filetypes=[("JSON file", "*.json"), ("CSV file", "*.csv")],
        )
        if not path:
            return
        try:
            if path.lower().endswith(".csv"):
                self._write_csv(path, rep)
            else:
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(rep, f, indent=2)
            messagebox.showinfo("Report saved", f"Saved to:\n{path}")
        except OSError as ex:
            messagebox.showerror("Save failed", str(ex))

    def _write_csv(self, path, rep):
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["WAMC Council Report"])
            w.writerow(["Window (days)", rep["window_days"]])
            w.writerow(["Generated at", rep["generated_at"]])
            w.writerow(["Readings", rep["reading_count"]])
            b, wa = rep["busiest"], rep["worst_air"]
            w.writerow(["Busiest venue", b["name"] if b else "", b["peak_occupancy"] if b else ""])
            w.writerow(["Worst air venue", wa["name"] if wa else "", wa["peak_aqi"] if wa else ""])
            w.writerow([])
            w.writerow(["Per-venue peaks"])
            w.writerow(["Venue", "District", "Capacity", "Peak Occupancy", "Peak AQI", "Readings"])
            for r in rep["per_bar"]:
                w.writerow([r["name"], r["district"], r["capacity"],
                            r["peak_occupancy"], r["peak_aqi"], r["reading_count"]])
            w.writerow([])
            w.writerow(["Hourly averages"])
            w.writerow(["Hour", "Avg Occupancy %", "Avg AQI", "Readings"])
            for h in rep["hourly"]:
                w.writerow([f"{h['hour']:02d}:00", h["avg_occupancy_pct"], h["avg_aqi"], h["count"]])
