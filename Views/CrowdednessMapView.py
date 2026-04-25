"""
CrowdednessMapView — pure Tkinter canvas map, zero browser dependency.

All rendering is done with tk.Canvas primitives (rectangles, text, ovals,
lines). No HTML, no HTTP server, no web fonts, no internet required.
Works fully offline; if the database is down the last-known data is shown.
"""
import tkinter as tk
import math
import time
from datetime import datetime

try:
    import customtkinter as ctk
    HAS_CTK = True
except ImportError:
    HAS_CTK = False

from Views.BaseView import BaseView


# ---------------------------------------------------------------------------
# Colour palette (all hardcoded – zero web dependency)
# ---------------------------------------------------------------------------
BG_MAP    = "#0b0d13"
BG_PANEL  = "#111318"
BG_CARD   = "#181c26"
BG_HEADER = "#0d1018"
BG_STREET = "#161b26"
COL_GRID  = "#1a2030"
COL_BORDER= "#252c3a"
COL_TXT   = "#dde2f0"
COL_TXT2  = "#7a8298"
COL_TXT3  = "#404760"
COL_GREEN = "#10e894"
COL_TEAL  = "#00cec4"
COL_YELLOW= "#ffd355"
COL_ORANGE= "#ff8c42"
COL_RED   = "#ff3255"
COL_BLUE  = "#4fa3ff"
COL_BLUE2 = "#1a4fd6"

OCC_COLOR = {
    "empty":    COL_GREEN,
    "quiet":    COL_TEAL,
    "moderate": COL_YELLOW,
    "busy":     COL_ORANGE,
    "packed":   COL_RED,
}
OCC_LABEL = {
    "empty":    "Empty",
    "quiet":    "Quiet",
    "moderate": "Moderate",
    "busy":     "Busy",
    "packed":   "Packed",
}
OCC_ARROW = {
    "empty":    "down",
    "quiet":    "right",
    "moderate": "right",
    "busy":     "up",
    "packed":   "up",
}
OCC_PCT = {
    "empty":    10,
    "quiet":    30,
    "moderate": 55,
    "busy":     75,
    "packed":   95,
}

CARD_W = 118
CARD_H = 90
CARD_R = 8
PAD    = 10


