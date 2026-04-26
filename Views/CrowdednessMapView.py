"""
CrowdednessMapView  –  Live Bar Map
=====================================
• District regions drawn from DB min_x/max_x/min_y/max_y thresholds
• Street labels derived from bar addresses, positioned by latitude band
• Sidebar: clickable district filter chips + scrollable bar list
• Polished dark-blueprint aesthetic  (Courier / Helvetica, indigo palette)
"""

import tkinter as tk
from datetime import datetime
from Views.BaseView import BaseView

# ──────────────────────────────────────────────────────────────────────────────
# Palette
# ──────────────────────────────────────────────────────────────────────────────
BG_MAP     = "#0d1117"
BG_PANEL   = "#111827"
BG_CARD    = "#1a2235"
BG_HEADER  = "#070c14"

COL_GRID   = "#1a2235"
COL_BORDER = "#2a3a55"
COL_TXT    = "#e2e8f0"
COL_TXT2   = "#8fa0c0"
COL_TXT3   = "#4a5a7a"
COL_ACCENT = "#3b82f6"

COL_GREEN  = "#10b981"
COL_TEAL   = "#06b6d4"
COL_YELLOW = "#f59e0b"
COL_ORANGE = "#f97316"
COL_RED    = "#ef4444"

OCC_COLOR = {
    "empty":    COL_GREEN,
    "quiet":    COL_TEAL,
    "moderate": COL_YELLOW,
    "busy":     COL_ORANGE,
    "packed":   COL_RED,
}
OCC_LABEL = {
    "empty": "Empty", "quiet": "Quiet", "moderate": "Moderate",
    "busy": "Busy",   "packed": "Packed",
}

# District palette: (region_fill, label_colour, border_colour)
DIST_PALETTE = [
    ("#0f1f3a", "#60a5fa", "#1e3a5f"),   # blue
    ("#0f2a1e", "#34d399", "#1a4a32"),   # green
    ("#2a1f0a", "#fbbf24", "#4a3510"),   # amber
    ("#2a0f0f", "#f87171", "#4a1a1a"),   # red
    ("#1a0f2a", "#a78bfa", "#2e1a4a"),   # violet
    ("#0a1f2a", "#22d3ee", "#0f3040"),   # cyan
]

CARD_W      = 108
CARD_H      = 78
SIDEBAR_W   = 280
REFRESH_MS  = 30_000   # 30 s

# ──────────────────────────────────────────────────────────────────────────────
# Pure helpers
# ──────────────────────────────────────────────────────────────────────────────

def _rrect(canvas, x1, y1, x2, y2, r=8, **kw):
    r = min(r, abs(x2 - x1) / 2.1, abs(y2 - y1) / 2.1)
    pts = [
        x1+r, y1,   x2-r, y1,
        x2,   y1,   x2,   y1+r,
        x2,   y2-r, x2,   y2,
        x2-r, y2,   x1+r, y2,
        x1,   y2,   x1,   y2-r,
        x1,   y1+r, x1,   y1,
    ]
    return canvas.create_polygon(pts, smooth=True, **kw)


def _blend(c1: str, c2: str, t: float) -> str:
    def p(c):
        c = c.lstrip("#")
        return int(c[:2], 16), int(c[2:4], 16), int(c[4:], 16)
    r1, g1, b1 = p(c1)
    r2, g2, b2 = p(c2)
    return (f"#{int(r1+(r2-r1)*t):02x}"
            f"{int(g1+(g2-g1)*t):02x}"
            f"{int(b1+(b2-b1)*t):02x}")


def _glow(color: str, alpha: float) -> str:
    return _blend(BG_MAP, color, max(0.0, min(1.0, alpha)))


def _extract_streets(bars: list) -> list[dict]:
    """
    Parse street name + representative map_y from each bar address.
    Returns list of {name, avg_y} sorted by avg_y so bands sit at the
    right vertical position.
    """
    streets: dict[str, list[int]] = {}
    for bar in bars:
        addr = (bar.get("address") or "").strip()
        if not addr:
            continue
        parts = addr.split()
        name = " ".join(parts[1:]) if parts and parts[0].isdigit() else addr
        if not name:
            continue
        my = int(bar.get("map_y") or 50)
        streets.setdefault(name, []).append(my)
    result = [{"name": k, "avg_y": sum(v) / len(v)} for k, v in streets.items()]
    result.sort(key=lambda x: x["avg_y"])
    return result


def _world_to_screen(wx, wy, cw, ch, min_x, max_x, min_y, max_y,
                     zoom, pan_x, pan_y):
    span_x = max(max_x - min_x, 1)
    span_y = max(max_y - min_y, 1)
    pad_x = cw * 0.12
    pad_y = ch * 0.12
    uw = cw - 2 * pad_x
    uh = ch - 2 * pad_y
    fx = (wx - min_x) / span_x
    fy = (wy - min_y) / span_y
    sx = pad_x + fx * uw
    sy = pad_y + fy * uh
    # apply zoom around centre
    cx, cy = cw / 2, ch / 2
    sx = cx + (sx - cx) * zoom + pan_x
    sy = cy + (sy - cy) * zoom + pan_y
    return sx, sy


