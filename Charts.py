import tkinter as tk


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