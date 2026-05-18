import tkinter as tk
import math
import sys
import functools
import customtkinter as ctk
from datetime import datetime
from Views.BaseView import BaseView
from compat import (IS_MAC, CURSOR_HAND, CURSOR_RESIZE,
                    flat_btn, scroll_delta,
                    bind_mousewheel, bind_mousewheel_all, unbind_mousewheel_all)

# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------
BG_MAP= "#f0f4f8"
BG_PANEL= "#ffffff"
BG_CARD= "#ffffff"
BG_HDR= "#4da6ff"

COL_GRID = "#cbd5e0"
COL_BORDER = "#e2e8f0"
COL_TXT= "#2d3748"
COL_TXT2 = "#718096"
COL_TXT3= "#a0aec0"
COL_ACCENT = "#4da6ff"

COL_GREEN = "#10b981"
COL_TEAL = "#34d399"
COL_YELLOW= "#fbbf24"
COL_ORANGE= "#fb923c"
COL_RED = "#ef4444"

OCC_COLOR = {
    "empty":COL_GREEN,
    "quiet":COL_TEAL,
    "moderate":COL_YELLOW,
    "busy":COL_ORANGE,
    "packed":COL_RED,
}
OCC_LABEL = {
    "empty":"Empty",
    "quiet":"Quiet",
    "moderate": "Moderate",
    "busy":"Busy",
    "packed":"Packed",
}

STATUS_STR = {
    "empty":"Relaxed atmosphere",
    "quiet":"Light attendance",
    "moderate": "Steady crowd",
    "busy":"Getting crowded",
    "packed":"At capacity",
}

BADGE_STYLE = {
    "empty":("Normal",  COL_GREEN),
    "quiet":("Normal",  COL_TEAL),
    "moderate": ("Normal",  COL_YELLOW),
    "busy":("Warning", COL_ORANGE),
    "packed":("Alert",   COL_RED),
}

DIST_PALETTE = [
    ("#dbeafe", "#2563eb", "#bfdbfe"),
    ("#e0e7ff", "#4338ca", "#c7d2fe"),
    ("#fce7f3", "#be185d", "#fbcfe8"),
    ("#f1f5f9", "#475569", "#cbd5e1"),
    ("#f3e8ff", "#7c3aed", "#ddd6fe"),
    ("#cffafe", "#0e7490", "#a5f3fc"),
]

CARD_W = 72
CARD_H = 58
SIDEBAR_W = 240
REFRESH_MS = 30_000
OFFSCREEN_INDICATOR_INSET = 28
OFFSCREEN_HIDE_DIST = 520
OFFSCREEN_MAX_ICONS = 8