def _assign_positions(bars, cw, ch, coord_range, zoom, pan_x, pan_y):
    """Map bar map_x/map_y → canvas coords; separate overlapping cards."""
    if not bars or cw < 1 or ch < 1:
        return []

    min_x, max_x, min_y, max_y = coord_range

    result = []
    for bar in bars:
        sx, sy = _world_to_screen(
            int(bar.get("map_x") or 0),
            int(bar.get("map_y") or 0),
            cw, ch, min_x, max_x, min_y, max_y,
            zoom, pan_x, pan_y,
        )
        result.append({**bar, "_cx": sx, "_cy": sy})

    # Iterative separation
    sep_w = CARD_W + 18
    sep_h = CARD_H + 18
    for _ in range(180):
        moved = False
        for i in range(len(result)):
            for j in range(i + 1, len(result)):
                a, b = result[i], result[j]
                dx = b["_cx"] - a["_cx"]
                dy = b["_cy"] - a["_cy"]
                ox = sep_w - abs(dx)
                oy = sep_h - abs(dy)
                if ox > 0 and oy > 0:
                    if ox <= oy:
                        push = ox / 2 + 1
                        sign = 1 if dx >= 0 else -1
                        a["_cx"] -= sign * push
                        b["_cx"] += sign * push
                    else:
                        push = oy / 2 + 1
                        sign = 1 if dy >= 0 else -1
                        a["_cy"] -= sign * push
                        b["_cy"] += sign * push
                    moved = True
        if not moved:
            break

    hw, hh = CARD_W / 2 + 8, CARD_H / 2 + 8
    for b in result:
        b["_cx"] = max(hw, min(cw - hw, b["_cx"]))
        b["_cy"] = max(hh, min(ch - hh, b["_cy"]))

    return result


# ──────────────────────────────────────────────────────────────────────────────
# View
# ──────────────────────────────────────────────────────────────────────────────