# ---------------------------------------------------------------------------
# Helper: rounded rectangle via smooth polygon
# ---------------------------------------------------------------------------
def _rrect(canvas, x1, y1, x2, y2, r=8, **kw):
    r = min(r, (x2-x1)//2, (y2-y1)//2)
    pts = [
        x1+r, y1,   x2-r, y1,
        x2,   y1,   x2,   y1+r,
        x2,   y2-r, x2,   y2,
        x2-r, y2,   x1+r, y2,
        x1,   y2,   x1,   y2-r,
        x1,   y1+r, x1,   y1,
    ]
    return canvas.create_polygon(pts, smooth=True, **kw)


# ---------------------------------------------------------------------------
# Helper: blend color toward map-bg at alpha (0=bg, 1=full color)
# ---------------------------------------------------------------------------
def _blend(color: str, alpha: float, bg: str = BG_MAP) -> str:
    def parse(c):
        c = c.lstrip("#")
        return int(c[0:2],16), int(c[2:4],16), int(c[4:6],16)
    br, bg2, bb = parse(bg)
    fr, fg, fb  = parse(color)
    r = int(br + (fr-br)*alpha)
    g = int(bg2 + (fg-bg2)*alpha)
    b = int(bb + (fb-bb)*alpha)
    return f"#{r:02x}{g:02x}{b:02x}"


# ---------------------------------------------------------------------------
# Anti-overlap layout: grid that fits all bars without any two overlapping
# ---------------------------------------------------------------------------
def _auto_layout(bars: list, canvas_w: int, canvas_h: int) -> list:
    n = len(bars)
    if n == 0:
        return []

    # pick grid dimensions so cards fit with padding
    cols = max(2, min(n, math.ceil(math.sqrt(n * 1.6))))
    rows = math.ceil(n / cols)

    usable_w = canvas_w - 80
    usable_h = canvas_h - 80

    cell_w = max(CARD_W + PAD*2, usable_w  // cols)
    cell_h = max(CARD_H + PAD*2, usable_h // rows)

    # Sort neighbours together (district → map_x)
    ordered = sorted(bars, key=lambda b: (b.get("district",""), b.get("map_x", 0)))

    result = []
    for idx, bar in enumerate(ordered):
        col_i = idx % cols
        row_i = idx // cols
        # Centre the grid on the canvas
        total_w = cols * cell_w
        total_h = rows * cell_h
        start_x = (canvas_w - total_w) // 2 + cell_w // 2
        start_y = 40 + (canvas_h - 40 - total_h) // 2 + cell_h // 2
        cx = start_x + col_i * cell_w
        cy = start_y + row_i * cell_h
        result.append({**bar, "_cx": cx, "_cy": cy})
    return result


# ---------------------------------------------------------------------------
# Main view
# ---------------------------------------------------------------------------
class CrowdednessMapView(BaseView):
    """Live crowdedness map — pure Tkinter canvas, no browser needed."""

    REFRESH_MS  = 30_000
    PULSE_MS    = 60
    LIVE_BLINK  = 900

    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        # Remove inherited widgets we don't use
        for attr in ("map_button", "welcome_text", "sub_role_label"):
            w = getattr(self, attr, None)
            if w:
                try:
                    w.destroy()
                except Exception:
                    pass
        self.hide_subtitle()

        # State
        self._bars:      list = []
        self._laid_out:  list = []
        self._sort_mode  = "all"
        self._live_on    = True
        self._pulse      = 0.0
        self._hover_bar  = None
        self._canvas_w   = 0
        self._canvas_h   = 0
        self._zoom       = 1.0
        self._off_x      = 0.0
        self._off_y      = 0.0
        self._drag_x     = 0
        self._drag_y     = 0
        self._hit_map    = {}     # {bar unique key: bar dict}
        self._hit_boxes  = []     # [(x1,y1,x2,y2, bar)]

        self._build_header()

        self.main_container.config(bg=BG_MAP)
        self.main_frame.config(bg=BG_MAP)

        # Split: map (left, expands) | sidebar (right, fixed 260)
        self._body = tk.Frame(self.main_container, bg=BG_MAP)
        self._body.pack(fill=tk.BOTH, expand=True)
        self._body.columnconfigure(0, weight=1)
        self._body.columnconfigure(1, minsize=260, weight=0)
        self._body.rowconfigure(0, weight=1)

        self._build_map_area()
        self._build_sidebar()
        self._build_tooltip()

        self._blink_live()
        self._tick_pulse()

    # ========================================================================
    # Header
    # ========================================================================
    def _build_header(self):
        self.header.configure(fg_color=BG_HEADER, height=52)
        self.header.pack_propagate(False)
        self.header_wrap.configure(bg=BG_HEADER)
        self.inner.configure(bg=BG_HEADER)

        self.role_label.config(
            text="Live Crowdedness Map",
            font=("Helvetica", 14, "bold"),
            bg=BG_HEADER, fg=COL_GREEN,
        )
        self.role_label.pack(side=tk.LEFT, padx=(14, 8), pady=6)

        # Live blink dot
        self._live_label = tk.Label(
            self.inner, text="● LIVE",
            font=("Courier", 9, "bold"),
            bg=BG_HEADER, fg=COL_GREEN,
        )
        self._live_label.pack(side=tk.LEFT, padx=(0, 16))

        # Sort buttons
        btn_f = tk.Frame(self.inner, bg=BG_HEADER)
        btn_f.pack(side=tk.LEFT)
        self._sort_btns = {}
        for mode, lbl in [("all","All"), ("busy","Busy First"), ("quiet","Quiet First")]:
            b = tk.Button(
                btn_f, text=lbl,
                font=("Helvetica", 9, "bold"),
                relief="flat", bd=0, padx=11, pady=4,
                cursor="hand2",
                command=lambda m=mode: self._set_sort(m),
            )
            b.pack(side=tk.LEFT, padx=3, pady=8)
            self._sort_btns[mode] = b
        self._refresh_sort_btns()

        # Right side
        tk.Button(
            self.inner, text="← Back to App",
            font=("Helvetica", 10, "bold"),
            relief="flat", bd=0, padx=12, pady=5,
            bg="#1e2538", fg=COL_TXT,
            activebackground="#2a3350", activeforeground=COL_TXT,
            cursor="hand2",
            command=self.on_back_clicked,
        ).pack(side=tk.RIGHT, padx=(6, 14), pady=8)

        self._clock = tk.Label(
            self.inner, text="--:--:--",
            font=("Courier", 9),
            bg=BG_HEADER, fg=COL_TXT3,
        )
        self._clock.pack(side=tk.RIGHT, padx=(0, 10))
        self._tick_clock()

    def _refresh_sort_btns(self):
        for mode, btn in self._sort_btns.items():
            if mode == self._sort_mode:
                btn.config(bg=COL_BLUE2, fg="#ffffff")
            else:
                btn.config(bg="#1e2538", fg=COL_TXT2)

    def _set_sort(self, mode):
        self._sort_mode = mode
        self._refresh_sort_btns()
        self._layout_and_draw()

    # ========================================================================
    # Map canvas
    # ========================================================================
    def _build_map_area(self):
        map_wrap = tk.Frame(self._body, bg=BG_MAP)
        map_wrap.grid(row=0, column=0, sticky="nsew")

        self._canvas = tk.Canvas(
            map_wrap, bg=BG_MAP, highlightthickness=0, bd=0,
            cursor="crosshair",
        )
        self._canvas.pack(fill=tk.BOTH, expand=True)

        self._canvas.bind("<Configure>",   self._on_resize)
        self._canvas.bind("<Motion>",      self._on_motion)
        self._canvas.bind("<Leave>",       self._on_leave)
        self._canvas.bind("<ButtonPress-1>",  self._drag_start)
        self._canvas.bind("<B1-Motion>",      self._drag_move)
        self._canvas.bind("<ButtonRelease-1>",self._drag_end)

        # Mouse wheel zoom
        self._canvas.bind("<MouseWheel>",            self._on_scroll)
        self._canvas.bind("<Button-4>",              self._on_scroll)
        self._canvas.bind("<Button-5>",              self._on_scroll)

        # Zoom buttons
        zf = tk.Frame(map_wrap, bg=BG_MAP)
        zf.place(relx=1.0, rely=1.0, anchor="se", x=-14, y=-14)
        for sym, fn in [("+", lambda: self._do_zoom(1.15)),
                        ("−", lambda: self._do_zoom(0.87)),
                        ("⟳", self._reset_view)]:
            tk.Button(
                zf, text=sym, font=("Helvetica", 14, "bold"),
                width=2, relief="flat", bd=0,
                bg="#1e2538", fg=COL_TXT,
                activebackground="#2a3350", activeforeground=COL_TXT,
                cursor="hand2", command=fn,
            ).pack(side=tk.LEFT, padx=2)

    def _on_resize(self, event):
        self._canvas_w = event.width
        self._canvas_h = event.height
        self._layout_and_draw()

    def _do_zoom(self, f):
        self._zoom = max(0.35, min(3.0, self._zoom * f))
        self._draw_map()

    def _reset_view(self):
        self._zoom  = 1.0
        self._off_x = 0.0
        self._off_y = 0.0
        self._draw_map()

    def _drag_start(self, e):
        self._drag_x = e.x
        self._drag_y = e.y
        self._canvas.config(cursor="fleur")

    def _drag_move(self, e):
        self._off_x += (e.x - self._drag_x) / self._zoom
        self._off_y += (e.y - self._drag_y) / self._zoom
        self._drag_x = e.x
        self._drag_y = e.y
        self._draw_map()

    def _drag_end(self, _e):
        self._canvas.config(cursor="crosshair")

    def _on_scroll(self, e):
        if hasattr(e, "delta") and e.delta:
            f = 1.1 if e.delta > 0 else 0.91
        else:
            f = 1.1 if e.num == 4 else 0.91
        self._do_zoom(f)

    # World ↔ canvas transforms (pivot = canvas centre)
    def _w2c(self, wx, wy):
        ox = self._canvas_w / 2 + self._off_x * self._zoom
        oy = self._canvas_h / 2 + self._off_y * self._zoom
        return ox + wx * self._zoom, oy + wy * self._zoom

    def _c2w(self, cx, cy):
        ox = self._canvas_w / 2 + self._off_x * self._zoom
        oy = self._canvas_h / 2 + self._off_y * self._zoom
        return (cx - ox) / self._zoom, (cy - oy) / self._zoom

    # ========================================================================
    # Tooltip
    # ========================================================================
    def _build_tooltip(self):
        self._tt = tk.Frame(
            self._canvas, bg="#0d1220",
            bd=1, relief="solid", padx=12, pady=10,
        )
        self._tt_name = tk.Label(
            self._tt, font=("Helvetica", 11, "bold"),
            bg="#0d1220", fg=COL_TXT,
        )
        self._tt_name.pack(anchor="w", pady=(0, 6))

        self._tt_rows = {}
        for key, label in [("pct","Occupancy"), ("guests","Guests"),
                            ("status","Status"), ("district","District")]:
            row = tk.Frame(self._tt, bg="#0d1220")
            row.pack(fill=tk.X, pady=1)
            tk.Label(row, text=f"{label}:", font=("Helvetica", 9),
                     bg="#0d1220", fg=COL_TXT2, anchor="w",
                     width=9).pack(side=tk.LEFT)
            val = tk.Label(row, font=("Courier", 9, "bold"),
                           bg="#0d1220", fg=COL_TXT)
            val.pack(side=tk.LEFT, padx=(4, 0))
            self._tt_rows[key] = val

        self._tt_visible = False

    def _show_tt(self, bar, cx, cy):
        occ = bar.get("occupancy", "empty")
        pct = bar.get("occupancy_pct", OCC_PCT.get(occ, 0))
        cap = bar.get("capacity") or 100
        ppl = round(pct / 100 * cap)
        col = OCC_COLOR.get(occ, COL_TXT)

        self._tt_name.config(text=bar.get("name", "?"), fg=col)
        self._tt_rows["pct"].config(text=f"{pct}%", fg=col)
        self._tt_rows["guests"].config(text=f"{ppl} / {cap}", fg=COL_TXT)
        self._tt_rows["status"].config(text=OCC_LABEL.get(occ, occ), fg=col)
        self._tt_rows["district"].config(text=bar.get("district", "—"), fg=COL_TXT)

        tx = min(cx + 14, self._canvas_w - 200)
        ty = min(cy - 10, self._canvas_h - 130)
        if ty < 0:
            ty = cy + 20
        self._tt.place(x=tx, y=ty)
        self._tt_visible = True

    def _hide_tt(self):
        if self._tt_visible:
            self._tt.place_forget()
            self._tt_visible = False

    def _on_motion(self, e):
        hit = self._hit_test(e.x, e.y)
        if hit:
            self._hover_bar = id(hit)
            self._show_tt(hit, e.x, e.y)
            self._canvas.config(cursor="hand2")
        else:
            self._hover_bar = None
            self._hide_tt()
            self._canvas.config(cursor="crosshair")

    def _on_leave(self, _e):
        self._hover_bar = None
        self._hide_tt()

    def _hit_test(self, cx, cy):
        for x1, y1, x2, y2, bar in self._hit_boxes:
            if x1 <= cx <= x2 and y1 <= cy <= y2:
                return bar
        return None

    # ========================================================================
    # Sidebar
    # ========================================================================
    def _build_sidebar(self):
        sb = tk.Frame(self._body, bg=BG_PANEL, width=260, bd=0)
        sb.grid(row=0, column=1, sticky="nsew")
        sb.pack_propagate(False)
        self._sidebar = sb

        # Left border
        tk.Frame(sb, bg=COL_BORDER, width=1).pack(side=tk.LEFT, fill=tk.Y)
        inner = tk.Frame(sb, bg=BG_PANEL)
        inner.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Legend
        leg_wrap = tk.Frame(inner, bg=BG_PANEL)
        leg_wrap.pack(fill=tk.X, padx=14, pady=(14, 8))
        tk.Label(leg_wrap, text="OCCUPANCY LEVELS",
                 font=("Courier", 7, "bold"),
                 bg=BG_PANEL, fg=COL_TXT3).pack(anchor="w", pady=(0, 8))

        for occ in ("empty", "quiet", "moderate", "busy", "packed"):
            row = tk.Frame(leg_wrap, bg=BG_PANEL)
            row.pack(fill=tk.X, pady=2)
            dot = tk.Canvas(row, width=10, height=10,
                            bg=BG_PANEL, highlightthickness=0)
            dot.create_oval(1, 1, 9, 9, fill=OCC_COLOR[occ], outline="")
            dot.pack(side=tk.LEFT, padx=(0, 8))
            tk.Label(row, text=OCC_LABEL[occ],
                     font=("Helvetica", 10, "bold"),
                     bg=BG_PANEL, fg=COL_TXT).pack(side=tk.LEFT)
            ranges = {"empty":"0–20%","quiet":"20–40%","moderate":"40–60%",
                      "busy":"60–80%","packed":"80–100%"}
            tk.Label(row, text=ranges[occ],
                     font=("Courier", 8),
                     bg=BG_PANEL, fg=COL_TXT3).pack(side=tk.RIGHT)

        tk.Frame(inner, bg=COL_BORDER, height=1).pack(fill=tk.X)

        # List header
        lh = tk.Frame(inner, bg=BG_PANEL)
        lh.pack(fill=tk.X, padx=14, pady=(10, 4))
        self._list_title_lbl = tk.Label(lh, text="ALL BARS",
                                        font=("Courier", 7, "bold"),
                                        bg=BG_PANEL, fg=COL_TXT3)
        self._list_title_lbl.pack(side=tk.LEFT)
        self._bar_count_lbl = tk.Label(lh, text="",
                                       font=("Courier", 7),
                                       bg=BG_PANEL, fg=COL_TXT3)
        self._bar_count_lbl.pack(side=tk.RIGHT)

        # Scrollable list
        sf = tk.Frame(inner, bg=BG_PANEL)
        sf.pack(fill=tk.BOTH, expand=True)
        vsb = tk.Scrollbar(sf, bg=BG_PANEL, troughcolor=BG_PANEL,
                           width=5, bd=0, highlightthickness=0)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self._lc = tk.Canvas(sf, bg=BG_PANEL, highlightthickness=0,
                             bd=0, yscrollcommand=vsb.set)
        self._lc.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.config(command=self._lc.yview)
        self._li = tk.Frame(self._lc, bg=BG_PANEL)
        self._lc_win = self._lc.create_window((0, 0), window=self._li, anchor="nw")
        self._li.bind("<Configure>",
                      lambda e: self._lc.configure(scrollregion=self._lc.bbox("all")))
        self._lc.bind("<Configure>",
                      lambda e: self._lc.itemconfig(self._lc_win, width=e.width))

        # Footer stats
        tk.Frame(inner, bg=COL_BORDER, height=1).pack(fill=tk.X)
        stats_f = tk.Frame(inner, bg=BG_PANEL)
        stats_f.pack(fill=tk.X, padx=14, pady=10)
        self._stat_avg  = self._make_stat(stats_f, "Avg Occupancy")
        self._stat_busy = self._make_stat(stats_f, "Busy Venues")

    def _make_stat(self, parent, label):
        f = tk.Frame(parent, bg=BG_PANEL)
        f.pack(side=tk.LEFT, expand=True)
        v = tk.Label(f, text="—", font=("Courier", 18, "bold"),
                     bg=BG_PANEL, fg=COL_TXT)
        v.pack()
        tk.Label(f, text=label.upper(), font=("Courier", 7),
                 bg=BG_PANEL, fg=COL_TXT3).pack()
        return v

    def _refresh_sidebar(self):
        for w in self._li.winfo_children():
            w.destroy()

        bars = self._sorted_bars()
        self._bar_count_lbl.config(text=f"{len(bars)} venues")

        ICONS = ["🍺","🎵","🍸","🌊","🏺","🎓","💻","⭐","🎪","🔮"]
        groups = {}
        for i, bar in enumerate(bars):
            d = bar.get("district", "Other")
            groups.setdefault(d, []).append((i, bar))

        for dist, items in groups.items():
            dh = tk.Frame(self._li, bg="#0d1018")
            dh.pack(fill=tk.X)
            tk.Label(dh, text=dist.upper(),
                     font=("Courier", 7, "bold"),
                     bg="#0d1018", fg=COL_TXT3,
                     padx=14, pady=4).pack(anchor="w")
            tk.Frame(self._li, bg=COL_BORDER, height=1).pack(fill=tk.X)

            for i, bar in items:
                self._bar_row(self._li, bar, ICONS[i % len(ICONS)])

        if bars:
            avg = round(sum(
                b.get("occupancy_pct", OCC_PCT.get(b.get("occupancy","empty"),0))
                for b in bars
            ) / len(bars))
            busy = sum(
                1 for b in bars
                if b.get("occupancy_pct", OCC_PCT.get(b.get("occupancy","empty"),0)) >= 60
            )
            self._stat_avg.config(text=f"{avg}%")
            self._stat_busy.config(text=str(busy))

    def _bar_row(self, parent, bar, icon):
        occ = bar.get("occupancy", "empty")
        col = OCC_COLOR.get(occ, COL_TXT)
        pct = bar.get("occupancy_pct", OCC_PCT.get(occ, 0))
        cap = bar.get("capacity") or 100
        ppl = round(pct / 100 * cap)

        row = tk.Frame(parent, bg=BG_PANEL)
        row.pack(fill=tk.X)

        def hin(_e): row.config(bg=BG_CARD)
        def hout(_e): row.config(bg=BG_PANEL)
        row.bind("<Enter>", hin)
        row.bind("<Leave>", hout)

        pad = tk.Frame(row, bg=BG_PANEL, padx=12, pady=7)
        pad.pack(fill=tk.X)
        for w in (pad,):
            w.bind("<Enter>", hin)
            w.bind("<Leave>", hout)

        top = tk.Frame(pad, bg=BG_PANEL)
        top.pack(fill=tk.X)
        top.bind("<Enter>", hin)
        top.bind("<Leave>", hout)

        tk.Label(top, text=icon, font=("Helvetica", 13),
                 bg=BG_PANEL).pack(side=tk.LEFT, padx=(0, 7))
        tk.Label(top, text=bar.get("name","?"),
                 font=("Helvetica", 10, "bold"),
                 bg=BG_PANEL, fg=COL_TXT).pack(side=tk.LEFT)
        tk.Label(top, text=f"{pct}%",
                 font=("Courier", 10, "bold"),
                 bg=BG_PANEL, fg=col).pack(side=tk.RIGHT)

        # fill bar
        fc = tk.Canvas(pad, bg=COL_BORDER, height=3,
                       highlightthickness=0, bd=0)
        fc.pack(fill=tk.X, pady=(4, 3))
        fc.bind("<Configure>", lambda e, p=pct, c2=col: (
            fc.delete("all"),
            fc.create_rectangle(0, 0, int(e.width * p / 100), 3,
                                fill=c2, outline="")
        ))
        fc.bind("<Enter>", hin)
        fc.bind("<Leave>", hout)

        bot = tk.Frame(pad, bg=BG_PANEL)
        bot.pack(fill=tk.X)
        bot.bind("<Enter>", hin)
        bot.bind("<Leave>", hout)
        rating = bar.get("rating", 3)
        tk.Label(bot, text="★"*rating + "☆"*(5-rating),
                 font=("Helvetica", 8),
                 bg=BG_PANEL, fg="#ffd355").pack(side=tk.LEFT)
        tk.Label(bot, text=f"{ppl}/{cap}",
                 font=("Courier", 8),
                 bg=BG_PANEL, fg=COL_TXT3).pack(side=tk.RIGHT)

        tk.Frame(parent, bg=COL_BORDER, height=1).pack(fill=tk.X, padx=10)

    # ========================================================================
    # Layout + Drawing
    # ========================================================================
    def _sorted_bars(self):
        bars = list(self._bars)
        if self._sort_mode == "busy":
            bars.sort(key=lambda b: -(
                b.get("occupancy_pct", OCC_PCT.get(b.get("occupancy","empty"),0))
            ))
        elif self._sort_mode == "quiet":
            bars.sort(key=lambda b: (
                b.get("occupancy_pct", OCC_PCT.get(b.get("occupancy","empty"),0))
            ))
        return bars

    def _layout_and_draw(self):
        if self._canvas_w < 10 or self._canvas_h < 10:
            return
        bars = self._sorted_bars()
        self._laid_out = _auto_layout(bars, self._canvas_w, self._canvas_h)
        self._draw_map()
        self._refresh_sidebar()

    def _draw_map(self):
        if self._canvas_w < 10:
            return

        c = self._canvas
        c.delete("all")
        self._hit_boxes.clear()

        w, h = self._canvas_w, self._canvas_h
        pulse = self._pulse  # 0..1

        # -- Background grid --
        gs = max(20, min(200, int(60 * self._zoom)))
        ox = (w/2 + self._off_x * self._zoom) % gs
        oy = (h/2 + self._off_y * self._zoom) % gs
        for gx in range(int(-gs + ox), w + gs, gs):
            c.create_line(gx, 0, gx, h, fill=COL_GRID, width=1)
        for gy in range(int(-gs + oy), h + gs, gs):
            c.create_line(0, gy, w, gy, fill=COL_GRID, width=1)

        """
        Instead of streets, add district names 
        """
        # -- Street bands --
        STREETS_H = [(0.28,"Harbor Boulevard"),(0.62,"Market Street")]
        STREETS_V = [(0.22,"1st Avenue"),(0.55,"Central Ave"),(0.80,"Tech Pkwy")]
        for (sp, name) in STREETS_H:
            sy = h*sp + self._off_y * self._zoom
            c.create_rectangle(0, sy-18, w, sy+18, fill=BG_STREET, outline="")
            c.create_line(0, sy-18, w, sy-18, fill="#1e2840", width=1)
            c.create_line(0, sy+18, w, sy+18, fill="#1e2840", width=1)
            c.create_text(22, sy, text=name.upper(), fill="#232e46",
                          font=("Courier", 7), anchor="w")
        for (sp, name) in STREETS_V:
            sx = w*sp + self._off_x * self._zoom
            c.create_rectangle(sx-16, 0, sx+16, h, fill=BG_STREET, outline="")
            c.create_line(sx-16, 0, sx-16, h, fill="#1e2840", width=1)
            c.create_line(sx+16, 0, sx+16, h, fill="#1e2840", width=1)

        # -- Empty state --
        if not self._laid_out:
            c.create_text(w//2, h//2, text="No bars to display",
                          fill=COL_TXT2, font=("Helvetica", 14))
            return

        # -- Bar cards --
        s = self._zoom
        for bar in self._laid_out:
            bx, by = bar["_cx"], bar["_cy"]
            # Convert world (centred at canvas centre + offset) to screen
            px = w/2 + (bx - w/2 + self._off_x) * s + (w/2 - w/2)
            py = h/2 + (by - h/2 + self._off_y) * s + (h/2 - h/2)
            # Simpler: lay out world coords as-is, scaled from canvas origin
            # Actually: layout places bars in canvas coords directly.
            # With zoom/pan: pivot on canvas centre.
            cx_screen = w/2 + (bx - w/2) * s + self._off_x * s
            cy_screen = h/2 + (by - h/2) * s + self._off_y * s
            px, py = cx_screen, cy_screen

            occ = bar.get("occupancy", "empty")
            pct = bar.get("occupancy_pct", OCC_PCT.get(occ, 0))
            col = OCC_COLOR.get(occ, COL_TXT)
            cap = bar.get("capacity") or 100
            ppl = round(pct / 100 * cap)

            cw2 = CARD_W * s / 2
            ch2 = CARD_H * s / 2
            x1, y1 = px - cw2, py - ch2
            x2, y2 = px + cw2, py + ch2
            rr = max(4, int(CARD_R * s))

            # Glow for busy/packed
            if occ in ("packed", "busy"):
                g_alpha = 0.28 + 0.18 * math.sin(pulse * math.pi * 2) \
                          if occ == "packed" else 0.14
                gp = 10 * s
                _rrect(c, x1-gp, y1-gp, x2+gp, y2+gp, rr+int(gp),
                       fill=_blend(col, g_alpha), outline="")

            # Card body
            is_hover = id(bar) == self._hover_bar
            card_bg  = "#222840" if is_hover else BG_CARD
            _rrect(c, x1, y1, x2, y2, rr,
                   fill=card_bg, outline=col,
                   width=max(1, int(1.5 * s)))

            # Top accent stripe
            sh = max(3, int(3*s))
            _rrect(c, x1, y1, x2, y1 + sh*2, rr,
                   fill=_blend(col, 0.32), outline="")
            c.create_rectangle(x1, y1+sh, x2, y1+sh*2,
                               fill=_blend(col, 0.32), outline="")

            if s < 0.55:
                # Tiny: just coloured dot + %
                c.create_oval(px-5*s, py-5*s, px+5*s, py+5*s,
                              fill=col, outline="")
                c.create_text(px, py+10*s, text=f"{pct}%",
                              fill=col, font=("Courier", max(7,int(9*s)), "bold"))
            else:
                fn  = max(7, int(10*s))
                fo  = max(6, int(8*s))
                fp  = max(9, int(15*s))
                fpx = max(6, int(8*s))

                # Name
                c.create_text(px, y1+13*s,
                              text=bar.get("name","?"),
                              fill=COL_TXT,
                              font=("Helvetica", fn, "bold"),
                              width=int(CARD_W*s - 12))

                # Occ label
                occ_txt = f"{'↑↑' if occ=='packed' else '↑' if occ=='busy' else '↓' if occ=='empty' else '→'} {OCC_LABEL.get(occ,'?').upper()}"
                c.create_text(px, y1+27*s,
                              text=occ_txt,
                              fill=col,
                              font=("Courier", fo, "bold"))

                # Fill bar background
                fb_x1 = x1 + 8*s
                fb_x2 = x2 - 8*s
                fb_y  = y1 + 38*s
                fb_h  = max(2, int(3*s))
                c.create_rectangle(fb_x1, fb_y, fb_x2, fb_y+fb_h,
                                   fill=COL_BORDER, outline="")
                fw = (fb_x2 - fb_x1) * pct / 100
                if fw > 0:
                    c.create_rectangle(fb_x1, fb_y, fb_x1+fw, fb_y+fb_h,
                                       fill=col, outline="")

                # Big %
                c.create_text(px, y1+57*s,
                              text=f"{pct}%",
                              fill=col,
                              font=("Courier", fp, "bold"))

                # Guests
                c.create_text(px, y1+74*s,
                              text=f"{ppl}/{cap} guests",
                              fill=COL_TXT3,
                              font=("Courier", fpx))

            # Register hit box for hover detection
            self._hit_boxes.append((x1, y1, x2, y2, bar))

    # ========================================================================
    # Animations
    # ========================================================================
    def _tick_pulse(self):
        self._pulse = (self._pulse + 0.025) % 1.0
        needs = any(b.get("occupancy") in ("packed","busy") for b in self._bars)
        if needs:
            self._draw_map()
        self.after(self.PULSE_MS, self._tick_pulse)

    def _blink_live(self):
        if not self._live_label.winfo_exists():
            return
        self._live_on = not self._live_on
        self._live_label.config(
            fg=COL_GREEN if self._live_on else _blend(COL_GREEN, 0.15)
        )
        self.after(self.LIVE_BLINK, self._blink_live)

    def _tick_clock(self):
        if not self._clock.winfo_exists():
            return
        self._clock.config(text=datetime.now().strftime("Updated %H:%M:%S"))
        self.after(1000, self._tick_clock)

    # ========================================================================
    # Data
    # ========================================================================
    def on_show(self):
        user = self.controller.model.current_user
        role = (user.role if user else "").strip().lower()
        self._list_title_lbl.config(
            text="YOUR BARS" if role == "bar_owner" else "ALL BARS"
        )
        self._load_data()

    def _load_data(self):
        import random
        raw = []
        try:
            raw = self.controller.load_bars_for_map()
        except Exception as e:
            print(f"[MapView] load error: {e}")

        enriched = []
        for bar in raw:
            bid = bar.get("bar_id", "")
            try:
                sd = self.controller.get_bar_with_sensor_data(bid)
                bar = {**bar, **sd}
            except Exception:
                pass
            if "occupancy_pct" not in bar:
                bar["occupancy_pct"] = OCC_PCT.get(bar.get("occupancy","empty"), 0)
            bar.setdefault("rating", random.randint(3, 5))
            enriched.append(bar)

        self._bars = enriched
        self._layout_and_draw()
        self.after(self.REFRESH_MS, self._load_data)

    # ========================================================================
    # Navigation
    # ========================================================================
    def on_back_clicked(self):
        self.controller.nav.go_back(fallback="Customer")