ZOOM_LABEL_THRESHOLD = 0.72
WORLD_MIN_X, WORLD_MAX_X = 0, 100
WORLD_MIN_Y, WORLD_MAX_Y = 0, 100

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _rrect(canvas, x1, y1, x2, y2, r=8, **kw):
    r = min(r, abs(x2 - x1) / 2.1, abs(y2 - y1) / 2.1)
    pts = [
        x1+r, y1,  x2-r, y1,  x2, y1,    x2, y1+r,
        x2,   y2-r, x2,  y2,  x2-r, y2,  x1+r, y2,
        x1,   y2,  x1,   y2-r, x1, y1+r, x1,   y1,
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


def _extract_streets(bars):
    streets: dict[str, list] = {}
    for bar in bars:
        addr = (bar.get("address") or "").strip()
        if not addr:
            continue
        parts = addr.split()
        name = " ".join(parts[1:]) if parts and parts[0].isdigit() else addr
        if not name:
            continue
        streets.setdefault(name, []).append(int(bar.get("map_y") or 50))
    result = [{"name": k, "avg_y": sum(v) / len(v)} for k, v in streets.items()]
    result.sort(key=lambda x: x["avg_y"])
    return result


def _world_to_screen(wx, wy, cw, ch, min_x, max_x, min_y, max_y,
                     zoom, pan_x, pan_y):
    span_x = max(max_x - min_x, 1)
    span_y = max(max_y - min_y, 1)
    pad_x, pad_y = cw * 0.08, ch * 0.08
    sx = pad_x + ((wx - min_x) / span_x) * (cw - 2 * pad_x)
    sy = pad_y + ((wy - min_y) / span_y) * (ch - 2 * pad_y)
    cx, cy = cw / 2, ch / 2
    return cx + (sx - cx) * zoom + pan_x, cy + (sy - cy) * zoom + pan_y


def _card_scale(_zoom: float) -> float:
    return 1.0


def _assign_positions(bars, cw, ch, coord_range, zoom, pan_x, pan_y):
    if not bars or cw < 1 or ch < 1:
        return []
    min_x, max_x, min_y, max_y = coord_range
    result = []
    for bar in bars:
        sx, sy = _world_to_screen(
            int(bar.get("map_x") or 0), int(bar.get("map_y") or 0),
            cw, ch, min_x, max_x, min_y, max_y, zoom, pan_x, pan_y)
        result.append({**bar, "_cx": sx, "_cy": sy})
    return result


# ---------------------------------------------------------------------------
# VIEW
# ---------------------------------------------------------------------------


def _safe_translate(controller, section, key, default=""):
    try:
        return controller.t(section, key, default=default)
    except Exception:
        return default

class CrowdednessMapView(BaseView):
    

    def _t(self, key: str, default: str = "") -> str:
        try:
            return self.controller.t("map", key, default=default)
        except Exception:
            return default

    def _occ_label(self, occ: str) -> str:
        return self._t(f"level_{occ}", default=OCC_LABEL.get(occ, occ.title()))

    def _status_label(self, occ: str) -> str:
        return self._t(f"status_{occ}", default=STATUS_STR.get(occ, self._occ_label(occ)))

    def _badge_label(self, occ: str) -> str:
        default, _ = BADGE_STYLE.get(occ, ("Normal", COL_GREEN))
        return self._t(f"badge_{default.lower()}", default=default)

    PULSE_MS = 60

    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        self.hide_subtitle()
        self._rebuild_base_header()

        self.main_container.config(bg=BG_MAP)
        self.main_frame.config(bg=BG_MAP)

        # Override BaseView padding — content_area is gridded with padx=40,
        # pady=20 which shrinks the map.  Re-grid it flush to the frame.
        self.content_area.grid_configure(padx=0, pady=0)
        # main_container is also gridded inside content_area; remove its padding too.
        self.main_container.grid_configure(padx=0, pady=0, sticky="nsew")

        # State
        self._bars: list[dict] = []
        self._districts_meta: dict[str, dict] = {}
        self._streets: list[dict] = []
        self._db_streets: list[dict] = []
        self._dist_order: list[str] = []
        self._pulse = 0.0
        self._hover_bar_id = None
        self._active_filter: str | None = None
        self._sort_mode = "district"
        self._zoom = 1.0
        self._pan_x = 0.0
        self._pan_y = 0.0
        self._drag_start = None
        self._hit_boxes: list = []
        self._canvas_w = 0
        self._canvas_h = 0
        self._laid_out: list[dict] = []
        self._countdown = REFRESH_MS // 1000
        self._dot_pulse_state = True
        self._global_coord_range = (WORLD_MIN_X, WORLD_MAX_X,
                                    WORLD_MIN_Y, WORLD_MAX_Y)
        self._sidebar_visible = True
        self._pinned_popups: dict = {}
        self._popup_drag_state: dict = {}

        self._build_body()
        self._do_pulse()
        self.after(300, self._do_countdown)

    # ------------------------------------------------------------------
    # Header — CTk buttons replacing tk.Button
    # ------------------------------------------------------------------

    def _rebuild_base_header(self):
        for widget in self.inner.winfo_children():
            widget.destroy()

        self._map_title_lbl = tk.Label(
            self.inner, text=self._t("header_title", default="🗺️  Live Bar Crowdedness Map"),
            font=("Helvetica", 14, "bold"),
            bg="#4da6ff", fg="#ffffff",
        )
        self._map_title_lbl.pack(side=tk.LEFT, padx=(0, 20))

        right = tk.Frame(self.inner, bg="#4da6ff")
        right.pack(side=tk.RIGHT)

        self.language_buttons = {}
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
                font=("Helvetica", 11, "bold"),
            )
            btn.pack(side=tk.RIGHT, padx=(0, 4))
            self.language_buttons[code] = btn
        self.update_language_buttons()

        tk.Frame(right, bg="#6ab8ff", width=1, height=24).pack(side=tk.RIGHT, padx=(10, 8))

        ctk.CTkButton(
            right, text=self._t("back", default="← Back"),
            font=("Helvetica", 11),
            fg_color="#3a8fe8", text_color="#ffffff",
            hover_color="#2a7fd8",
            corner_radius=6, height=32,
            command=self.on_back_clicked,
        ).pack(side=tk.RIGHT, padx=(8, 0))

        ctk.CTkButton(
            right, text=self._t("reset_view", default="⌂ Reset View"),
            font=("Helvetica", 11),
            fg_color="#5bc8ff", text_color="#ffffff",
            hover_color="#3ab8f0",
            corner_radius=6, height=32,
            command=self._reset_view,
        ).pack(side=tk.RIGHT, padx=(0, 4))

        self._sidebar_toggle_btn = ctk.CTkButton(
            right, text=self._sidebar_toggle_text(),
            font=("Helvetica", 11),
            fg_color="#5bc8ff", text_color="#ffffff",
            hover_color="#3ab8f0",
            corner_radius=6, height=32,
            command=self._toggle_sidebar,
        )
        self._sidebar_toggle_btn.pack(side=tk.RIGHT, padx=(0, 4))

        # Separator
        tk.Frame(right, bg="#6ab8ff", width=1, height=24).pack(side=tk.RIGHT, padx=(10, 8))

        # Countdown chip
        chip = tk.Frame(right, bg="#5bc8ff",
                        highlightbackground="#a8edff", highlightthickness=1)
        chip.pack(side=tk.RIGHT, padx=(0, 4))

        self._dot_lbl = tk.Label(
            chip, text="●", font=("Helvetica", 9),
            bg="#5bc8ff", fg="#a8edff")
        self._dot_lbl.pack(side=tk.LEFT, padx=(8, 2))

        self._countdown_lbl = tk.Label(
            chip, text=str(REFRESH_MS // 1000),
            font=("Helvetica", 12, "bold"),
            bg="#5bc8ff", fg="#ffffff")
        self._countdown_lbl.pack(side=tk.LEFT, padx=(0, 2))

        tk.Label(
            chip, text=self._t("seconds_suffix", default="s"),
            font=("Helvetica", 10),
            bg="#5bc8ff", fg="#dbeafe",
        ).pack(side=tk.LEFT, padx=(0, 8))

        tk.Label(
            right, text=self._t("auto_refreshes_in", default="Auto-refreshes in:"),
            font=("Helvetica", 10),
            bg="#4da6ff", fg="#dbeafe",
        ).pack(side=tk.RIGHT, padx=(0, 4))

        tk.Frame(right, bg="#6ab8ff", width=1, height=24).pack(side=tk.RIGHT, padx=(10, 10))

        self._clock_lbl = tk.Label(
            right, text="—",
            font=("Helvetica", 10, "bold"),
            bg="#4da6ff", fg="#ffffff")
        self._clock_lbl.pack(side=tk.RIGHT, padx=(0, 2))

        tk.Label(
            right, text=self._t("last_updated_label", default="Last updated:"),
            font=("Helvetica", 10),
            bg="#4da6ff", fg="#dbeafe",
        ).pack(side=tk.RIGHT, padx=(0, 4))

    def _sidebar_toggle_text(self) -> str:
        if getattr(self, "_sidebar_visible", True):
            return self._t("hide_filters_panel", default="⊟ Hide Filters Panel")
        return self._t("show_filters_panel", default="⊞ Show Filters Panel")

    def _toggle_sidebar(self):
        self._sidebar_visible = not self._sidebar_visible
        if self._sidebar_visible:
            self._body.columnconfigure(1, minsize=SIDEBAR_W, weight=0)
            self._sb.grid()
        else:
            self._sb.grid_remove()
            self._body.columnconfigure(1, minsize=0, weight=0)
        self._sidebar_toggle_btn.configure(text=self._sidebar_toggle_text())

    # ------------------------------------------------------------------
    # Body layout
    # ------------------------------------------------------------------

    def _build_body(self):
        self._body = tk.Frame(self.main_container, bg=BG_MAP)
        self._body.pack(fill=tk.BOTH, expand=True)
        self._body.columnconfigure(0, weight=1)
        self._body.columnconfigure(1, minsize=SIDEBAR_W, weight=0)
        self._body.rowconfigure(0, weight=1)

        self._build_map_area(self._body)
        self._build_sidebar(self._body)
        self._build_tooltip()
        self._build_legend()
        self._build_zoom_controls()

    def _build_map_area(self, parent):
        wrap = tk.Frame(parent, bg=BG_MAP)
        wrap.grid(row=0, column=0, sticky="nsew")
        # tk.Canvas must remain as-is — it is the drawing surface
        self._canvas = tk.Canvas(wrap, bg="#ffffff",
                                 highlightthickness=0, cursor="fleur")
        self._canvas.pack(fill=tk.BOTH, expand=True)
        self._canvas.bind("<Configure>",       self._on_resize)
        self._canvas.bind("<Motion>",          self._on_motion)
        bind_mousewheel(self._canvas,          self._on_scroll)
        self._canvas.bind("<ButtonPress-1>",   self._on_drag_start)
        self._canvas.bind("<B1-Motion>",       self._on_drag)
        self._canvas.bind("<ButtonRelease-1>", self._on_drag_end)

    def _build_sidebar(self, parent):
        sb = ctk.CTkFrame(parent, width=SIDEBAR_W,
                          fg_color=BG_PANEL,
                          border_color=COL_BORDER, border_width=1,
                          corner_radius=0)
        sb.grid(row=0, column=1, sticky="nsew")
        sb.grid_propagate(False)
        self._sb = sb

        # ── District filter header ─────────────────────────────────
        ctrl = ctk.CTkFrame(sb, fg_color=BG_PANEL)
        ctrl.pack(fill=tk.X, padx=10, pady=(10, 0))

        ctk.CTkLabel(ctrl, text=self._t("district_filter", default="DISTRICT FILTER"),
                     font=("Helvetica", 10, "bold"),
                     text_color=COL_TXT3, fg_color=BG_PANEL).pack(anchor="w")

        # Horizontally scrollable chip row — canvas + inner frame
        chip_outer = tk.Frame(ctrl, bg="#e8f0fe")
        chip_outer.pack(fill=tk.X, pady=(6, 2))
        chip_hsb = ctk.CTkScrollbar(
            chip_outer, orientation="horizontal",
            button_color=COL_ACCENT,
            button_hover_color="#3a8fe8",
        )
        chip_hsb.pack(side=tk.BOTTOM, fill=tk.X, padx=2, pady=(0, 2))

        self._chip_cv = tk.Canvas(chip_outer, bg=BG_PANEL,
                                  highlightthickness=0, height=36)
        self._chip_cv.pack(side=tk.LEFT, fill=tk.BOTH, expand=True,
                           padx=2, pady=(2, 0))
        self._chip_cv.configure(xscrollcommand=chip_hsb.set)
        chip_hsb.configure(command=self._chip_cv.xview)

        self._chip_frame = tk.Frame(self._chip_cv, bg=BG_PANEL)
        self._chip_cv_win = self._chip_cv.create_window(
            (0, 0), window=self._chip_frame, anchor="nw")
        self._chip_frame.bind("<Configure>", lambda e: (
            self._chip_cv.configure(scrollregion=self._chip_cv.bbox("all")),
        ))
        # Mouse-wheel horizontal scroll on chip row
        for w in (self._chip_cv, self._chip_frame):
            bind_mousewheel(w, lambda e: self._chip_cv.xview_scroll(
                scroll_delta(e), "units"))

        ctk.CTkFrame(sb, fg_color=COL_BORDER, height=1,
                     corner_radius=0).pack(fill=tk.X)

        # ── Sort bar ───────────────────────────────────────────────
        sort_bar = ctk.CTkFrame(sb, fg_color="#f7fafc", corner_radius=0)
        sort_bar.pack(fill=tk.X)
        ctk.CTkLabel(sort_bar, text=self._t("sort_label", default="Sort"),
                     font=("Helvetica", 10), text_color=COL_TXT3,
                     fg_color="#f7fafc").pack(side=tk.LEFT, padx=(10, 6), pady=6)

        self._sort_btns: dict[str, ctk.CTkButton] = {}
        for mode, lbl in [
            ("district", self._t("sort_district", default="District")),
            ("crowded", self._t("sort_busiest", default="Busiest")),
            ("alpha", self._t("sort_alpha", default="A-Z")),
        ]:
            b = ctk.CTkButton(sort_bar, text=lbl, font=("Helvetica", 10),
                              corner_radius=5, height=26, width=66,
                              command=lambda m=mode: self._set_sort(m))
            b.pack(side=tk.LEFT, padx=2, pady=5)
            self._sort_btns[mode] = b
        self._refresh_sort_styles()

        ctk.CTkFrame(sb, fg_color=COL_BORDER, height=1,
                     corner_radius=0).pack(fill=tk.X)

        # ── Scrollable bar list ────────────────────────────────────
        lf = tk.Frame(sb, bg=BG_PANEL)
        lf.pack(fill=tk.BOTH, expand=True)

        vsb = ctk.CTkScrollbar(lf, orientation="vertical",
                               button_color=COL_ACCENT,
                               button_hover_color="#3a8fe8")
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        self._list_cv = tk.Canvas(lf, bg=BG_PANEL, highlightthickness=0,
                                  yscrollcommand=vsb.set)
        self._list_cv.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.configure(command=self._list_cv.yview)

        self._li = tk.Frame(self._list_cv, bg=BG_PANEL)
        self._li_win = self._list_cv.create_window(
            (0, 0), window=self._li, anchor="nw")
        self._li.bind("<Configure>", lambda e: self._list_cv.configure(
            scrollregion=self._list_cv.bbox("all")))
        self._list_cv.bind("<Configure>", lambda e: self._list_cv.itemconfig(
            self._li_win, width=e.width))
        for w in (self._li, self._list_cv):
            bind_mousewheel(w, lambda e: self._list_cv.yview_scroll(
                scroll_delta(e), "units"))

    def _refresh_sort_styles(self):
        for mode, btn in self._sort_btns.items():
            btn.configure(
                fg_color=COL_ACCENT if mode == self._sort_mode else COL_BORDER,
                text_color="#ffffff" if mode == self._sort_mode else COL_TXT2,
                hover_color="#3a8fe8" if mode == self._sort_mode else "#d0d8e4")

    def _set_sort(self, mode):
        self._sort_mode = mode
        self._refresh_sort_styles()
        self._populate_sidebar()

    # ------------------------------------------------------------------
    # District filter chips
    # ------------------------------------------------------------------

    def _rebuild_chips(self):
        for w in self._chip_frame.winfo_children():
            w.destroy()
        self._make_chip(self._t("filter_all", default="All"), None)
        for d in self._dist_order:
            self._make_chip(d, d)
        self._chip_frame.update_idletasks()
        self._chip_cv.configure(scrollregion=self._chip_cv.bbox("all"))

    def _make_chip(self, label, district):
        active = (self._active_filter == district)
        meta = self._districts_meta.get(district or "", {})
        col = meta.get("label", COL_ACCENT) if district else COL_ACCENT
        # Shorten to first word only for compactness
        text = label if district is None else label.split()[0]
        bg   = col if active else COL_BORDER
        fg   = "#ffffff" if active else COL_TXT2
        flat_btn(
            self._chip_frame,
            text=text,
            font=("Helvetica", 9, "bold" if active else "normal"),
            bg=bg, fg=fg,
            activebackground=col, activeforeground="#ffffff",
            padx=8, pady=4, cursor=CURSOR_HAND,
            command=lambda d=district: self._set_filter(d),
        ).pack(side=tk.LEFT, padx=2, pady=2)

    def _set_filter(self, district):
        self._active_filter = district
        self._rebuild_chips()

        if district is None:
            self._reset_view()
        elif district in self._districts_meta:
            self._zoom_to_district(district)

        self._populate_sidebar()

    def _zoom_to_district(self, district: str):
        if self._canvas_w < 1 or self._canvas_h < 1:
            return

        meta = self._districts_meta[district]
        cw, ch = self._canvas_w, self._canvas_h

        d_span_x = max(meta["max_x"] - meta["min_x"], 1)
        d_span_y = max(meta["max_y"] - meta["min_y"], 1)
        w_span_x = max(WORLD_MAX_X - WORLD_MIN_X, 1)
        w_span_y = max(WORLD_MAX_Y - WORLD_MIN_Y, 1)

        fit_z_x = (w_span_x / d_span_x) * 0.78
        fit_z_y = (w_span_y / d_span_y) * 0.78
        target_zoom = max(1.1, min(min(fit_z_x, fit_z_y), 5.0))

        wx_c = (meta["min_x"] + meta["max_x"]) / 2
        wy_c = (meta["min_y"] + meta["max_y"]) / 2
        base_sx, base_sy = _world_to_screen(
            wx_c, wy_c, cw, ch,
            *self._global_coord_range, 1.0, 0, 0)

        cx, cy = cw / 2, ch / 2
        target_pan_x = (cx - base_sx) * target_zoom
        target_pan_y = (cy - base_sy) * target_zoom
        target_pan_x, target_pan_y = self._clamp_pan(
            target_pan_x, target_pan_y, target_zoom)

        self._animated_pan_to_abs(target_pan_x, target_pan_y, target_zoom)

    # ------------------------------------------------------------------
    # Data loading
    # ------------------------------------------------------------------

    def _load_data(self):
        self._bars = self.controller.load_bars_for_map()

        raw = self._fetch_district_thresholds()

        seen, order = set(), []
        for b in sorted(self._bars, key=lambda x: x.get("district", "")):
            d = b.get("district", "")
            if d and d not in seen:
                seen.add(d)
                order.append(d)
        self._dist_order = order

        self._districts_meta = {}
        for i, name in enumerate(order):
            fill, lbl_col, border = DIST_PALETTE[i % len(DIST_PALETTE)]
            meta = {
                "fill": fill, "label": lbl_col, "border": border,
                "min_x": 0, "max_x": 100, "min_y": 0, "max_y": 100,
            }
            if name in raw:
                meta.update(raw[name])
            else:
                db = [b for b in self._bars if b.get("district") == name]
                if db:
                    xs = [int(b.get("map_x") or 0) for b in db]
                    ys = [int(b.get("map_y") or 0) for b in db]
                    meta.update({
                        "min_x": max(0,   min(xs) - 10),
                        "max_x": min(100, max(xs) + 10),
                        "min_y": max(0,   min(ys) - 10),
                        "max_y": min(100, max(ys) + 10),
                    })
            self._districts_meta[name] = meta

        self._global_coord_range = (WORLD_MIN_X, WORLD_MAX_X,
                                    WORLD_MIN_Y, WORLD_MAX_Y)

        self._streets = _extract_streets(self._bars)
        self._db_streets = self._fetch_db_streets()
        self._relayout()

    def _fetch_district_thresholds(self):
        try:
            from Model.db import Database
            conn = Database.get_connection()
            cur  = conn.cursor(dictionary=True)
            cur.execute(
                "SELECT name, min_x, max_x, min_y, max_y "
                "FROM districts WHERE min_x IS NOT NULL")
            rows = cur.fetchall()
            cur.close()
            conn.close()
            return {
                r["name"]: {k: r[k] for k in ("min_x", "max_x", "min_y", "max_y")}
                for r in rows
            }
        except Exception as e:
            print(f"[CrowdMap] threshold fetch: {e}")
            return {}

    def _fetch_db_streets(self) -> list[dict]:
        try:
            from Model.db import Database
            conn = Database.get_connection()
            cur  = conn.cursor(dictionary=True)
            cur.execute("""
                SELECT ms.name, ms.orientation, ms.axis_value,
                       d.name AS district_name,
                       d.min_x, d.max_x, d.min_y, d.max_y
                FROM map_streets ms
                JOIN districts d ON ms.district_id = d.district_id
                ORDER BY ms.orientation, ms.axis_value
            """)
            rows = cur.fetchall()
            cur.close()
            conn.close()
            return rows
        except Exception as e:
            print(f"[CrowdMap] street fetch: {e}")
            return []

    def _coord_range(self):
        return self._global_coord_range

    def _visible_bars(self):
        if self._active_filter:
            return [b for b in self._bars
                    if b.get("district") == self._active_filter]
        return self._bars

    def _relayout(self):
        if self._canvas_w < 1 or self._canvas_h < 1:
            return
        self._laid_out = _assign_positions(
            self._visible_bars(), self._canvas_w, self._canvas_h,
            self._coord_range(), self._zoom, self._pan_x, self._pan_y)

    def _full_refresh(self):
        self._load_data()
        self._rebuild_chips()
        self._draw_map()
        self._populate_sidebar()
        self._clock_lbl.config(text=datetime.now().strftime("%H:%M:%S"))

    # ------------------------------------------------------------------
    # Map drawing
    # ------------------------------------------------------------------

    def _draw_map(self):
        c = self._canvas
        c.delete("all")
        self._hit_boxes.clear()
        w, h = self._canvas_w, self._canvas_h
        if w < 1 or h < 1:
            return

        self._draw_grid(c, w, h)
        self._draw_district_regions(c, w, h)
        self._draw_streets_bands(c, w, h)
        self._draw_district_labels(c, w, h)

        if not self._laid_out:
            c.create_text(w / 2, h / 2, text=self._t("no_bars", default="No bars to display"),
                          font=("Helvetica", 13), fill=COL_TXT3)
            self._reposition_legend()
            return

        for bar in self._laid_out:
            self._draw_card(c, bar)

        self._draw_offscreen_indicators(c, w, h)

        if self._zoom < ZOOM_LABEL_THRESHOLD:
            self._draw_district_summaries(c, w, h)

        self._reposition_legend()

    def _draw_grid(self, c, w, h):
        gs = max(32, int(55 * self._zoom))
        ox = self._pan_x % gs
        oy = self._pan_y % gs
        for gx in range(int(ox), w + gs, gs):
            c.create_line(gx, 0, gx, h, fill=COL_GRID, width=1)
        for gy in range(int(oy), h + gs, gs):
            c.create_line(0, gy, w, gy, fill=COL_GRID, width=1)

    def _draw_district_regions(self, c, w, h):
        cr = self._coord_range()
        dists = ([self._active_filter]
                 if self._active_filter
                 else self._dist_order)

        for dist in dists:
            meta = self._dist_meta(dist)
            sx1, sy1 = _world_to_screen(
                meta["min_x"], meta["min_y"], w, h,
                cr[0], cr[1], cr[2], cr[3],
                self._zoom, self._pan_x, self._pan_y)
            sx2, sy2 = _world_to_screen(
                meta["max_x"], meta["max_y"], w, h,
                cr[0], cr[1], cr[2], cr[3],
                self._zoom, self._pan_x, self._pan_y)

            sx1, sy1 = max(0.0, sx1), max(0.0, sy1)
            sx2, sy2 = min(float(w), sx2), min(float(h), sy2)

            if sx2 <= sx1 or sy2 <= sy1:
                continue

            is_active = (self._active_filter == dist)
            c.create_rectangle(
                sx1, sy1, sx2, sy2,
                fill=meta["fill"],
                outline=meta["label"] if is_active else meta["border"],
                width=2 if is_active else 1,
            )

    def _draw_district_labels(self, c, w, h):
        cr = self._coord_range()
        dists = ([self._active_filter]
                 if self._active_filter
                 else self._dist_order)

        for dist in dists:
            meta = self._dist_meta(dist)
            sx1, sy1 = _world_to_screen(
                meta["min_x"], meta["min_y"], w, h,
                cr[0], cr[1], cr[2], cr[3],
                self._zoom, self._pan_x, self._pan_y)
            sx2, sy2 = _world_to_screen(
                meta["max_x"], meta["max_y"], w, h,
                cr[0], cr[1], cr[2], cr[3],
                self._zoom, self._pan_x, self._pan_y)

            sx1, sy1 = max(0.0, sx1), max(0.0, sy1)
            sx2, sy2 = min(float(w), sx2), min(float(h), sy2)
            if sx2 <= sx1 or sy2 <= sy1:
                continue

            fs = max(7, int(9 * self._zoom))
            label_x = (sx1 + sx2) / 2
            label_y = sy1 + max(14, int(18 * self._zoom))
            label_y = min(label_y, sy2 - 8)

            char_w = max(5, int(6.5 * self._zoom))
            pad_x  = max(6, int(8 * self._zoom))
            pad_y  = max(3, int(4 * self._zoom))
            text_w = len(dist) * char_w
            rx1 = label_x - text_w / 2 - pad_x
            rx2 = label_x + text_w / 2 + pad_x
            ry1 = label_y - fs // 2 - pad_y
            ry2 = label_y + fs // 2 + pad_y

            c.create_rectangle(
                rx1, ry1, rx2, ry2,
                fill=meta["fill"],
                outline=meta["border"],
                width=1,
            )
            c.create_text(
                label_x, label_y,
                text=dist.upper(),
                font=("Helvetica", fs, "bold"),
                fill=meta["label"],
                anchor="center",
            )

    def _draw_streets_bands(self, c, w, h):
        if self._zoom < 0.5:
            return

        cr = self._coord_range()
        road_fill    = "#ffffff"
        road_outline = "#d4c8a8"

        bh_base         = max(3, int(5 * self._zoom))
        label_font_size = max(6, int(7 * self._zoom))
        show_labels     = self._zoom >= 0.65
        street_label_col = "#4a5568"

        streets = self._db_streets if self._db_streets else []
        active  = self._active_filter

        for st in streets:
            dist_name = st.get("district_name", "")
            if active and dist_name != active:
                continue

            orientation = st.get("orientation", "horizontal")
            axis_val    = float(st.get("axis_value", 50))
            name        = st.get("name", "")

            d_min_x = float(st.get("min_x") or 0)
            d_max_x = float(st.get("max_x") or 100)
            d_min_y = float(st.get("min_y") or 0)
            d_max_y = float(st.get("max_y") or 100)

            if orientation == "horizontal":
                sx_left, sy_mid = _world_to_screen(
                    d_min_x, axis_val, w, h,
                    cr[0], cr[1], cr[2], cr[3],
                    self._zoom, self._pan_x, self._pan_y)
                sx_right, _ = _world_to_screen(
                    d_max_x, axis_val, w, h,
                    cr[0], cr[1], cr[2], cr[3],
                    self._zoom, self._pan_x, self._pan_y)

                sx_left  = max(0.0, sx_left)
                sx_right = min(float(w), sx_right)
                if sx_right <= sx_left:
                    continue

                c.create_rectangle(
                    sx_left, sy_mid - bh_base,
                    sx_right, sy_mid + bh_base,
                    fill=road_fill, outline=road_outline, width=0.5)

                if show_labels and name:
                    lbl_x = sx_left + max(5, int(6 * self._zoom))
                    c.create_text(
                        lbl_x, sy_mid,
                        text=name,
                        font=("Helvetica", label_font_size),
                        fill=street_label_col,
                        anchor="w")

            else:
                sx_mid, sy_top = _world_to_screen(
                    axis_val, d_min_y, w, h,
                    cr[0], cr[1], cr[2], cr[3],
                    self._zoom, self._pan_x, self._pan_y)
                _, sy_bot = _world_to_screen(
                    axis_val, d_max_y, w, h,
                    cr[0], cr[1], cr[2], cr[3],
                    self._zoom, self._pan_x, self._pan_y)

                sy_top = max(0.0, sy_top)
                sy_bot = min(float(h), sy_bot)
                if sy_bot <= sy_top:
                    continue

                c.create_rectangle(
                    sx_mid - bh_base, sy_top,
                    sx_mid + bh_base, sy_bot,
                    fill=road_fill, outline=road_outline, width=0.5)

                if show_labels and name:
                    label_cy = (sy_top + sy_bot) / 2
                    c.create_text(
                        sx_mid, label_cy,
                        text=name,
                        font=("Helvetica", label_font_size),
                        fill=street_label_col,
                        angle=90,
                        anchor="center")

    def _dist_meta(self, dist):
        return self._districts_meta.get(dist, {
            "fill":  "#dbeafe", "label": "#2563eb", "border": "#bfdbfe",
            "min_x": 0, "max_x": 100, "min_y": 0,  "max_y": 100,
        })

    def _draw_district_summaries(self, c, w, h):
        cr = self._coord_range()
        for dist in self._dist_order:
            db = [b for b in self._bars if b.get("district") == dist]
            if not db:
                continue
            avg = round(sum(b.get("occupancy_pct", 0) for b in db) / len(db))
            meta = self._dist_meta(dist)
            sx, sy = _world_to_screen(
                (meta["min_x"] + meta["max_x"]) / 2,
                (meta["min_y"] + meta["max_y"]) / 2,
                w, h, cr[0], cr[1], cr[2], cr[3],
                self._zoom, self._pan_x, self._pan_y)
            _rrect(c, sx - 45, sy - 14, sx + 45, sy + 14, r=14,
                   fill="#ffffff", outline=meta["border"], width=1)
            c.create_text(sx, sy,
                          text=self._t("district_summary", default="{count} bars · {avg}% avg").format(count=len(db), avg=avg),
                          font=("Helvetica", 7, "bold"), fill=COL_TXT2)

    # ------------------------------------------------------------------
    # Bar cards (canvas drawing — unchanged)
    # ------------------------------------------------------------------

    def _draw_card(self, c, bar):
        occ = bar.get("occupancy", "empty")
        col = OCC_COLOR.get(occ, COL_GREEN)
        s = _card_scale(self._zoom)
        cw = CARD_W * s
        ch = CARD_H * s
        sx, sy = bar["_cx"], bar["_cy"]
        x1, y1 = sx - cw / 2, sy - ch / 2
        x2, y2 = sx + cw / 2, sy + ch / 2
        is_hover = (self._hover_bar_id == bar.get("bar_id"))

        self._hit_boxes.append((x1, y1, x2, y2, bar))

        sh = max(2, int(3 * s))
        _rrect(c, x1 + sh, y1 + sh, x2 + sh, y2 + sh, r=10 * s,
               fill=_blend("#f0f4f8", "#94a3b8", 0.22), outline="")

        _rrect(c, x1, y1, x2, y2, r=10 * s,
               fill=BG_CARD,
               outline=col if is_hover else COL_BORDER,
               width=2 if is_hover else 1)

        strip = max(3, int(4 * s))
        _rrect(c, x1 + 1, y1 + 1, x2 - 1, y1 + strip + 1,
               r=8 * s, fill=col, outline="")

        logo_r  = max(10, int(13 * s))
        logo_cy = y1 + strip + logo_r + max(4, int(5 * s))
        logo_cx = sx

        c.create_oval(
            logo_cx - logo_r, logo_cy - logo_r,
            logo_cx + logo_r, logo_cy + logo_r,
            fill=_blend("#ffffff", col, 0.18),
            outline=col, width=max(1, int(1.5 * s)))

        logo_char = (bar.get("name") or "?").strip()[:1].upper()
        c.create_text(
            logo_cx, logo_cy,
            text=logo_char,
            font=("Helvetica", max(7, int(9 * s)), "bold"),
            fill=col)

        if self._zoom >= ZOOM_LABEL_THRESHOLD:
            name_y = logo_cy + logo_r + max(5, int(6 * s))
            c.create_text(
                sx, name_y,
                text=bar.get("name", ""),
                font=("Helvetica", max(6, int(7 * s)), "bold"),
                fill=COL_TXT,
                width=int(cw - 8))

    def _draw_offscreen_indicators(self, c, w, h):
        if w < 1 or h < 1:
            return
        cr = self._coord_range()
        cx, cy = w / 2, h / 2
        inset = OFFSCREEN_INDICATOR_INSET
        inner_w = max(20.0, w / 2 - inset)
        inner_h = max(20.0, h / 2 - inset)
        candidates = []

        for bar in self._visible_bars():
            sx, sy = _world_to_screen(
                int(bar.get("map_x") or 0), int(bar.get("map_y") or 0),
                w, h, cr[0], cr[1], cr[2], cr[3],
                self._zoom, self._pan_x, self._pan_y)

            nx = min(max(sx, 0.0), float(w))
            ny = min(max(sy, 0.0), float(h))
            off_dist = math.hypot(sx - nx, sy - ny)

            if off_dist <= 0.0 or off_dist > OFFSCREEN_HIDE_DIST:
                continue

            vx, vy = sx - cx, sy - cy
            if abs(vx) < 1e-6 and abs(vy) < 1e-6:
                continue
            tx = (inner_w / abs(vx)) if abs(vx) > 1e-6 else float("inf")
            ty = (inner_h / abs(vy)) if abs(vy) > 1e-6 else float("inf")
            t = min(tx, ty)
            ix = cx + vx * t
            iy = cy + vy * t
            candidates.append((off_dist, ix, iy, vx, vy, bar))

        if not candidates:
            return

        candidates.sort(key=lambda x: x[0])
        for _, ix, iy, vx, vy, bar in candidates[:OFFSCREEN_MAX_ICONS]:
            occ = bar.get("occupancy", "empty")
            col = OCC_COLOR.get(occ, COL_GREEN)
            logo = (bar.get("name", "?") or "?").strip()[:1].upper()

            r = 11
            c.create_oval(ix - r, iy - r, ix + r, iy + r,
                          fill="#ffffff", outline=col, width=2)
            c.create_text(ix, iy, text=logo, fill=col,
                          font=("Helvetica", 8, "bold"))

            ang = math.atan2(vy, vx)
            tip_x = ix + math.cos(ang) * 15
            tip_y = iy + math.sin(ang) * 15
            base_x = ix + math.cos(ang) * 7
            base_y = iy + math.sin(ang) * 7
            left_x = base_x + math.cos(ang + math.pi / 2) * 4
            left_y = base_y + math.sin(ang + math.pi / 2) * 4
            right_x = base_x + math.cos(ang - math.pi / 2) * 4
            right_y = base_y + math.sin(ang - math.pi / 2) * 4
            c.create_polygon(
                tip_x, tip_y, left_x, left_y, right_x, right_y,
                fill=col, outline="#ffffff", width=1)

    # ------------------------------------------------------------------
    # Sidebar list
    # ------------------------------------------------------------------

    def _sorted_bars(self):
        bars = list(self._visible_bars())
        if self._sort_mode == "crowded":
            bars.sort(key=lambda b: b.get("occupancy_pct", 0), reverse=True)
        elif self._sort_mode == "alpha":
            bars.sort(key=lambda b: b.get("name", "").lower())
        else:
            bars.sort(key=lambda b: (b.get("district", ""),
                                     b.get("name", "").lower()))
        return bars

    def _populate_sidebar(self):
        for w in self._li.winfo_children():
            w.destroy()
        bars = self._sorted_bars()
        if not bars:
            tk.Label(self._li, text=self._t("no_bars_found", default="No bars found"),
                     font=("Helvetica", 10), bg=BG_PANEL,
                     fg=COL_TXT3, pady=24).pack()
            return
        cur_dist = None
        for bar in bars:
            dist = bar.get("district", "")
            if self._sort_mode == "district" and dist != cur_dist:
                cur_dist = dist
                self._make_dist_header(dist)
            self._make_bar_row(bar)
        self._li.update_idletasks()
        self._list_cv.configure(scrollregion=self._list_cv.bbox("all"))

    def _make_dist_header(self, dist):
        meta = self._dist_meta(dist)
        col, bg = meta["label"], meta["fill"]
        hdr = tk.Frame(self._li, bg=bg, pady=3)
        hdr.pack(fill=tk.X, pady=(8, 0))
        tk.Label(hdr, text=f"  {dist.upper()}",
                 font=("Helvetica", 10, "bold"),
                 bg=bg, fg=col).pack(side=tk.LEFT)
        ctk.CTkButton(hdr, text=self._t("zoom_district", default="⊕ Zoom"), font=("Helvetica", 9),
                      fg_color=bg, text_color=col,
                      hover_color=_blend(bg, col, 0.15),
                      corner_radius=4, height=22, border_width=0,
                      command=lambda d=dist: self._set_filter(d)
                      ).pack(side=tk.RIGHT, padx=6)

    def _make_bar_row(self, bar):
        occ = bar.get("occupancy", "empty")
        col = OCC_COLOR.get(occ, COL_GREEN)
        pct = bar.get("occupancy_pct", 0)
        _, badge_col = BADGE_STYLE.get(occ, ("Normal", COL_GREEN))
        badge_lbl = self._badge_label(occ)

        outer = tk.Frame(self._li, bg=BG_PANEL, pady=2)
        outer.pack(fill=tk.X, padx=6)

        card = tk.Frame(outer, bg=BG_CARD, padx=7, pady=5,
                        highlightbackground=COL_BORDER, highlightthickness=1)
        card.pack(fill=tk.X)

        stripe = tk.Frame(card, bg=col, width=3)
        stripe.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 7))

        body = tk.Frame(card, bg=BG_CARD)
        body.pack(fill=tk.BOTH, expand=True)

        r1 = tk.Frame(body, bg=BG_CARD)
        r1.pack(fill=tk.X)
        tk.Label(r1, text=bar.get("name", ""),
                 font=("Helvetica", 11, "bold"),
                 bg=BG_CARD, fg=COL_TXT, anchor="w").pack(side=tk.LEFT)
        badge = tk.Label(r1, text=f" {badge_lbl} ",
                         font=("Helvetica", 8, "bold"),
                         bg=_blend("#ffffff", badge_col, 0.18),
                         fg=badge_col, relief="flat", bd=0, padx=2, pady=1)
        badge.pack(side=tk.RIGHT)

        r2 = tk.Frame(body, bg=BG_CARD)
        r2.pack(fill=tk.X, pady=(2, 3))
        people = bar.get("people_count", "—")
        cap    = bar.get("capacity", "—")
        trend  = "▲" if pct >= 80 else ("▼" if pct <= 20 else "─")

        tk.Label(r2, text=self._status_label(occ),
                 font=("Helvetica", 9), bg=BG_CARD,
                 fg=COL_TXT2).pack(side=tk.LEFT)
        tk.Label(r2, text=f"{pct}% {trend}",
                 font=("Helvetica", 9, "bold"), bg=BG_CARD,
                 fg=col).pack(side=tk.RIGHT)

        pb = tk.Canvas(body, height=5, bg=COL_BORDER,
                       highlightthickness=0, bd=0)
        pb.pack(fill=tk.X)

        def _draw_pb(e, cv=pb, p=pct, cl=col):
            cv.delete("all")
            cv.create_rectangle(0, 0, e.width, e.height,
                                fill=COL_BORDER, outline="")
            cv.create_rectangle(0, 0, max(1, int(e.width * p / 100)), e.height,
                                fill=cl, outline="")
        pb.bind("<Configure>", _draw_pb)

        def _hi(e, f=card, cl=col): f.config(highlightbackground=cl)
        def _ho(e, f=card):         f.config(highlightbackground=COL_BORDER)
        for w in (outer, card, stripe, body, r1, r2, pb, badge):
            w.bind("<Button-1>", lambda e, b=bar: self._jump_to_bar(b))
            w.bind("<Enter>", _hi)
            w.bind("<Leave>", _ho)

    # Lifecycle
    def on_show(self):
        self.update_language_buttons()
        self._full_refresh()

    def set_language(self, lang: str) -> None:
        self._rebuild_base_header()
        if hasattr(self, "_body"):
            for popup in list(self._pinned_popups.values()):
                popup.destroy()
            self._pinned_popups.clear()
            self._popup_drag_state.clear()
            for widget in self._body.winfo_children():
                widget.destroy()
            self._build_map_area(self._body)
            self._build_sidebar(self._body)
            self._build_tooltip()
            self._build_legend()
            self._build_zoom_controls()
            if not getattr(self, "_sidebar_visible", True):
                self._sb.grid_remove()
                self._body.columnconfigure(1, minsize=0, weight=0)
            self._rebuild_chips()
            self._relayout()
            self._draw_map()
            self._populate_sidebar()
        self.update_language_buttons()

    def on_back_clicked(self):
        self.controller.nav.go_back(fallback="Customer")

    # ------------------------------------------------------------------
    # Legend — overlaid on canvas, uses tk.Frame/Label (lives on Canvas)
    # ------------------------------------------------------------------

    def _build_legend(self):
        leg = tk.Frame(self._canvas, bg=BG_CARD, padx=10, pady=8,
                       highlightbackground=COL_BORDER, highlightthickness=1)

        tk.Label(leg, text=self._t("occupancy_label", default="OCCUPANCY").upper(), font=("Helvetica", 7, "bold"),
                 bg=BG_CARD, fg=COL_TXT3).pack(anchor="w", pady=(0, 4))
        for occ, col in OCC_COLOR.items():
            row = tk.Frame(leg, bg=BG_CARD)
            row.pack(fill=tk.X, pady=2)
            dot = tk.Canvas(row, width=12, height=12,
                            bg=BG_CARD, highlightthickness=0)
            dot.create_oval(1, 1, 11, 11, fill=col,
                            outline="#ffffff", width=1.5)
            dot.pack(side=tk.LEFT, padx=(0, 7))
            tk.Label(row, text=self._occ_label(occ), font=("Helvetica", 8),
                     bg=BG_CARD, fg=COL_TXT2).pack(side=tk.LEFT)

        tk.Frame(leg, bg=COL_BORDER, height=1).pack(fill=tk.X, pady=(8, 6))

        tk.Label(leg, text=self._t("trend_label", default="TREND"), font=("Helvetica", 7, "bold"),
                 bg=BG_CARD, fg=COL_TXT3).pack(anchor="w", pady=(0, 4))
        for symbol, label, fg_col in [
            ("▲", self._t("trend_rising", default="Rising  (>= 80%)"),   COL_RED),
            ("─", self._t("trend_steady", default="Steady  (21-79%)"),  COL_YELLOW),
            ("▼", self._t("trend_easing", default="Easing  (<= 20%)"),   COL_GREEN),
        ]:
            row = tk.Frame(leg, bg=BG_CARD)
            row.pack(fill=tk.X, pady=2)
            tk.Label(row, text=symbol, font=("Helvetica", 10, "bold"),
                     bg=BG_CARD, fg=fg_col, width=2, anchor="center"
                     ).pack(side=tk.LEFT, padx=(0, 7))
            tk.Label(row, text=label, font=("Helvetica", 8),
                     bg=BG_CARD, fg=COL_TXT2).pack(side=tk.LEFT)

        self._legend = leg
        leg.place(x=12, y=300)

    def _reposition_legend(self):
        if hasattr(self, "_legend") and self._canvas_h > 0:
            self._legend.place(
                x=12,
                y=self._canvas_h - self._legend.winfo_reqheight() - 16)
        self._reposition_zoom_controls()

    # ------------------------------------------------------------------
    # Zoom controls — overlaid on canvas, uses tk.Frame/Button
    # ------------------------------------------------------------------

    def _build_zoom_controls(self):
        zc = tk.Frame(self._canvas, bg=BG_CARD,
                      highlightbackground=COL_BORDER, highlightthickness=1)

        btn_cfg = dict(font=("Helvetica", 14, "bold"),
                       bg=BG_CARD, fg=COL_TXT,
                       activebackground="#f0f4f8", activeforeground=COL_ACCENT,
                       cursor=CURSOR_HAND)

        flat_btn(zc, text="+", **btn_cfg,
                  command=lambda: self._zoom_by(1.25)).pack(
                      padx=6, pady=(6, 2))

        tk.Frame(zc, bg=COL_BORDER, height=1).pack(fill=tk.X, padx=6)

        self._zoom_lbl = tk.Label(zc, text="100%",
                                  font=("Helvetica", 7), bg=BG_CARD,
                                  fg=COL_TXT3, width=4)
        self._zoom_lbl.pack(pady=2)

        tk.Frame(zc, bg=COL_BORDER, height=1).pack(fill=tk.X, padx=6)

        flat_btn(zc, text="−", **btn_cfg,
                  command=lambda: self._zoom_by(0.8)).pack(
                      padx=6, pady=(2, 6))

        self._zoom_ctrl = zc
        zc.place(x=0, y=0)

    def _reposition_zoom_controls(self):
        if not hasattr(self, "_zoom_ctrl") or self._canvas_w < 1 or self._canvas_h < 1:
            return
        zc = self._zoom_ctrl
        zc.update_idletasks()
        zw = zc.winfo_reqwidth()
        zh = zc.winfo_reqheight()
        margin = 16
        zc.place(x=self._canvas_w - zw - margin,
                 y=self._canvas_h - zh - margin)
        zc.lift()
        if hasattr(self, "_zoom_lbl"):
            self._zoom_lbl.config(text=f"{int(round(self._zoom * 100))}%")

    # ------------------------------------------------------------------
    # Tooltip — overlaid on canvas, uses tk.Frame/Label
    # ------------------------------------------------------------------

    def _build_tooltip(self):
        self._tt = tk.Frame(self._canvas, bg="#ffffff", padx=12, pady=10,
                            highlightbackground=COL_BORDER, highlightthickness=1)
        self._tt_name = tk.Label(self._tt, bg="#ffffff", fg=COL_TXT,
                                 font=("Helvetica", 10, "bold"), anchor="w")
        self._tt_name.pack(fill=tk.X)
        self._tt_occ = tk.Label(self._tt, bg="#ffffff", fg=COL_ACCENT,
                                font=("Helvetica", 9), anchor="w")
        self._tt_occ.pack(fill=tk.X)
        self._tt_addr = tk.Label(self._tt, bg="#ffffff", fg=COL_TXT3,
                                 font=("Helvetica", 8), anchor="w")
        self._tt_addr.pack(fill=tk.X)
        self._tt_dist = tk.Label(self._tt, bg="#ffffff", fg=COL_TXT2,
                                 font=("Helvetica", 8), anchor="w")
        self._tt_dist.pack(fill=tk.X)
        tk.Frame(self._tt, bg=COL_BORDER, height=1).pack(fill=tk.X, pady=(8, 4))
        tk.Label(
            self._tt, text=self._t("click_to_pin", default="🖈  Click to pin details"),
            font=("Helvetica", 7), bg="#ffffff", fg=COL_TXT2,
            anchor="w",
        ).pack(fill=tk.X)

    # Canvas events
    def _on_resize(self, e):
        self._canvas_w = e.width
        self._canvas_h = e.height
        self._relayout()
        self._draw_map()
        self._reposition_legend()
        self._reposition_zoom_controls()

    def _zoom_by(self, factor: float):
        new_zoom = max(0.5, min(5.0, self._zoom * factor))
        cx, cy = self._canvas_w / 2, self._canvas_h / 2
        ratio = new_zoom / max(self._zoom, 1e-6)
        new_pan_x = cx - (cx - self._pan_x) * ratio
        new_pan_y = cy - (cy - self._pan_y) * ratio
        self._zoom = new_zoom
        self._pan_x, self._pan_y = self._clamp_pan(new_pan_x, new_pan_y, new_zoom)
        self._relayout()
        self._draw_map()
        self._reposition_zoom_controls()

    def _on_scroll(self, e):
        # scroll_delta() normalises across Mac/Windows (e.delta) and Linux (Button-4/5)
        direction = scroll_delta(e)
        factor = 1.12 if direction < 0 else 0.88
        new_zoom = max(0.5, min(5.0, self._zoom * factor))
        mx, my = e.x, e.y
        ratio = new_zoom / max(self._zoom, 1e-6)
        new_pan_x = mx - (mx - self._pan_x) * ratio
        new_pan_y = my - (my - self._pan_y) * ratio

        self._zoom = new_zoom
        self._pan_x, self._pan_y = self._clamp_pan(new_pan_x, new_pan_y, new_zoom)
        self._relayout()
        self._draw_map()
        self._reposition_zoom_controls()

    def _on_drag_start(self, e):
        self._drag_start = (e.x, e.y, self._pan_x, self._pan_y)

    def _on_drag(self, e):
        if self._drag_start:
            sx, sy, px, py = self._drag_start
            new_px = px + (e.x - sx)
            new_py = py + (e.y - sy)
            self._pan_x, self._pan_y = self._clamp_pan(
                new_px, new_py, self._zoom)
            self._relayout()
            self._draw_map()

    def _on_drag_end(self, e):
        if self._drag_start:
            sx, sy, _, _ = self._drag_start
            dist = math.hypot(e.x - sx, e.y - sy)
            if dist < 5:
                hit = next(
                    (bar for x1, y1, x2, y2, bar in self._hit_boxes
                     if x1 <= e.x <= x2 and y1 <= e.y <= y2),
                    None)
                if hit:
                    bar_id = hit.get("bar_id")
                    if bar_id in self._pinned_popups:
                        self._close_popup(bar_id)
                    else:
                        self._open_popup(hit, e.x, e.y)
        self._drag_start = None

    # ------------------------------------------------------------------
    # Pinned detail popups — overlaid on canvas, uses tk.Frame/Label/Button
    # ------------------------------------------------------------------

    def _open_popup(self, bar: dict, click_x: int, click_y: int):
        bar_id = bar.get("bar_id")
        if bar_id is None:
            return

        occ      = bar.get("occupancy", "empty")
        col      = OCC_COLOR.get(occ, COL_GREEN)
        _, badge_col = BADGE_STYLE.get(occ, ("Normal", COL_GREEN))
        badge_lbl = self._badge_label(occ)
        pct      = bar.get("occupancy_pct", 0)
        people   = bar.get("people_count", "—")
        cap      = bar.get("capacity", "—")
        name     = bar.get("name", "—")
        address  = bar.get("address", "—")
        district = bar.get("district", "—")
        trend    = "▲" if pct >= 80 else ("▼" if pct <= 20 else "─")

        POPUP_MIN_W, POPUP_MIN_H = 200, 180
        POPUP_MAX_W, POPUP_MAX_H = 420, 480

        popup = tk.Frame(
            self._canvas, bg=BG_CARD,
            highlightbackground=col, highlightthickness=2,
        )

        title_bar = tk.Frame(popup, bg=col, padx=10, pady=6)
        title_bar.pack(fill=tk.X)

        tk.Label(
            title_bar, text=name,
            font=("Helvetica", 10, "bold"),
            bg=col, fg="#ffffff", anchor="w",
        ).pack(side=tk.LEFT, fill=tk.X, expand=True)

        close_btn = flat_btn(
            title_bar, text="✕",
            font=("Helvetica", 9, "bold"),
            bg=col, fg="#ffffff",
            activebackground=_blend(col, "#000000", 0.2),
            activeforeground="#ffffff",
            padx=6, pady=0, cursor=CURSOR_HAND,
            command=lambda bid=bar_id: self._close_popup(bid),
        )
        close_btn.pack(side=tk.RIGHT)

        body = tk.Frame(popup, bg=BG_CARD, padx=12, pady=10)
        body.pack(fill=tk.BOTH, expand=True)

        badge_row = tk.Frame(body, bg=BG_CARD)
        badge_row.pack(fill=tk.X, pady=(0, 6))
        tk.Label(
            badge_row,
            text=f"  {badge_lbl}  ",
            font=("Helvetica", 8, "bold"),
            bg=_blend("#ffffff", badge_col, 0.15),
            fg=badge_col,
            relief="flat", padx=4, pady=2,
        ).pack(side=tk.LEFT)
        tk.Label(
            badge_row,
            text=f"  {pct}%  {trend}",
            font=("Helvetica", 9, "bold"),
            bg=BG_CARD, fg=col,
        ).pack(side=tk.LEFT, padx=8)

        pb = tk.Canvas(body, height=6, bg=COL_BORDER,
                       highlightthickness=0, bd=0)
        pb.pack(fill=tk.X, pady=(0, 8))

        def _draw_pb(e, cv=pb, p=pct, cl=col):
            cv.delete("all")
            cv.create_rectangle(0, 0, e.width, e.height,
                                 fill=COL_BORDER, outline="")
            cv.create_rectangle(0, 0, max(1, int(e.width * p / 100)), e.height,
                                 fill=cl, outline="")
        pb.bind("<Configure>", _draw_pb)

        def _row(label, value, val_fg=COL_TXT):
            r = tk.Frame(body, bg=BG_CARD)
            r.pack(fill=tk.X, pady=2)
            tk.Label(r, text=label, font=("Helvetica", 8),
                     bg=BG_CARD, fg=COL_TXT3, width=10, anchor="w").pack(side=tk.LEFT)
            tk.Label(r, text=value, font=("Helvetica", 8, "bold"),
                     bg=BG_CARD, fg=val_fg, anchor="w").pack(side=tk.LEFT)

        _row(self._t("status_prefix", default="Status:"), self._status_label(occ), col)
        _row(self._t("capacity_label", default="Capacity:"), self._t("people_over_capacity", default="{people}/{capacity} guests").format(people=people, capacity=cap))
        _row(self._t("address_label", default="Address:"), address)
        _row(self._t("district_label", default="District:"), district)

        resize_bar = tk.Frame(popup, bg="#f7fafc", pady=2)
        resize_bar.pack(fill=tk.X, side=tk.BOTTOM)

        resize_grip = tk.Label(
            resize_bar, text="⠿",
            font=("Helvetica", 9),
            bg="#f7fafc", fg=COL_TXT2,
            cursor=CURSOR_RESIZE, anchor="e",
        )
        resize_grip.pack(side=tk.RIGHT, padx=(0, 4))

        tk.Label(
            resize_bar, text=self._t("resize_hint", default="drag corner to resize"),
            font=("Helvetica", 8), bg="#f7fafc", fg=COL_TXT2, anchor="w",
        ).pack(side=tk.LEFT, padx=(6, 0))

        _resize_state = {}

        def _resize_start(e, bid=bar_id):
            p = self._pinned_popups.get(bid)
            if not p:
                return
            p.update_idletasks()
            _resize_state["x0"]  = e.x_root
            _resize_state["y0"]  = e.y_root
            _resize_state["w0"]  = p.winfo_width()
            _resize_state["h0"]  = p.winfo_height()
            _resize_state["px0"] = p.winfo_x()
            _resize_state["py0"] = p.winfo_y()

        def _resize_move(e, bid=bar_id):
            if not _resize_state:
                return
            p = self._pinned_popups.get(bid)
            if not p:
                return
            dx = e.x_root - _resize_state["x0"]
            dy = e.y_root - _resize_state["y0"]
            new_w = max(POPUP_MIN_W, min(POPUP_MAX_W, _resize_state["w0"] + dx))
            new_h = max(POPUP_MIN_H, min(POPUP_MAX_H, _resize_state["h0"] + dy))
            px = _resize_state["px0"]
            py = _resize_state["py0"]
            new_w = min(new_w, self._canvas_w - px - 4)
            new_h = min(new_h, self._canvas_h - py - 4)
            p.place(x=px, y=py, width=int(new_w), height=int(new_h))

        def _resize_end(e):
            _resize_state.clear()

        resize_grip.bind("<ButtonPress-1>",   _resize_start)
        resize_grip.bind("<B1-Motion>",       _resize_move)
        resize_grip.bind("<ButtonRelease-1>", _resize_end)

        popup.update_idletasks()
        pw = max(popup.winfo_reqwidth(), 220)
        ph = popup.winfo_reqheight()
        px = min(click_x + 20, self._canvas_w - pw - 8)
        py = min(click_y + 20, self._canvas_h - ph - 8)
        px = max(8, px)
        py = max(8, py)
        popup.place(x=px, y=py)
        popup.lift()

        def _drag_start(e, bid=bar_id):
            self._popup_drag_state[bid] = (
                e.x_root, e.y_root,
                self._pinned_popups[bid].winfo_x(),
                self._pinned_popups[bid].winfo_y(),
            )

        def _drag_move(e, bid=bar_id):
            state = self._popup_drag_state.get(bid)
            if not state:
                return
            ex0, ey0, fx0, fy0 = state
            nx = fx0 + (e.x_root - ex0)
            ny = fy0 + (e.y_root - ey0)
            p = self._pinned_popups.get(bid)
            if p:
                p.update_idletasks()
                pw2 = p.winfo_width()
                ph2 = p.winfo_height()
                nx = max(0, min(nx, self._canvas_w - pw2))
                ny = max(0, min(ny, self._canvas_h - ph2))
                p.place(x=nx, y=ny)

        def _drag_end(e, bid=bar_id):
            self._popup_drag_state.pop(bid, None)

        title_bar.bind("<ButtonPress-1>",   _drag_start)
        title_bar.bind("<B1-Motion>",       _drag_move)
        title_bar.bind("<ButtonRelease-1>", _drag_end)
        for child in title_bar.winfo_children():
            child.bind("<ButtonPress-1>",   _drag_start)
            child.bind("<B1-Motion>",       _drag_move)
            child.bind("<ButtonRelease-1>", _drag_end)

        self._pinned_popups[bar_id] = popup

    def _close_popup(self, bar_id):
        popup = self._pinned_popups.pop(bar_id, None)
        if popup:
            popup.destroy()
        self._popup_drag_state.pop(bar_id, None)

    def _on_motion(self, e):
        hit = next(
            (bar for x1, y1, x2, y2, bar in self._hit_boxes
             if x1 <= e.x <= x2 and y1 <= e.y <= y2),
            None)
        if hit and hit.get("bar_id") not in self._pinned_popups:
            self._hover_bar_id = hit.get("bar_id")
            occ = hit.get("occupancy", "empty")
            col = OCC_COLOR.get(occ, COL_GREEN)
            badge_lbl = self._badge_label(occ)
            self._tt_name.config(text=hit.get("name", ""))
            self._tt_occ.config(
                text=(f"{badge_lbl}  ·  {hit.get('occupancy_pct', 0)}%"
                      f"  ·  {self._status_label(occ)}"),
                fg=col)
            self._tt_addr.config(text=hit.get("address", ""))
            self._tt_dist.config(text=hit.get("district", ""))
            tx = min(e.x + 16, self._canvas_w - 220)
            ty = min(e.y + 16, self._canvas_h - 90)
            self._tt.place(x=tx, y=ty)
            self._tt.lift()
        else:
            self._hover_bar_id = None
            self._tt.place_forget()

    # Animations
    def _do_pulse(self):
        self._pulse = (self._pulse + 0.020) % 1.0
        try:
            if self.winfo_ismapped():
                self._draw_map()
        except Exception:
            pass
        self.after(self.PULSE_MS, self._do_pulse)

    def _do_countdown(self):
        total = REFRESH_MS // 1000
        self._countdown_lbl.config(text=str(max(0, self._countdown)))

        self._dot_pulse_state = not self._dot_pulse_state
        if hasattr(self, "_dot_lbl"):
            self._dot_lbl.config(
                fg="#ffffff" if self._dot_pulse_state else "#a8edff")

        if self._countdown <= 0:
            self._full_refresh()
            self._countdown = total
        else:
            self._countdown -= 1
        self.after(1000, self._do_countdown)

    # ------------------------------------------------------------------
    # Pan / zoom helpers
    # ------------------------------------------------------------------

    def _clamp_pan(self, pan_x: float, pan_y: float,
                   zoom: float) -> tuple[float, float]:
        if self._canvas_w < 1 or self._canvas_h < 1:
            return pan_x, pan_y
        cw, ch = self._canvas_w, self._canvas_h
        slack_x = cw * 0.85
        slack_y = ch * 0.85
        max_px = max(0.0, (cw * zoom - cw) / 2) + slack_x
        max_py = max(0.0, (ch * zoom - ch) / 2) + slack_y
        pan_x = max(-max_px, min(max_px, pan_x))
        pan_y = max(-max_py, min(max_py, pan_y))
        return pan_x, pan_y

    def _reset_view(self, animated: bool = True):
        self._active_filter = None
        self._rebuild_chips()
        self._populate_sidebar()
        if animated:
            self._animated_pan_to_abs(0.0, 0.0, 1.0)
        else:
            self._zoom, self._pan_x, self._pan_y = 1.0, 0.0, 0.0
            self._relayout()
            self._draw_map()

    def _animated_pan_to_abs(self, target_pan_x: float, target_pan_y: float,
                              target_zoom: float, steps: int = 20,
                              delay: int = 14):
        start_x, start_y, start_z = self._pan_x, self._pan_y, self._zoom
        self._anim_token = getattr(self, "_anim_token", 0) + 1
        token = self._anim_token

        def _step(i):
            if getattr(self, "_anim_token", 0) != token:
                return
            t = i / steps
            t = t * t * (3 - 2 * t)
            self._zoom  = start_z + (target_zoom  - start_z) * t
            self._pan_x = start_x + (target_pan_x - start_x) * t
            self._pan_y = start_y + (target_pan_y - start_y) * t
            self._relayout()
            self._draw_map()
            if i < steps:
                self.after(delay, lambda: _step(i + 1))

        _step(1)

    def _animated_pan_to(self, target_x, target_y, zoom=1.7,
                         steps=18, delay=16):
        cw, ch = self._canvas_w, self._canvas_h
        dx = target_x - cw / 2
        dy = target_y - ch / 2
        new_pan_x = self._pan_x - dx * (zoom / max(self._zoom, 0.01))
        new_pan_y = self._pan_y - dy * (zoom / max(self._zoom, 0.01))
        new_pan_x, new_pan_y = self._clamp_pan(new_pan_x, new_pan_y, zoom)
        self._animated_pan_to_abs(new_pan_x, new_pan_y, zoom, steps, delay)

    def _jump_to_bar(self, bar):
        wx = int(bar.get("map_x") or 0)
        wy = int(bar.get("map_y") or 0)
        cw, ch = self._canvas_w, self._canvas_h
        cr = self._coord_range()
        base_sx, base_sy = _world_to_screen(
            wx, wy, cw, ch, cr[0], cr[1], cr[2], cr[3], 1.0, 0, 0)
        target_zoom = 2.5
        cx, cy = cw / 2, ch / 2
        target_pan_x = (cx - base_sx) * target_zoom
        target_pan_y = (cy - base_sy) * target_zoom
        target_pan_x, target_pan_y = self._clamp_pan(
            target_pan_x, target_pan_y, target_zoom)
        self._animated_pan_to_abs(target_pan_x, target_pan_y, target_zoom)
        self._hover_bar_id = bar.get("bar_id")
