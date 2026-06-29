import tkinter as tk
import customtkinter as ctk

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

NIGHT_HOURS = [18, 19, 20, 21, 22, 23, 0, 1, 2]
METRIC_OF_LABEL = {"Occupancy": "occupancy", "Air": "aqi", "Lighting": "light"}
LABEL_OF_METRIC = {v: k for k, v in METRIC_OF_LABEL.items()}
METRIC_STYLE = {
    "occupancy": {"color": "#4da6ff", "fill": "#eaf4ff", "ymax": 130},
    "aqi":       {"color": "#d69e2e", "fill": "#fbf0db", "ymax": 160},
    "light":     {"color": "#7c6fdb", "fill": "#efeafb", "ymax": 100},
}


class LineChart(tk.Frame):
    def __init__(self, parent, height=220, bg="white"):
        super().__init__(parent, bg=bg)
        self.bg = bg
        self.canvas = tk.Canvas(self, bg=bg, height=height, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        self._axis = []          # x labels, e.g. ['18h','19h',...]
        self._series = []        # list of series dicts (see set_data)
        self._unit = ""
        self._y_max = None
        self._pad = {"l": 34, "r": 14, "t": 16, "b": 24}
        self._hot = []           # hover points for the primary series

        self.canvas.bind("<Configure>", lambda e: self._redraw())
        self.canvas.bind("<Motion>", self._hover)
        self.canvas.bind("<Leave>", lambda e: self.canvas.delete("tip"))

    def set_data(self, axis_labels, series, unit="", y_max=None):
        """axis_labels: list of x labels.
        series: list of dicts, each:
            {"values":[v or None,...] aligned to axis_labels,
             "color":hex, "width":int, "dash":(on,off) or None,
             "fill":bool, "fillcolor":hex, "dot":bool}
        The FIRST series is treated as primary (gets the hover tooltips)."""
        self._axis = axis_labels
        self._series = series
        self._unit = unit
        self._y_max = y_max
        self._redraw()

    def _ymax(self):
        vals = [v for s in self._series for v in s["values"] if v is not None]
        return max(self._y_max or (max(vals) if vals else 1), 1)

    def _xy(self, i, v, w, h, ymax):
        p = self._pad
        n = len(self._axis)
        x = p["l"] + (w - p["l"] - p["r"]) * (i / (n - 1) if n > 1 else 0)
        y = (h - p["b"]) - (h - p["t"] - p["b"]) * (v / ymax)
        return x, y

    def _redraw(self):
        c = self.canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 60 or h < 60 or not self._axis:
            return
        ymax = self._ymax()
        p = self._pad

        # gridlines + y labels at 0 / mid / max
        for frac in (0.0, 0.5, 1.0):
            y = (h - p["b"]) - (h - p["t"] - p["b"]) * frac
            c.create_line(p["l"], y, w - p["r"], y, fill="#edf2f7")
            c.create_text(p["l"] - 6, y, text=str(round(ymax * frac)),
                          anchor="e", font=("Helvetica", 8), fill="#a0aec0")

        # x labels
        for i, lab in enumerate(self._axis):
            x, _ = self._xy(i, 0, w, h, ymax)
            c.create_text(x, h - p["b"] + 12, text=lab, font=("Helvetica", 8), fill="#a0aec0")

        # series
        for s in self._series:
            pts = []
            for i, v in enumerate(s["values"]):
                pts.append(self._xy(i, v, w, h, ymax) if v is not None else None)

            if s.get("fill"):
                seg = [pt for pt in pts if pt]
                if len(seg) >= 2:
                    poly = seg + [(seg[-1][0], h - p["b"]), (seg[0][0], h - p["b"])]
                    c.create_polygon(poly, fill=s.get("fillcolor", "#eaf4ff"), outline="")

            prev = None
            for pt in pts:
                if pt is not None and prev is not None:
                    c.create_line(prev[0], prev[1], pt[0], pt[1],
                                  fill=s["color"], width=s.get("width", 2), dash=s.get("dash"))
                prev = pt

            if s.get("dot"):
                seg = [pt for pt in pts if pt]
                if seg:
                    x, y = seg[-1]
                    c.create_oval(x - 4, y - 4, x + 4, y + 4,
                                  fill=s["color"], outline="white", width=2)

        # hover points from the primary (first) series
        self._hot = []
        if self._series:
            first = self._series[0]
            for i, v in enumerate(first["values"]):
                if v is None:
                    continue
                x, y = self._xy(i, v, w, h, ymax)
                self._hot.append((x, y, self._axis[i], v))

    def _hover(self, e):
        c = self.canvas
        c.delete("tip")
        if not self._hot:
            return
        best = min(self._hot, key=lambda pt: abs(pt[0] - e.x))
        if abs(best[0] - e.x) > 28:
            return
        x, y, lab, val = best
        color = self._series[0]["color"]
        c.create_oval(x - 4, y - 4, x + 4, y + 4, outline=color, width=2, fill="white", tags="tip")
        tx = min(max(x, 30), c.winfo_width() - 30)
        t = c.create_text(tx, y - 12, text=f"{lab}  {val}{self._unit}",
                          font=("Helvetica", 9, "bold"), fill="#2d3748", anchor="s", tags="tip")
        bb = c.bbox(t)
        if bb:
            c.create_rectangle(bb[0] - 5, bb[1] - 2, bb[2] + 5, bb[3] + 2,
                               fill="#f7fafc", outline="#cbd5e0", tags="tip")
            c.tag_raise(t)


class HistoryView(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg="#f0f4f8")
        self.controller = controller

        self.metric = "occupancy"
        self.compare = True
        self.bar_id = None
        self.day = None
        self.min_date = None
        self.max_date = None
        self.granularity = "day"

    def on_show(self):
        # Who is viewing: City Council (None = all venues) or a Bar Owner (an id)
        self.bar_id = getattr(self.controller, "history_bar_id", None)
        self.min_date, self.max_date = self.controller.get_available_date_range()
        self.day = self.max_date            # always open on the most recent night
        self._build()
        self._bind_mousewheel()
        self._refresh()

    def on_hide(self):
        self._unbind_mousewheel()

    def _build(self):
        for w in self.winfo_children():
            w.destroy()

        # Scrollable body
        wrap = tk.Frame(self, bg="#f0f4f8")
        wrap.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(wrap, bg="#f0f4f8", highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True)
        sb = tk.Scrollbar(wrap, orient="vertical", command=self.canvas.yview)
        sb.pack(side="right", fill="y")
        self.canvas.configure(yscrollcommand=sb.set)
        body = tk.Frame(self.canvas, bg="#f0f4f8")
        win = self.canvas.create_window((0, 0), window=body, anchor="nw")
        body.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(win, width=e.width))

        pad = tk.Frame(body, bg="#f0f4f8")
        pad.pack(fill="both", expand=True, padx=40, pady=24)

        #Top bar: back + metric toggle
        top = tk.Frame(pad, bg="#f0f4f8")
        top.pack(fill="x", pady=(0, 6))
        ctk.CTkButton(top, text="←  Back", width=90, height=34, corner_radius=10,
                      fg_color="white", text_color="#4a5568", hover_color="#e2e8f0",
                      border_width=1, border_color="#cbd5e0",
                      command=lambda: self.controller.nav.go_back()).pack(side="left")
        self.metric_seg = ctk.CTkSegmentedButton(
            top, values=["Occupancy", "Air", "Lighting"],
            command=self._on_metric, fg_color="#e2e8f0",
            selected_color="#4da6ff", selected_hover_color="#3d96ef",
            unselected_color="#e2e8f0", text_color="#4a5568")
        self.metric_seg.set(LABEL_OF_METRIC[self.metric])
        self.metric_seg.pack(side="right")

        #Headline
        self.metric_name = tk.Label(pad, text="", fg="#718096", bg="#f0f4f8",
                                    font=("Helvetica", 14))
        self.metric_name.pack(anchor="w", pady=(8, 0))
        self.headline = tk.Label(pad, text="—", fg="#2d3748", bg="#f0f4f8",
                                 font=("Helvetica", 40, "bold"))
        self.headline.pack(anchor="w")
        self.change_lbl = tk.Label(pad, text="", bg="#f0f4f8", font=("Helvetica", 13))
        self.change_lbl.pack(anchor="w", pady=(2, 0))

        # Day nav 
        nav = tk.Frame(pad, bg="#f0f4f8")
        nav.pack(fill="x", pady=(16, 8))
        self.prev_btn = ctk.CTkButton(nav, text="◀", width=40, height=36, corner_radius=18,
                                      fg_color="white", text_color="#4a5568", hover_color="#e2e8f0",
                                      border_width=1, border_color="#cbd5e0", command=self._prev_day)
        self.prev_btn.pack(side="left")
        self.date_lbl = tk.Label(nav, text="—", fg="#2d3748", bg="#f0f4f8",
                                 font=("Helvetica", 15, "bold"))
        self.date_lbl.pack(side="left", expand=True)
        self.next_btn = ctk.CTkButton(nav, text="▶", width=40, height=36, corner_radius=18,
                                      fg_color="white", text_color="#4a5568", hover_color="#e2e8f0",
                                      border_width=1, border_color="#cbd5e0", command=self._next_day)
        self.next_btn.pack(side="right")

        # Chart card
        card = ctk.CTkFrame(pad, fg_color="white", corner_radius=14,
                            border_width=1, border_color="#e2e8f0")
        card.pack(fill="x", pady=(0, 14))
        legend = tk.Frame(card, bg="white")
        legend.pack(fill="x", padx=16, pady=(12, 0))
        self.legend_cur = tk.Label(legend, text="——  —", fg="#4da6ff", bg="white",
                                   font=("Helvetica", 10, "bold"))
        self.legend_cur.pack(side="left")
        self.legend_prev = tk.Label(legend, text="– – –  —", fg="#64748b", bg="white",
                                    font=("Helvetica", 10))
        self.legend_prev.pack(side="left", padx=(16, 0))
        self.compare_switch = ctk.CTkSwitch(legend, text="Compare",
                                            command=self._toggle_compare, font=("Helvetica", 11),
                                            progress_color="#4da6ff")
        self.compare_switch.select()
        self.compare_switch.pack(side="right")
        self.chart = LineChart(card, height=220, bg="white")
        self.chart.pack(fill="x", padx=12, pady=(4, 12))
        grow = tk.Frame(pad, bg="#f0f4f8")
        grow.pack(fill="x", pady=(0, 14))
        self.gran_seg = ctk.CTkSegmentedButton(grow, values=["Day", "Week", "Month"],
                                               command=self._on_gran, fg_color="#e2e8f0",
                                               selected_color="#4da6ff",
                                               unselected_color="#e2e8f0", text_color="#4a5568")
        self.gran_seg.set("Day")
        self.gran_seg.pack(side="left")

        # --- By venue ---
        self.venue_title = tk.Label(pad, text="By venue", fg="#2d3748", bg="#f0f4f8",
                                    font=("Helvetica", 15, "bold"))
        self.venue_title.pack(anchor="w", pady=(0, 8))
        self.venue_box = tk.Frame(pad, bg="#f0f4f8")
        self.venue_box.pack(fill="x")

    def _refresh(self):
        style = METRIC_STYLE[self.metric]

        # Build a uniform (axis, primary, prev) regardless of granularity
        if self.granularity == "day":
            data = self.controller.get_day_history(self.day, self.metric, self.bar_id)
            axis = [f"{h:02d}h" for h in NIGHT_HOURS]
            cur = {p["hour"]: p["value"] for p in data["hourly"]}
            prv = {p["hour"]: p["value"] for p in data["hourly_prev"]}
            primary = [cur.get(h) for h in NIGHT_HOURS]
            prev = [prv.get(h) for h in NIGHT_HOURS]
            date_text = data["date_label"]
            prev_text = data["prev_label"]
        else:
            data = self.controller.get_range_history(self.day, self.granularity,
                                                     self.metric, self.bar_id)
            axis = data["axis"]
            primary = data["primary"]
            prev = data["prev"]
            date_text = data["period_label"]
            prev_text = data["prev_label"]

        who = "all venues" if self.bar_id is None else self._bar_name(self.bar_id)
        self.metric_name.config(text=f"{data['headline_label']} · {who}")
        self.headline.config(text=f"{data['headline']}{data['unit']}")
        self.date_lbl.config(text=date_text)

        # Legend (dated)
        self.legend_cur.config(text=f"——  {date_text}", fg=style["color"])
        self.legend_prev.config(text=f"– – –  {prev_text}")
        if self.compare:
            self.legend_prev.pack(side="left", padx=(16, 0))
        else:
            self.legend_prev.pack_forget()

        # Change vs previous
        ch = data["change"]
        if ch is None:
            self.change_lbl.config(text="No previous period to compare", fg="#a0aec0")
        else:
            up = ch >= 0
            arrow = "▲" if up else "▼"
            color = "#a0aec0" if ch == 0 else ("#e53e3e" if up else "#38a169")
            self.change_lbl.config(text=f"{arrow} {abs(ch)}{data['unit']}   vs {prev_text}", fg=color)

        # Chart
        series = [{"values": primary, "color": style["color"], "width": 3,
                   "fill": True, "fillcolor": style["fill"], "dot": True}]
        if self.compare:
            series.append({"values": prev, "color": "#64748b", "width": 2, "dash": (5, 3)})
        self.chart.set_data(axis, series, unit=data["unit"], y_max=style["ymax"])

        # Arrow availability
        self.prev_btn.configure(state=("normal" if self.day > self.min_date else "disabled"))
        self.next_btn.configure(state=("normal" if self.day < self.max_date else "disabled"))

        # By-venue list
        for w in self.venue_box.winfo_children():
            w.destroy()
        for v in data["by_venue"]:
            self._venue_row(v)

    def _venue_row(self, v):
        color = self._status_color(self.metric, v["status"])
        row = tk.Frame(self.venue_box, bg="white", relief="solid", borderwidth=1)
        row.pack(fill="x", pady=(0, 8))
        dot = tk.Frame(row, bg="white")
        dot.pack(side="left", padx=(14, 0), pady=12)
        tk.Label(dot, text="●", fg=color, bg="white", font=("Helvetica", 14)).pack()
        info = tk.Frame(row, bg="white")
        info.pack(side="left", padx=12, fill="x", expand=True)
        tk.Label(info, text=v["name"], fg="#2d3748", bg="white",
                 font=("Helvetica", 13, "bold")).pack(anchor="w")
        sub = v["district"] + (f" · {v['status']}" if v["status"] else "")
        tk.Label(info, text=sub, fg="#a0aec0", bg="white", font=("Helvetica", 10)).pack(anchor="w")
        tk.Label(row, text=v["display"], fg=color, bg="white",
                 font=("Helvetica", 14, "bold")).pack(side="right", padx=16)

    def _on_metric(self, label):
        self.metric = METRIC_OF_LABEL.get(label, "occupancy")
        self._refresh()

    def _on_gran(self, value):
        self.granularity = {"Day": "day", "Week": "week", "Month": "month"}.get(value, "day")
        self._refresh()

    def _toggle_compare(self):
        self.compare = bool(self.compare_switch.get())
        self._refresh()

    def _step_days(self):
        return {"day": 1, "week": 7, "month": 30}[self.granularity]

    def _prev_day(self):
        from datetime import timedelta
        if self.day > self.min_date:
            self.day = max(self.min_date, self.day - timedelta(days=self._step_days()))
            self._refresh()

    def _next_day(self):
        from datetime import timedelta
        if self.day < self.max_date:
            self.day = min(self.max_date, self.day + timedelta(days=self._step_days()))
            self._refresh()

    def _on_wheel(self, e):
        if hasattr(self, "canvas") and self.canvas.winfo_exists():
            if getattr(e, "num", None) == 4:
                delta = -1
            elif getattr(e, "num", None) == 5:
                delta = 1
            else:
                delta = int(-1 * (e.delta / 120))
            self.canvas.yview_scroll(delta, "units")

    def _bind_mousewheel(self):
        self.bind_all("<MouseWheel>", self._on_wheel)
        self.bind_all("<Button-4>", self._on_wheel)
        self.bind_all("<Button-5>", self._on_wheel)

    def _unbind_mousewheel(self):
        self.unbind_all("<MouseWheel>")
        self.unbind_all("<Button-4>")
        self.unbind_all("<Button-5>")

    def _bar_name(self, bar_id):
        for b in self.controller.load_bars_from_json():
            if b["id"] == bar_id:
                return b["name"]
        return "venue"

    def _status_color(self, metric, status):
        if metric == "occupancy":
            return {"Low": "#38a169", "Moderate": "#d69e2e", "High": "#dd6b20",
                    "Over capacity": "#e53e3e"}.get(status, "#a0aec0")
        if metric == "aqi":
            return {"Good": "#38a169", "Moderate": "#d69e2e", "Poor": "#e53e3e"}.get(status, "#a0aec0")
        return "#7c6fdb"