class CrowdednessMapView(BaseView):
    PULSE_MS = 55

    def __init__(self, parent, controller):
        super().__init__(parent, controller)
        try:
            self.hide_subtitle()
        except Exception:
            pass

        # raw data
        self._bars: list[dict] = []
        self._districts_meta: dict[str, dict] = {}  # name → {min_x,max_x,min_y,max_y,fill,label,border}
        self._streets: list[dict] = []
        self._dist_order: list[str] = []

        # view state
        self._pulse         = 0.0
        self._hover_bar_id  = None
        self._active_filter: str | None = None   # district name filter or None=all
        self._sort_mode     = "district"
        self._zoom          = 1.0
        self._pan_x         = 0.0
        self._pan_y         = 0.0
        self._drag_start    = None
        self._hit_boxes: list = []
        self._canvas_w      = 0
        self._canvas_h      = 0
        self._laid_out: list[dict] = []

        self._countdown     = REFRESH_MS // 1000

        self._build_ui()
        self._do_pulse()
        self.after(300, self._do_countdown)

    # ──────────────────────────────────────────────────────────────────────────
    # UI skeleton
    # ──────────────────────────────────────────────────────────────────────────

    def _build_ui(self):
        self._build_header()
        self.main_container.config(bg=BG_MAP)

        body = tk.Frame(self.main_container, bg=BG_MAP)
        body.pack(fill=tk.BOTH, expand=True)
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, minsize=SIDEBAR_W, weight=0)
        body.rowconfigure(0, weight=1)

        self._build_map_area(body)
        self._build_sidebar(body)
        self._build_tooltip()
        self._build_legend()

    # ──────────────────────────────────────────────────────────────────────────
    # Header
    # ──────────────────────────────────────────────────────────────────────────

    def _build_header(self):
        try:
            self.header.configure(fg_color=BG_HEADER, height=52)
            self.header_wrap.configure(bg=BG_HEADER)
            self.inner.configure(bg=BG_HEADER)
        except Exception:
            pass

        try:
            inner = self.inner
        except Exception:
            inner = tk.Frame(self, bg=BG_HEADER)
            inner.pack(fill=tk.X)

        tk.Label(
            inner, text="◉  LIVE BAR MAP",
            font=("Courier", 12, "bold"),
            bg=BG_HEADER, fg=COL_ACCENT,
        ).pack(side=tk.LEFT, padx=18)

        tk.Button(
            inner, text="← Back",
            font=("Courier", 8, "bold"),
            bg="#1a2540", fg=COL_TXT2,
            activebackground="#253060", activeforeground=COL_TXT,
            relief="flat", bd=0, padx=10, pady=5, cursor="hand2",
            command=self.on_back_clicked,
        ).pack(side=tk.RIGHT, padx=(0, 14))

        # Countdown arc
        self._hdr_arc = tk.Canvas(inner, width=32, height=32,
                                   bg=BG_HEADER, highlightthickness=0)
        self._hdr_arc.pack(side=tk.RIGHT, padx=4)
        self._arc_item = self._hdr_arc.create_arc(
            3, 3, 29, 29, start=90, extent=360,
            style="arc", outline=COL_ACCENT, width=2
        )
        self._countdown_lbl = tk.Label(
            self._hdr_arc, text=str(REFRESH_MS // 1000),
            font=("Courier", 6, "bold"),
            bg=BG_HEADER, fg=COL_TXT3,
        )
        self._countdown_lbl.place(relx=0.5, rely=0.5, anchor="center")

        self._clock_lbl = tk.Label(
            inner, text="—",
            font=("Courier", 7),
            bg=BG_HEADER, fg=COL_TXT3,
        )
        self._clock_lbl.pack(side=tk.RIGHT, padx=(0, 2))

    # ──────────────────────────────────────────────────────────────────────────
    # Map canvas
    # ──────────────────────────────────────────────────────────────────────────

    def _build_map_area(self, parent):
        wrap = tk.Frame(parent, bg=BG_MAP)
        wrap.grid(row=0, column=0, sticky="nsew")
        self._canvas = tk.Canvas(wrap, bg=BG_MAP, highlightthickness=0, cursor="fleur")
        self._canvas.pack(fill=tk.BOTH, expand=True)
        self._canvas.bind("<Configure>",       self._on_resize)
        self._canvas.bind("<Motion>",          self._on_motion)
        self._canvas.bind("<MouseWheel>",      self._on_scroll)
        self._canvas.bind("<ButtonPress-1>",   self._on_drag_start)
        self._canvas.bind("<B1-Motion>",       self._on_drag)
        self._canvas.bind("<ButtonRelease-1>", self._on_drag_end)

    # ──────────────────────────────────────────────────────────────────────────
    # Sidebar
    # ──────────────────────────────────────────────────────────────────────────

    def _build_sidebar(self, parent):
        sb = tk.Frame(parent, bg=BG_PANEL, width=SIDEBAR_W)
        sb.grid(row=0, column=1, sticky="nsew")
        sb.grid_propagate(False)
        self._sb = sb

        # ── Top controls ──────────────────────────────────────────────────
        ctrl = tk.Frame(sb, bg=BG_PANEL, pady=8)
        ctrl.pack(fill=tk.X, padx=10)

        tk.Label(ctrl, text="DISTRICT", font=("Courier", 7, "bold"),
                 bg=BG_PANEL, fg=COL_TXT3).pack(anchor="w")

        # District filter chips (built after data load)
        self._chip_frame = tk.Frame(ctrl, bg=BG_PANEL)
        self._chip_frame.pack(fill=tk.X, pady=(4, 0))

        # ── Divider ───────────────────────────────────────────────────────
        tk.Frame(sb, bg=COL_BORDER, height=1).pack(fill=tk.X)

        # ── Sort bar ──────────────────────────────────────────────────────
        sort_bar = tk.Frame(sb, bg="#0d1625", pady=6)
        sort_bar.pack(fill=tk.X)
        tk.Label(sort_bar, text="SORT", font=("Courier", 7, "bold"),
                 bg="#0d1625", fg=COL_TXT3).pack(side=tk.LEFT, padx=(12, 6))
        self._sort_btns: dict[str, tk.Button] = {}
        for mode, lbl in [("district", "District"), ("crowded", "Crowded"), ("alpha", "A–Z")]:
            b = tk.Button(sort_bar, text=lbl, font=("Courier", 7, "bold"),
                          relief="flat", bd=0, padx=7, pady=3, cursor="hand2",
                          command=lambda m=mode: self._set_sort(m))
            b.pack(side=tk.LEFT, padx=2)
            self._sort_btns[mode] = b
        self._refresh_sort_styles()

        tk.Frame(sb, bg=COL_BORDER, height=1).pack(fill=tk.X)

        # ── Scrollable list ───────────────────────────────────────────────
        lf = tk.Frame(sb, bg=BG_PANEL)
        lf.pack(fill=tk.BOTH, expand=True)
        vsb = tk.Scrollbar(lf, orient="vertical", bg=BG_PANEL, troughcolor=BG_PANEL,
                           activebackground=COL_ACCENT, relief="flat", bd=0)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self._list_cv = tk.Canvas(lf, bg=BG_PANEL, highlightthickness=0,
                                   yscrollcommand=vsb.set)
        self._list_cv.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.config(command=self._list_cv.yview)
        self._li = tk.Frame(self._list_cv, bg=BG_PANEL)
        self._li_win = self._list_cv.create_window((0, 0), window=self._li, anchor="nw")
        self._li.bind("<Configure>", lambda e: self._list_cv.configure(
            scrollregion=self._list_cv.bbox("all")))
        self._list_cv.bind("<Configure>", lambda e: self._list_cv.itemconfig(
            self._li_win, width=e.width))
        for w in (self._li, self._list_cv):
            w.bind("<MouseWheel>", lambda e: self._list_cv.yview_scroll(
                int(-1 * (e.delta / 120)), "units"))

    def _refresh_sort_styles(self):
        for mode, btn in self._sort_btns.items():
            if mode == self._sort_mode:
                btn.config(bg=COL_ACCENT, fg="#ffffff")
            else:
                btn.config(bg="#1a2540", fg=COL_TXT2)

    def _set_sort(self, mode: str):
        self._sort_mode = mode
        self._refresh_sort_styles()
        self._populate_sidebar()

    # ── District filter chips ──────────────────────────────────────────────

    def _rebuild_chips(self):
        for w in self._chip_frame.winfo_children():
            w.destroy()

        # "All" chip
        self._make_chip("All", None)
        for dist in self._dist_order:
            self._make_chip(dist, dist)

        self._chip_frame.update_idletasks()

    def _make_chip(self, label: str, district):
        active = (self._active_filter == district)
        meta = self._districts_meta.get(district or "", {})
        col = meta.get("label", COL_ACCENT) if district else COL_ACCENT
        bg  = _blend(BG_PANEL, col, 0.25) if active else "#1a2540"
        fg  = col if active else COL_TXT3

        b = tk.Button(
            self._chip_frame,
            text=label if district is None else label.split()[0],   # short name
            font=("Courier", 7, "bold"),
            bg=bg, fg=fg,
            activebackground=_blend(BG_PANEL, col, 0.4),
            activeforeground=col,
            relief="flat", bd=0, padx=6, pady=3, cursor="hand2",
            command=lambda d=district: self._set_filter(d),
        )
        b.pack(side=tk.LEFT, padx=2, pady=2)

    def _set_filter(self, district):
        self._active_filter = district
        self._rebuild_chips()
        self._draw_map()
        self._populate_sidebar()
        # Animate pan to district if not "All"
        if district and district in self._districts_meta:
            meta = self._districts_meta[district]
            wx = (meta["min_x"] + meta["max_x"]) / 2
            wy = (meta["min_y"] + meta["max_y"]) / 2
            sx, sy = _world_to_screen(
                wx, wy, self._canvas_w, self._canvas_h,
                *self._coord_range(), 1.0, 0, 0,
            )
            self._animated_pan_to(sx, sy, zoom=1.6)

    # ──────────────────────────────────────────────────────────────────────────
    # Tooltip
    # ──────────────────────────────────────────────────────────────────────────

    def _build_tooltip(self):
        self._tt = tk.Frame(self._canvas, bg="#060f1e", padx=12, pady=8,
                            highlightbackground=COL_BORDER, highlightthickness=1)
        self._tt_name = tk.Label(self._tt, bg="#060f1e", fg=COL_TXT,
                                  font=("Helvetica", 9, "bold"), anchor="w")
        self._tt_name.pack(fill=tk.X)
        self._tt_occ = tk.Label(self._tt, bg="#060f1e", fg=COL_ACCENT,
                                 font=("Courier", 8), anchor="w")
        self._tt_occ.pack(fill=tk.X)
        self._tt_addr = tk.Label(self._tt, bg="#060f1e", fg=COL_TXT3,
                                  font=("Courier", 7), anchor="w")
        self._tt_addr.pack(fill=tk.X)
        self._tt_dist = tk.Label(self._tt, bg="#060f1e", fg=COL_TXT2,
                                  font=("Courier", 7), anchor="w")
        self._tt_dist.pack(fill=tk.X)

    # ──────────────────────────────────────────────────────────────────────────
    # Legend
    # ──────────────────────────────────────────────────────────────────────────

    def _build_legend(self):
        leg = tk.Frame(self._canvas, bg=BG_CARD, padx=8, pady=6,
                       highlightbackground=COL_BORDER, highlightthickness=1)
        for occ, col in OCC_COLOR.items():
            row = tk.Frame(leg, bg=BG_CARD)
            row.pack(fill=tk.X, pady=1)
            dot = tk.Canvas(row, width=10, height=10, bg=BG_CARD, highlightthickness=0)
            dot.create_oval(1, 1, 9, 9, fill=col, outline="")
            dot.pack(side=tk.LEFT, padx=(0, 5))
            tk.Label(row, text=OCC_LABEL[occ], font=("Courier", 7),
                     bg=BG_CARD, fg=COL_TXT2).pack(side=tk.LEFT)
        self._legend = leg
        leg.place(x=10, y=300)

    def _reposition_legend(self):
        if hasattr(self, "_legend") and self._canvas_h > 0:
            h = self._legend.winfo_reqheight()
            self._legend.place(x=10, y=self._canvas_h - h - 14)

    # ──────────────────────────────────────────────────────────────────────────
    # Canvas events
    # ──────────────────────────────────────────────────────────────────────────

    def _on_resize(self, event):
        self._canvas_w = event.width
        self._canvas_h = event.height
        self._relayout()
        self._draw_map()
        self._reposition_legend()

    def _on_scroll(self, event):
        f = 1.12 if event.delta > 0 else 0.88
        self._zoom = max(0.3, min(4.0, self._zoom * f))
        self._relayout()
        self._draw_map()

    def _on_drag_start(self, event):
        self._drag_start = (event.x, event.y, self._pan_x, self._pan_y)

    def _on_drag(self, event):
        if self._drag_start:
            sx, sy, px, py = self._drag_start
            self._pan_x = px + (event.x - sx)
            self._pan_y = py + (event.y - sy)
            self._relayout()
            self._draw_map()

    def _on_drag_end(self, event):
        self._drag_start = None

    def _on_motion(self, event):
        hit = None
        for x1, y1, x2, y2, bar in self._hit_boxes:
            if x1 <= event.x <= x2 and y1 <= event.y <= y2:
                hit = bar
                break
        if hit:
            self._hover_bar_id = hit.get("bar_id")
            occ = hit.get("occupancy", "empty")
            col = OCC_COLOR.get(occ, COL_GREEN)
            self._tt_name.config(text=hit.get("name", ""))
            self._tt_occ.config(
                text=f"{OCC_LABEL.get(occ, occ)}  ·  {hit.get('occupancy_pct', 0)}%",
                fg=col,
            )
            self._tt_addr.config(text=hit.get("address", ""))
            self._tt_dist.config(text=hit.get("district", ""))
            tx = min(event.x + 16, self._canvas_w - 170)
            ty = min(event.y + 16, self._canvas_h - 80)
            self._tt.place(x=tx, y=ty)
            self._tt.lift()
        else:
            self._hover_bar_id = None
            self._tt.place_forget()

    # ──────────────────────────────────────────────────────────────────────────
    # Data
    # ──────────────────────────────────────────────────────────────────────────

    def _load_data(self):
        self._bars = self.controller.load_bars_for_map()

        # Build district metadata: pull thresholds from DB if available
        raw_districts = self._fetch_district_thresholds()
        seen: set[str] = set()
        order: list[str] = []
        for b in sorted(self._bars, key=lambda x: x.get("district", "")):
            d = b.get("district", "")
            if d and d not in seen:
                seen.add(d)
                order.append(d)
        self._dist_order = order

        self._districts_meta = {}
        for i, name in enumerate(order):
            fill, label_col, border = DIST_PALETTE[i % len(DIST_PALETTE)]
            meta = {
                "fill": fill, "label": label_col, "border": border,
                "min_x": 0, "max_x": 100, "min_y": 0, "max_y": 100,
            }
            if name in raw_districts:
                meta.update(raw_districts[name])
            else:
                # Fall back: derive bounds from bar coordinates in this district
                dist_bars = [b for b in self._bars if b.get("district") == name]
                if dist_bars:
                    xs = [int(b.get("map_x") or 0) for b in dist_bars]
                    ys = [int(b.get("map_y") or 0) for b in dist_bars]
                    meta["min_x"] = max(0, min(xs) - 10)
                    meta["max_x"] = min(100, max(xs) + 10)
                    meta["min_y"] = max(0, min(ys) - 10)
                    meta["max_y"] = min(100, max(ys) + 10)
            self._districts_meta[name] = meta

        self._streets = _extract_streets(self._bars)
        self._relayout()

    def _fetch_district_thresholds(self) -> dict:
        """
        Attempt to pull min_x/max_x/min_y/max_y from the districts table.
        Returns {district_name: {min_x, max_x, min_y, max_y}} or {} on error.
        """
        try:
            from Model.db import Database
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                "SELECT name, min_x, max_x, min_y, max_y FROM districts "
                "WHERE min_x IS NOT NULL"
            )
            rows = cursor.fetchall()
            cursor.close()
            conn.close()
            return {
                r["name"]: {
                    "min_x": r["min_x"], "max_x": r["max_x"],
                    "min_y": r["min_y"], "max_y": r["max_y"],
                }
                for r in rows
            }
        except Exception as e:
            print(f"[CrowdMap] Could not fetch district thresholds: {e}")
            return {}

    def _coord_range(self):
        """Global coordinate bounding box across all visible bars."""
        bars = self._visible_bars()
        if not bars:
            return 0, 100, 0, 100
        xs = [int(b.get("map_x") or 0) for b in bars]
        ys = [int(b.get("map_y") or 0) for b in bars]
        return min(xs), max(xs), min(ys), max(ys)

    def _visible_bars(self) -> list[dict]:
        if self._active_filter:
            return [b for b in self._bars if b.get("district") == self._active_filter]
        return self._bars

    def _relayout(self):
        if self._canvas_w < 1 or self._canvas_h < 1:
            return
        bars = self._visible_bars()
        cr = self._coord_range()
        self._laid_out = _assign_positions(
            bars, self._canvas_w, self._canvas_h,
            cr, self._zoom, self._pan_x, self._pan_y,
        )

    def _full_refresh(self):
        self._load_data()
        self._rebuild_chips()
        self._draw_map()
        self._populate_sidebar()
        self._clock_lbl.config(
            text=datetime.now().strftime("%H:%M:%S")
        )

    # ──────────────────────────────────────────────────────────────────────────
    # Drawing
    # ──────────────────────────────────────────────────────────────────────────

    def _draw_map(self):
        c = self._canvas
        c.delete("all")
        self._hit_boxes.clear()
        w, h = self._canvas_w, self._canvas_h
        if w < 1 or h < 1:
            return

        self._draw_grid(c, w, h)
        self._draw_streets_bands(c, w, h)
        self._draw_district_regions(c, w, h)

        if not self._laid_out:
            c.create_text(w / 2, h / 2, text="No bars to display",
                          font=("Courier", 13), fill=COL_TXT3)
            self._reposition_legend()
            return

        for bar in self._laid_out:
            self._draw_heatmap_glow(c, bar)
        for bar in self._laid_out:
            self._draw_ripple(c, bar)
        for bar in self._laid_out:
            self._draw_card(c, bar)

        self._reposition_legend()

    def _draw_grid(self, c, w, h):
        gs = max(28, int(50 * self._zoom))
        ox = self._pan_x % gs
        oy = self._pan_y % gs
        for gx in range(int(ox), w + gs, gs):
            c.create_line(gx, 0, gx, h, fill=COL_GRID)
        for gy in range(int(oy), h + gs, gs):
            c.create_line(0, gy, w, gy, fill=COL_GRID)

    def _draw_streets_bands(self, c, w, h):
        """
        Draw subtle horizontal bands for each unique street,
        positioned proportionally to their map_y average.
        """
        streets = self._streets
        if not streets:
            return

        min_y_avg = min(s["avg_y"] for s in streets)
        max_y_avg = max(s["avg_y"] for s in streets)
        span_y = max(max_y_avg - min_y_avg, 1)

        cr = self._coord_range()
        band_h = max(12, int(16 * self._zoom))

        for st in streets:
            # Map the avg_y world coord to canvas y
            _, sy = _world_to_screen(
                (cr[0] + cr[1]) / 2, st["avg_y"],
                w, h, cr[0], cr[1], cr[2], cr[3],
                self._zoom, self._pan_x, self._pan_y,
            )
            bh = band_h // 2
            c.create_rectangle(0, sy - bh, w, sy + bh,
                                fill="#141e30", outline="#1e2e48")
            fs = max(6, int(7 * self._zoom))
            c.create_text(12, sy, text=st["name"].upper(),
                          font=("Courier", fs), fill=COL_TXT3, anchor="w")

    def _dist_meta(self, dist: str) -> dict:
        return self._districts_meta.get(dist, {
            "fill": "#0f1f3a", "label": COL_ACCENT, "border": "#1e3a5f",
            "min_x": 0, "max_x": 100, "min_y": 0, "max_y": 100,
        })

    def _draw_district_regions(self, c, w, h):
        """
        Draw district region boxes using DB threshold coords,
        translated to canvas screen space.
        """
        cr = self._coord_range()

        # Determine which districts to show
        if self._active_filter:
            dists_to_show = [self._active_filter]
        else:
            dists_to_show = self._dist_order

        for dist in dists_to_show:
            meta = self._dist_meta(dist)
            # corners from DB thresholds
            sx1, sy1 = _world_to_screen(
                meta["min_x"], meta["min_y"], w, h, cr[0], cr[1], cr[2], cr[3],
                self._zoom, self._pan_x, self._pan_y,
            )
            sx2, sy2 = _world_to_screen(
                meta["max_x"], meta["max_y"], w, h, cr[0], cr[1], cr[2], cr[3],
                self._zoom, self._pan_x, self._pan_y,
            )

            # Clamp to visible canvas
            sx1, sy1 = max(-10, sx1), max(-10, sy1)
            sx2, sy2 = min(w + 10, sx2), min(h + 10, sy2)

            if sx2 <= sx1 or sy2 <= sy1:
                continue

            is_active = (self._active_filter == dist)
            fill  = meta["fill"]
            border = meta["border"]
            bw = 2 if is_active else 1

            _rrect(c, sx1, sy1, sx2, sy2, r=12,
                   fill=fill, outline=border, width=bw)

            # District name label (top edge)
            fs = max(7, int(9 * self._zoom))
            c.create_text(
                (sx1 + sx2) / 2, sy1 + max(10, 13 * self._zoom),
                text=dist.upper(),
                font=("Courier", fs, "bold"),
                fill=meta["label"],
            )

    def _draw_heatmap_glow(self, c, bar):
        occ = bar.get("occupancy", "empty")
        col = OCC_COLOR.get(occ, COL_GREEN)
        glow_alpha = {"empty": 0.06, "quiet": 0.12, "moderate": 0.20,
                      "busy": 0.30, "packed": 0.42}.get(occ, 0.10)
        sx, sy = bar["_cx"], bar["_cy"]
        r = max(38, 60 * self._zoom)
        for i in range(5, 0, -1):
            ri = r * i / 5
            a  = glow_alpha * (6 - i) / 5
            c.create_oval(sx-ri, sy-ri, sx+ri, sy+ri,
                          fill=_glow(col, a), outline="")

    def _draw_ripple(self, c, bar):
        occ = bar.get("occupancy", "empty")
        col = OCC_COLOR.get(occ, COL_GREEN)
        phase = (self._pulse + hash(str(bar.get("bar_id", ""))) * 0.37) % 1.0
        r = max(14, (24 + 16 * phase) * self._zoom)
        alpha = max(0.0, (1.0 - phase) * 0.45)
        sx, sy = bar["_cx"], bar["_cy"]
        c.create_oval(sx-r, sy-r, sx+r, sy+r,
                      outline=_glow(col, alpha),
                      width=max(1, int(2 * self._zoom)),
                      fill="")

    def _draw_card(self, c, bar):
        occ = bar.get("occupancy", "empty")
        col = OCC_COLOR.get(occ, COL_GREEN)
        pct = bar.get("occupancy_pct", 0)
        s   = self._zoom
        cw  = CARD_W * s
        ch  = CARD_H * s
        sx, sy = bar["_cx"], bar["_cy"]
        x1, y1 = sx - cw / 2, sy - ch / 2
        x2, y2 = sx + cw / 2, sy + ch / 2
        is_hover = self._hover_bar_id == bar.get("bar_id")

        self._hit_boxes.append((x1, y1, x2, y2, bar))

        # Shadow
        sh = max(2, int(3 * s))
        _rrect(c, x1+sh, y1+sh, x2+sh, y2+sh, r=9*s,
               fill=_blend(BG_MAP, "#000000", 0.5), outline="")

        # Card body
        _rrect(c, x1, y1, x2, y2, r=9*s,
               fill=BG_CARD,
               outline=col if is_hover else COL_BORDER,
               width=2 if is_hover else 1)

        # Top colour strip
        strip = max(3, int(4 * s))
        _rrect(c, x1+1, y1+1, x2-1, y1+strip+1, r=7*s, fill=col, outline="")

        fs_name = max(6, int(8 * s))
        fs_pct  = max(8, int(11 * s))
        fs_occ  = max(5, int(7 * s))

        # Bar name
        c.create_text(sx, y1 + strip + max(10, 12*s),
                      text=bar.get("name", ""),
                      font=("Helvetica", fs_name, "bold"),
                      fill=COL_TXT, width=int(cw - 10))

        # Percentage
        c.create_text(sx, sy + max(1, 3*s),
                      text=f"{pct}%",
                      font=("Courier", fs_pct, "bold"),
                      fill=col)

        # Status
        c.create_text(sx, y2 - max(10, 13*s),
                      text=OCC_LABEL.get(occ, occ).upper(),
                      font=("Courier", fs_occ),
                      fill=COL_TXT3)

        # Progress bar
        pb_y  = y2 - max(4, 5*s)
        pb_h  = max(2, int(3*s))
        pad_x = max(7, 9*s)
        bx1, bx2 = x1+pad_x, x2-pad_x
        fill_x = bx1 + (bx2-bx1) * pct / 100
        c.create_rectangle(bx1, pb_y, bx2, pb_y+pb_h, fill=COL_GRID, outline="")
        if fill_x > bx1:
            c.create_rectangle(bx1, pb_y, fill_x, pb_y+pb_h, fill=col, outline="")

    # ──────────────────────────────────────────────────────────────────────────
    # Sidebar list
    # ──────────────────────────────────────────────────────────────────────────

    def _sorted_bars(self) -> list[dict]:
        bars = list(self._visible_bars())
        if self._sort_mode == "crowded":
            bars.sort(key=lambda b: b.get("occupancy_pct", 0), reverse=True)
        elif self._sort_mode == "alpha":
            bars.sort(key=lambda b: b.get("name", "").lower())
        else:
            bars.sort(key=lambda b: (b.get("district", ""), b.get("name", "").lower()))
        return bars

    def _populate_sidebar(self):
        for w in self._li.winfo_children():
            w.destroy()

        bars = self._sorted_bars()
        if not bars:
            tk.Label(self._li, text="No bars",
                     font=("Courier", 9), bg=BG_PANEL, fg=COL_TXT3,
                     pady=20).pack()
            return

        current_dist = None
        for bar in bars:
            dist = bar.get("district", "")
            if self._sort_mode == "district" and dist != current_dist:
                current_dist = dist
                self._make_dist_header(dist)
            self._make_bar_row(bar)

        self._li.update_idletasks()
        self._list_cv.configure(scrollregion=self._list_cv.bbox("all"))

    def _make_dist_header(self, dist: str):
        meta = self._dist_meta(dist)
        col  = meta["label"]
        hdr  = tk.Frame(self._li, bg=_blend(BG_PANEL, col, 0.07), pady=3)
        hdr.pack(fill=tk.X, pady=(8, 0))
        tk.Label(hdr, text=f"  {dist.upper()}",
                 font=("Courier", 7, "bold"),
                 bg=_blend(BG_PANEL, col, 0.07), fg=col).pack(side=tk.LEFT)
        tk.Button(
            hdr, text="⊕ Zoom",
            font=("Courier", 6),
            bg=_blend(BG_PANEL, col, 0.07), fg=col,
            relief="flat", bd=0, cursor="hand2",
            command=lambda d=dist: self._set_filter(d),
        ).pack(side=tk.RIGHT, padx=8)

    def _make_bar_row(self, bar: dict):
        occ = bar.get("occupancy", "empty")
        col = OCC_COLOR.get(occ, COL_GREEN)
        pct = bar.get("occupancy_pct", 0)

        outer = tk.Frame(self._li, bg=BG_PANEL, pady=2)
        outer.pack(fill=tk.X, padx=6)

        card = tk.Frame(outer, bg=BG_CARD, padx=8, pady=6,
                        highlightbackground=COL_BORDER, highlightthickness=1)
        card.pack(fill=tk.X)

        # Left colour stripe
        stripe = tk.Frame(card, bg=col, width=3)
        stripe.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 8))

        body = tk.Frame(card, bg=BG_CARD)
        body.pack(fill=tk.BOTH, expand=True)

        # Row 1: name + pct badge
        r1 = tk.Frame(body, bg=BG_CARD)
        r1.pack(fill=tk.X)
        tk.Label(r1, text=bar.get("name", ""),
                 font=("Helvetica", 8, "bold"),
                 bg=BG_CARD, fg=COL_TXT, anchor="w").pack(side=tk.LEFT)
        badge = tk.Label(r1, text=f" {pct}% ",
                         font=("Courier", 7, "bold"),
                         bg=_blend(BG_CARD, col, 0.35), fg=col)
        badge.pack(side=tk.RIGHT)

        # Row 2: status + capacity info
        r2 = tk.Frame(body, bg=BG_CARD)
        r2.pack(fill=tk.X, pady=(2, 3))
        trend     = "▲" if pct >= 70 else ("▼" if pct <= 20 else "─")
        trend_col = COL_RED if pct >= 70 else (COL_GREEN if pct <= 20 else COL_YELLOW)
        people = bar.get("people_count", "—")
        cap    = bar.get("capacity", "—")
        tk.Label(r2, text=OCC_LABEL.get(occ, occ),
                 font=("Courier", 7), bg=BG_CARD, fg=COL_TXT2).pack(side=tk.LEFT)
        tk.Label(r2, text=f"{people}/{cap}",
                 font=("Courier", 7), bg=BG_CARD, fg=COL_TXT3).pack(side=tk.LEFT, padx=6)
        tk.Label(r2, text=trend, font=("Helvetica", 8, "bold"),
                 bg=BG_CARD, fg=trend_col).pack(side=tk.RIGHT)

        # Mini progress bar
        pb = tk.Canvas(body, height=4, bg=COL_GRID, highlightthickness=0, bd=0)
        pb.pack(fill=tk.X)

        def _draw_pb(event, cv=pb, p=pct, c=col):
            cv.delete("all")
            w2, h2 = event.width, event.height
            cv.create_rectangle(0, 0, w2, h2, fill=COL_GRID, outline="")
            fw = max(1, int(w2 * p / 100))
            cv.create_rectangle(0, 0, fw, h2, fill=c, outline="")

        pb.bind("<Configure>", _draw_pb)

        # Hover effect + click to zoom
        def _hover_in(e, f=card, c=col):
            f.config(highlightbackground=c)
        def _hover_out(e, f=card):
            f.config(highlightbackground=COL_BORDER)

        for w in (outer, card, stripe, body, r1, r2, pb, badge):
            w.bind("<Button-1>",  lambda e, b=bar: self._jump_to_bar(b))
            w.bind("<Enter>",     _hover_in)
            w.bind("<Leave>",     _hover_out)

    # ──────────────────────────────────────────────────────────────────────────
    # Navigation
    # ──────────────────────────────────────────────────────────────────────────

    def _jump_to_district(self, dist: str):
        self._set_filter(dist if self._active_filter != dist else None)

    def _jump_to_bar(self, bar: dict):
        # Find this bar in _laid_out and pan to it
        for b in self._laid_out:
            if b.get("bar_id") == bar.get("bar_id"):
                self._animated_pan_to(b["_cx"], b["_cy"], zoom=self._zoom)
                return
        # Otherwise zoom to district
        dist = bar.get("district")
        if dist:
            self._set_filter(dist)

    def _animated_pan_to(self, twx: float, twy: float,
                          zoom: float = 1.4, steps: int = 22):
        cx, cy = self._canvas_w / 2, self._canvas_h / 2
        tpx = cx - (twx - cx) * zoom
        tpy = cy - (twy - cy) * zoom
        spx, spy, sz = self._pan_x, self._pan_y, self._zoom

        def step(i):
            t = i / steps
            t = t * t * (3 - 2 * t)
            self._pan_x = spx + (tpx - spx) * t
            self._pan_y = spy + (tpy - spy) * t
            self._zoom  = sz  + (zoom - sz)  * t
            self._relayout()
            self._draw_map()
            if i < steps:
                self.after(14, lambda: step(i + 1))

        step(1)

    # ──────────────────────────────────────────────────────────────────────────
    # Animation loops
    # ──────────────────────────────────────────────────────────────────────────

    def _do_pulse(self):
        self._pulse = (self._pulse + 0.022) % 1.0
        self._draw_map()
        self.after(self.PULSE_MS, self._do_pulse)

    def _do_countdown(self):
        total = REFRESH_MS // 1000
        frac  = max(0.0, self._countdown / total)
        self._hdr_arc.itemconfig(self._arc_item, extent=max(1, int(360 * frac)))
        self._countdown_lbl.config(text=str(max(0, self._countdown)))

        if self._countdown <= 0:
            self._full_refresh()
            self._countdown = total
        else:
            self._countdown -= 1

        self.after(1000, self._do_countdown)

    # ──────────────────────────────────────────────────────────────────────────
    # Lifecycle
    # ──────────────────────────────────────────────────────────────────────────

    def on_show(self):
        self._full_refresh()

    def on_back_clicked(self):
        self.controller.nav.go_back(fallback="Customer")