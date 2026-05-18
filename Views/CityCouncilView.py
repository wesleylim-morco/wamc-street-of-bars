import tkinter as tk
import customtkinter as ctk
from tkinter import messagebox
from Views.BaseView import BaseView
from Views.RequestsView import RequestsView
from compat import scroll_delta, bind_mousewheel_all, unbind_mousewheel_all, CURSOR_HAND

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


# ──────────────────────────────────────────────────────────────────────────────
# MiniDistrictMap — interactive map widget embedded in the Districts popup.
# Reuses drawing helpers from CrowdednessMapView (same palette, grid, _rrect).
# Bars are drawn neutral (no occupancy colour).
# ──────────────────────────────────────────────────────────────────────────────
class MiniDistrictMap(tk.Frame):
    def __init__(self, parent, controller):
        from Views.CrowdednessMapView import (
            BG_MAP, COL_GRID, DIST_PALETTE, _rrect, _world_to_screen,
        )
        from compat import scroll_delta, bind_mousewheel, flat_btn, CURSOR_HAND

        super().__init__(parent, bg=BG_MAP)
        self._ctrl     = controller
        self._BG       = BG_MAP
        self._GRID     = COL_GRID
        self._PAL      = DIST_PALETTE
        self._rrect    = _rrect
        self._w2s      = _world_to_screen
        self._sd       = scroll_delta
        self._flat_btn = flat_btn
        self._cur_hand = CURSOR_HAND

        self._zoom       = 1.0
        self._pan_x      = 0.0
        self._pan_y      = 0.0
        self._drag_start = None
        self._canvas_w   = 0
        self._canvas_h   = 0
        self._hit_boxes: list = []
        self._districts: list = []
        self._bars:      list = []
        self._hover_bar  = None
        self._preview    = None  # (min_x, min_y, max_x, max_y, overlaps)

        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        c = tk.Canvas(self, bg=BG_MAP, highlightthickness=0, cursor="fleur")
        c.grid(row=0, column=0, sticky="nsew")
        self._c = c

        self._build_tooltip(c)
        self._build_zoom_ctrl(c)

        c.bind("<Configure>",       self._on_resize)
        c.bind("<Motion>",          self._on_motion)
        c.bind("<Leave>",           lambda e: self._tt.place_forget())
        bind_mousewheel(c,          self._on_scroll)
        c.bind("<ButtonPress-1>",   self._on_drag_start)
        c.bind("<B1-Motion>",       self._on_drag)
        c.bind("<ButtonRelease-1>", self._on_drag_end)

        self.refresh()

    # ── data 

    def refresh(self):
        self._districts = self._ctrl.get_districts_detailed()
        try:
            self._bars = self._ctrl.load_bars_for_map()
        except Exception:
            self._bars = []
        if self._canvas_w > 0 and self._canvas_h > 0:
            self._draw()
        else:
            # Canvas not sized yet — defer until after layout is applied
            self._c.after(0, self._draw)

    # ── drawing

    def _world_bounds(self):
        xs, ys = [0, 100], [0, 100]
        for d in self._districts:
            for k in ("min_x", "max_x"):
                v = d.get(k)
                if v is not None:
                    xs.append(int(v))
            for k in ("min_y", "max_y"):
                v = d.get(k)
                if v is not None:
                    ys.append(int(v))
        for b in self._bars:
            try:
                xs.append(int(b.get("map_x") or 50))
                ys.append(int(b.get("map_y") or 50))
            except (TypeError, ValueError):
                pass
        if self._preview:
            for k in ("min_x", "max_x"):
                if k in self._preview:
                    xs.append(self._preview[k])
            for k in ("min_y", "max_y"):
                if k in self._preview:
                    ys.append(self._preview[k])
        pad = max(5, int((max(xs) - min(xs) + max(ys) - min(ys)) * 0.06))
        return (max(0, min(xs) - pad), max(xs) + pad,
                max(0, min(ys) - pad), max(ys) + pad)

    def _ws(self, wx, wy):
        mn_x, mx_x, mn_y, mx_y = self._world_bounds()
        return self._w2s(wx, wy, self._canvas_w, self._canvas_h,
                         mn_x, mx_x, mn_y, mx_y, self._zoom, self._pan_x, self._pan_y)

    def _draw(self):
        c = self._c
        c.delete("all")
        w, h = self._canvas_w, self._canvas_h
        if w < 4 or h < 4:
            return
        self._hit_boxes.clear()

        c.create_rectangle(0, 0, w, h, fill=self._BG, outline="")

        # Grid — tracks pan/zoom like CrowdednessMapView._draw_grid
        gs = max(20, int(38 * self._zoom))
        ox, oy = self._pan_x % gs, self._pan_y % gs
        for gx in range(int(ox), w + gs, gs):
            c.create_line(gx, 0, gx, h, fill=self._GRID, width=1)
        for gy in range(int(oy), h + gs, gs):
            c.create_line(0, gy, w, gy, fill=self._GRID, width=1)

        # District regions — two-pass render so labels are always on top of fills.
        drawn = []
        for idx, d in enumerate(self._districts):
            fill, lbl_col, border = self._PAL[idx % len(self._PAL)]
            min_x = int(d["min_x"]) if d.get("min_x") is not None else 0
            min_y = int(d["min_y"]) if d.get("min_y") is not None else 0
            max_x = int(d["max_x"]) if d.get("max_x") is not None else 100
            max_y = int(d["max_y"]) if d.get("max_y") is not None else 100
            x1, y1 = self._ws(min_x, min_y)
            x2, y2 = self._ws(max_x, max_y)
            if x2 <= x1 or y2 <= y1:
                continue
            c.create_rectangle(x1, y1, x2, y2, fill=fill, outline=border, width=1)
            drawn.append((d, x1, y1, x2, y2, fill, lbl_col, border))

        # Pre-compute bar screen rects so district labels can avoid them
        _s  = max(0.5, min(self._zoom, 2.0))
        _hw = max(7, int(16 * _s))
        _hh = max(5, int(11 * _s))
        bar_screen_rects = []
        for _b in self._bars:
            _bx, _by = self._ws(int(_b.get("map_x") or 0), int(_b.get("map_y") or 0))
            bar_screen_rects.append((_bx - _hw - 4, _by - _hh - 4,
                                     _bx + _hw + 4, _by + _hh + 4))

        # Pass 2: thick border + label for every district, drawn over all fills
        for d, x1, y1, x2, y2, fill, lbl_col, border in drawn:
            c.create_rectangle(x1, y1, x2, y2, fill="", outline=border, width=2)
            name = d.get("name", "")
            cx_d = (x1 + x2) / 2
            fs   = max(7, min(11, int((x2 - x1) / max(1, len(name) * 1.3))))
            lw2  = len(name) * max(5, int(fs * 0.7)) / 2 + 5
            lh2  = fs // 2 + 3

            # Center first, then step away if overlapping a bar card
            cy_d = (y1 + y2) / 2
            step = max(4, int((y2 - y1) / 8))
            for dy in [0, -step, step, -2 * step, 2 * step, -3 * step, 3 * step]:
                cand = cy_d + dy
                if cand - lh2 < y1 + 2 or cand + lh2 > y2 - 2:
                    continue
                if not any(
                    cx_d - lw2 < bx2 and cx_d + lw2 > bx1
                    and cand - lh2 < by2 and cand + lh2 > by1
                    for bx1, by1, bx2, by2 in bar_screen_rects
                ):
                    cy_d = cand
                    break

            c.create_rectangle(cx_d - lw2, cy_d - lh2,
                                cx_d + lw2, cy_d + lh2,
                                fill=fill, outline=border, width=1)
            c.create_text(cx_d, cy_d, text=name.upper(),
                          font=("Helvetica", fs, "bold"),
                          fill=lbl_col, anchor="center")

        # Bars — neutral style (no occupancy colour)
        s  = max(0.5, min(self._zoom, 2.0))
        hw = max(7, int(16 * s))
        hh = max(5, int(11 * s))
        for bar in self._bars:
            sx, sy   = self._ws(int(bar.get("map_x") or 0),
                                int(bar.get("map_y") or 0))
            bx1, by1 = sx - hw, sy - hh
            bx2, by2 = sx + hw, sy + hh
            self._hit_boxes.append((bx1, by1, bx2, by2, bar))
            is_hov = (self._hover_bar is not None and
                      self._hover_bar.get("bar_id") == bar.get("bar_id"))
            self._rrect(c, bx1 + 2, by1 + 2, bx2 + 2, by2 + 2, r=4,
                        fill="#94a3b8", outline="")
            self._rrect(c, bx1, by1, bx2, by2, r=4,
                        fill="white",
                        outline="#4da6ff" if is_hov else "#e2e8f0",
                        width=2 if is_hov else 1)
            self._rrect(c, bx1 + 1, by1 + 1, bx2 - 1,
                        by1 + max(3, int(4 * s)), r=3,
                        fill="#4da6ff", outline="")
            logo = (bar.get("name") or "?").strip()[:1].upper()
            c.create_text(sx, sy + 1, text=logo,
                          font=("Helvetica", max(5, int(6 * s)), "bold"),
                          fill="#2563eb")

        # Live preview: draw guide lines for each known coordinate, fill when complete
        if self._preview:
            p   = self._preview
            bad = p.get("overlaps", False)
            col = "#ef4444" if bad else "#10b981"
            dk  = (6, 3)
            has = {k: k in p for k in ("min_x", "max_x", "min_y", "max_y")}

            if has["min_x"]:
                sx, _ = self._ws(p["min_x"], 0)
                c.create_line(sx, 0, sx, h, fill=col, width=2, dash=dk)
            if has["max_x"]:
                sx, _ = self._ws(p["max_x"], 0)
                c.create_line(sx, 0, sx, h, fill=col, width=2, dash=dk)
            if has["min_y"]:
                _, sy = self._ws(0, p["min_y"])
                c.create_line(0, sy, w, sy, fill=col, width=2, dash=dk)
            if has["max_y"]:
                _, sy = self._ws(0, p["max_y"])
                c.create_line(0, sy, w, sy, fill=col, width=2, dash=dk)

            if all(has.values()):
                sx1, sy1 = self._ws(p["min_x"], p["min_y"])
                sx2, sy2 = self._ws(p["max_x"], p["max_y"])
                if sx2 > sx1 and sy2 > sy1:
                    c.create_rectangle(sx1, sy1, sx2, sy2,
                                       fill=col, outline="", stipple="gray25")
                    c.create_rectangle(sx1, sy1, sx2, sy2,
                                       fill="", outline=col, width=2, dash=dk)
                    lbl = "overlap!" if bad else "new"
                    c.create_text((sx1 + sx2) / 2, (sy1 + sy2) / 2, text=lbl,
                                  fill=col,
                                  font=("Helvetica", max(7, min(10, int((sx2 - sx1) / 8))), "bold"))

        c.create_rectangle(0, 0, w - 1, h - 1, outline="#c4b5fd", width=1, fill="")

    # ── preview ──────────────────────────────────────────────────────────

    def update_preview(self, coords: dict):
        self._preview = coords or None
        if self._canvas_w > 0 and self._canvas_h > 0:
            self._draw()

    def clear_preview(self):
        if self._preview is not None:
            self._preview = None
            if self._canvas_w > 0 and self._canvas_h > 0:
                self._draw()

    def focus_district(self, min_x: int, min_y: int, max_x: int, max_y: int):
        if self._canvas_w < 4 or self._canvas_h < 4:
            return
        cw, ch = self._canvas_w, self._canvas_h
        mn_x, mx_x, mn_y, mx_y = self._world_bounds()
        span_x  = max(mx_x - mn_x, 1)
        span_y  = max(mx_y - mn_y, 1)
        pad_x   = cw * 0.08
        pad_y   = ch * 0.08
        usable_w = cw - 2 * pad_x
        usable_h = ch - 2 * pad_y

        # Base screen position of the district centre (at zoom=1, pan=0)
        cx_w = (min_x + max_x) / 2
        cy_w = (min_y + max_y) / 2
        sx_0 = pad_x + ((cx_w - mn_x) / span_x) * usable_w
        sy_0 = pad_y + ((cy_w - mn_y) / span_y) * usable_h

        # Zoom so the district fills ~72 % of the canvas
        dist_sw = max(((max_x - min_x) / span_x) * usable_w, 1)
        dist_sh = max(((max_y - min_y) / span_y) * usable_h, 1)
        target_zoom = max(0.5, min(0.72 * cw / dist_sw, 0.72 * ch / dist_sh, 8.0))

        # Pan so the district centre lands at screen centre
        cx_s = cw / 2
        cy_s = ch / 2
        self._zoom  = target_zoom
        self._pan_x = (cx_s - sx_0) * target_zoom
        self._pan_y = (cy_s - sy_0) * target_zoom
        self._draw()
        self._reposition_ctrl()

    # ── tooltip ───────────────────────────────────────────────────────────

    def _build_tooltip(self, c):
        tt = ctk.CTkFrame(c, fg_color="white", corner_radius=8,
                          border_width=1, border_color="#c4b5fd")
        self._tt_name = ctk.CTkLabel(tt, text="", fg_color="transparent",
                                     text_color="#2d3748",
                                     font=("Helvetica", 9, "bold"), anchor="w")
        self._tt_name.pack(fill="x", padx=8, pady=(6, 1))
        self._tt_sub = ctk.CTkLabel(tt, text="", fg_color="transparent",
                                    text_color="#718096",
                                    font=("Helvetica", 8), anchor="w")
        self._tt_sub.pack(fill="x", padx=8, pady=(1, 6))
        self._tt = tt

    def _on_motion(self, e):
        hit  = next((bar for x1, y1, x2, y2, bar in self._hit_boxes
                     if x1 <= e.x <= x2 and y1 <= e.y <= y2), None)
        prev = self._hover_bar
        self._hover_bar = hit
        if hit != prev:
            self._draw()
        if hit:
            self._tt_name.configure(text=hit.get("name", ""))
            dist = hit.get("district", "—")
            addr = hit.get("address", "")
            self._tt_sub.configure(
                text=f"{dist}{(' · ' + addr) if addr else ''}")
            tx = min(e.x + 14, max(0, self._canvas_w - 170))
            ty = max(4, min(e.y + 14, self._canvas_h - 50))
            self._tt.place(x=tx, y=ty)
            self._tt.lift()
        else:
            self._tt.place_forget()

    # ── zoom + reset controls ─────────────────────────────────────────────

    def _build_zoom_ctrl(self, c):
        ctrl = ctk.CTkFrame(c, fg_color="white", corner_radius=8,
                            border_width=1, border_color="#e2e8f0")
        btn_cfg = dict(font=("Helvetica", 14, "bold"), text_color="#4c1d95",
                       fg_color="white", hover_color="#f3e8ff",
                       border_width=0, width=34, height=30, corner_radius=6)
        ctk.CTkButton(ctrl, text="+", command=lambda: self._zoom_step(1.25),
                      **btn_cfg).pack(padx=4, pady=(5, 2))
        tk.Frame(ctrl, bg="#e9d5ff", height=1).pack(fill="x", padx=4)
        self._zoom_lbl = ctk.CTkLabel(ctrl, text="100%",
                                      font=("Helvetica", 8),
                                      fg_color="transparent",
                                      text_color="#7c3aed")
        self._zoom_lbl.pack(pady=2)
        tk.Frame(ctrl, bg="#e9d5ff", height=1).pack(fill="x", padx=4)
        ctk.CTkButton(ctrl, text="−", command=lambda: self._zoom_step(0.8),
                      **btn_cfg).pack(padx=4, pady=(2, 2))
        tk.Frame(ctrl, bg="#e9d5ff", height=1).pack(fill="x", padx=4)
        ctk.CTkButton(ctrl, text="⌂", command=self._reset_view,
                      **btn_cfg).pack(padx=4, pady=(2, 5))
        self._zoom_ctrl = ctrl
        ctrl.place(x=0, y=0)

    def _zoom_step(self, factor):
        new_z  = max(0.3, min(8.0, self._zoom * factor))
        cx, cy = self._canvas_w / 2, self._canvas_h / 2
        ratio  = new_z / max(self._zoom, 1e-6)
        self._pan_x = cx - (cx - self._pan_x) * ratio
        self._pan_y = cy - (cy - self._pan_y) * ratio
        self._zoom  = new_z
        self._draw()
        self._reposition_ctrl()

    def _reset_view(self):
        self._zoom, self._pan_x, self._pan_y = 1.0, 0.0, 0.0
        self._draw()
        self._reposition_ctrl()

    def _reposition_ctrl(self):
        if not hasattr(self, "_zoom_ctrl") or self._canvas_w < 1:
            return
        zc = self._zoom_ctrl
        zc.update_idletasks()
        zc.place(x=self._canvas_w - zc.winfo_reqwidth() - 8,
                 y=self._canvas_h - zc.winfo_reqheight() - 8)
        zc.lift()
        if hasattr(self, "_zoom_lbl"):
            self._zoom_lbl.configure(text=f"{int(round(self._zoom * 100))}%")

    # ── canvas events ─────────────────────────────────────────────────────

    def _on_resize(self, e):
        self._canvas_w, self._canvas_h = e.width, e.height
        self._draw()
        self._reposition_ctrl()

    def _on_scroll(self, e):
        d      = self._sd(e)
        factor = 1.15 if d < 0 else 0.87
        new_z  = max(0.3, min(8.0, self._zoom * factor))
        ratio  = new_z / max(self._zoom, 1e-6)
        self._pan_x = e.x - (e.x - self._pan_x) * ratio
        self._pan_y = e.y - (e.y - self._pan_y) * ratio
        self._zoom  = new_z
        self._draw()
        self._reposition_ctrl()

    def _on_drag_start(self, e):
        self._drag_start = (e.x, e.y, self._pan_x, self._pan_y)

    def _on_drag(self, e):
        if not self._drag_start:
            return
        sx, sy, px, py = self._drag_start
        self._pan_x = px + (e.x - sx)
        self._pan_y = py + (e.y - sy)
        self._draw()

    def _on_drag_end(self, e):
        self._drag_start = None


class CityCouncilView(BaseView):
    auto_refresh_interval_ms = 30_000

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
        if hasattr(self, "manage_districts_button"):
            self.manage_districts_button.configure(
                text=self._t("districts", default="Districts")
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

            self.manage_districts_button = ctk.CTkButton(
                button_frame,
                text=self._t("districts", default="Districts"),
                fg_color="#8b5cf6",
                hover_color="#7c3aed",
                text_color="white",
                corner_radius=12,
                height=36,
                font=("Helvetica", 12),
                command=self._open_districts_popup,
            )
            self.manage_districts_button.grid(row=0, column=4, padx=(0, 8), pady=10)

            inbox_container = tk.Frame(button_frame, bg="#4da6ff")
            inbox_container.grid(row=0, column=5, padx=(0, 8), pady=10)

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

        self.manage_districts_button = ctk.CTkButton(
            report_frame,
            text=self._t("districts", default="Districts"),
            fg_color="#8b5cf6",
            hover_color="#7c3aed",
            text_color="white",
            corner_radius=12,
            height=36,
            font=("Helvetica", 12),
            command=self._open_districts_popup,
        )
        self.manage_districts_button.pack(side="left", padx=(0, 8), pady=10)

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

            title_lbl = ctk.CTkLabel(
                card,
                text=self._t(title_key, default=default_label),
                text_color="#a0aec0",
                fg_color="transparent",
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
                self.canvas.yview_scroll(scroll_delta(e), "units")
        except Exception:
            pass

    def _bind_scroll(self):
        if self.canvas and self.canvas.winfo_exists():
            bind_mousewheel_all(self.canvas, self._on_mousewheel)

    def _unbind_scroll(self):
        try:
            if self.canvas and self.canvas.winfo_exists():
                unbind_mousewheel_all(self.canvas)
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

        footer = tk.Frame(card, bg="white")
        footer.pack(fill="x", padx=20, pady=(0, 14))

        tk.Label(
            footer,
            text=(
                f"{self._t('status_prefix', default='Status:')} "
                f"{self._t(f'status_{status}', default=status.title())} • "
                f"{self._t('just_now', default='Just now')}"
            ),
            fg="#a0aec0",
            bg="white",
            font=("Helvetica", 10),
        ).pack(side="left")

        ctk.CTkButton(
            footer,
            text="⚙  Manage",
            fg_color="#0891b2",
            hover_color="#0e7490",
            text_color="white",
            corner_radius=8,
            height=28,
            width=90,
            font=("Helvetica", 10),
            command=lambda b=bar: self._open_bar_manage_popup(b),
        ).pack(side="right")

    # --------------------------------------------------
    # District management popup
    # --------------------------------------------------
    def _open_districts_popup(self):
        from compat import scroll_delta

        popup = tk.Toplevel(self.winfo_toplevel())
        popup.title("Manage Districts")
        popup.geometry("860x620")
        popup.resizable(True, True)
        popup.configure(bg="#f5f3ff")
        popup.grab_set()

        # ── Header ──────────────────────────────────────────────────────
        hdr = ctk.CTkFrame(popup, fg_color="#8b5cf6", corner_radius=0, height=52)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        ctk.CTkLabel(
            hdr, text="🗺  District Management",
            fg_color="#8b5cf6", text_color="white",
            font=("Helvetica", 16, "bold"),
        ).pack(side="left", padx=20)

        # ── Body ────────────────────────────────────────────────────────
        body = tk.Frame(popup, bg="#f5f3ff")
        body.pack(fill="both", expand=True, padx=16, pady=12)
        body.columnconfigure(0, weight=2)
        body.columnconfigure(1, weight=3)
        body.rowconfigure(1, weight=1)

        # ── Create district form ─────────────────────────────────────────
        form_card = ctk.CTkFrame(body, fg_color="white", corner_radius=12,
                                  border_width=1, border_color="#e9d5ff")
        form_card.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))

        ctk.CTkLabel(
            form_card, text="Create New District",
            fg_color="white", text_color="#4c1d95",
            font=("Helvetica", 13, "bold"),
        ).grid(row=0, column=0, columnspan=12, sticky="w", padx=20, pady=(14, 8))

        field_defs = [
            ("Name", "name_entry"),
            ("Min X", "minx_entry"),
            ("Max X", "maxx_entry"),
            ("Min Y", "miny_entry"),
            ("Max Y", "maxy_entry"),
        ]
        entries = {}
        for i, (label, key) in enumerate(field_defs):
            ctk.CTkLabel(
                form_card, text=label,
                fg_color="white", text_color="#6d28d9",
                font=("Helvetica", 10),
            ).grid(row=1, column=i * 2, sticky="w",
                   padx=(20 if i == 0 else 8, 4), pady=(0, 14))
            e = ctk.CTkEntry(form_card, width=90, height=32, corner_radius=8)
            e.grid(row=1, column=i * 2 + 1, sticky="w", padx=(0, 6), pady=(0, 14))
            entries[key] = e

        status_lbl = ctk.CTkLabel(
            form_card, text="",
            fg_color="white", text_color="#dc2626",
            font=("Helvetica", 10),
        )
        status_lbl.grid(row=2, column=0, columnspan=12, sticky="w", padx=20, pady=(0, 4))

        def _do_create():
            name = entries["name_entry"].get().strip()
            if not name:
                status_lbl.configure(text="District name is required.",
                                     text_color="#dc2626")
                return
            if len(name) > 50:
                status_lbl.configure(text="Name must be 50 characters or fewer.",
                                     text_color="#dc2626")
                return
            try:
                min_x = int(entries["minx_entry"].get().strip())
                max_x = int(entries["maxx_entry"].get().strip())
                min_y = int(entries["miny_entry"].get().strip())
                max_y = int(entries["maxy_entry"].get().strip())
            except ValueError:
                status_lbl.configure(text="Coordinates must be whole numbers.",
                                     text_color="#dc2626")
                return
            if not (0 <= min_x < max_x and 0 <= min_y < max_y):
                status_lbl.configure(
                    text="Coordinates must be ≥ 0 and min < max.",
                    text_color="#dc2626")
                return
            if (max_x - min_x) < 5 or (max_y - min_y) < 5:
                status_lbl.configure(
                    text="District must be at least 5 units wide and tall.",
                    text_color="#dc2626")
                return
            result = self.controller.create_district(name, min_x, max_x, min_y, max_y)
            if result.get("ok"):
                status_lbl.configure(text="✔  District created successfully.",
                                     text_color="#16a34a")
                for e in entries.values():
                    e.delete(0, "end")
                if mini_map is not None:
                    mini_map.clear_preview()
                _load_list()
            else:
                status_lbl.configure(text=result.get("error", "Failed."),
                                     text_color="#dc2626")

        ctk.CTkButton(
            form_card,
            text="+ Create",
            fg_color="#8b5cf6",
            hover_color="#7c3aed",
            text_color="white",
            corner_radius=10,
            height=32,
            width=90,
            font=("Helvetica", 11),
            command=_do_create,
        ).grid(row=1, column=len(field_defs) * 2, padx=(4, 20), pady=(0, 14))

        _COORD_FIELDS = [
            ("min_x", "minx_entry"),
            ("max_x", "maxx_entry"),
            ("min_y", "miny_entry"),
            ("max_y", "maxy_entry"),
        ]

        def _update_preview(*_):
            if mini_map is None:
                return
            known = {}
            for key, entry_key in _COORD_FIELDS:
                raw = entries[entry_key].get().strip()
                try:
                    val = int(raw)
                    if val >= 0:
                        known[key] = val
                except ValueError:
                    pass

            if not known:
                mini_map.clear_preview()
                return

            # Overlap check only when all four coordinates are valid
            if all(k in known for k in ("min_x", "max_x", "min_y", "max_y")):
                mn_x, mx_x = known["min_x"], known["max_x"]
                mn_y, mx_y = known["min_y"], known["max_y"]
                if mn_x < mx_x and mn_y < mx_y:
                    known["overlaps"] = any(
                        int(d.get("min_x") or 0) < mx_x and
                        int(d.get("max_x") or 0) > mn_x and
                        int(d.get("min_y") or 0) < mx_y and
                        int(d.get("max_y") or 0) > mn_y
                        for d in mini_map._districts
                    )

            mini_map.update_preview(known)

        for _, coord_key in _COORD_FIELDS:
            entries[coord_key].bind("<KeyRelease>", _update_preview)

        # Existing districts list
        list_card = ctk.CTkFrame(body, fg_color="white", corner_radius=12,
                                  border_width=1, border_color="#e9d5ff")
        list_card.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        list_card.rowconfigure(1, weight=1)
        list_card.columnconfigure(0, weight=1)

        ctk.CTkLabel(
            list_card, text="Existing Districts",
            fg_color="white", text_color="#4c1d95",
            font=("Helvetica", 13, "bold"),
        ).grid(row=0, column=0, sticky="w", padx=20, pady=(14, 8))

        list_canvas = tk.Canvas(list_card, bg="white", highlightthickness=0)
        list_canvas.grid(row=1, column=0, sticky="nsew", padx=(8, 0), pady=(0, 8))
        list_sb = ctk.CTkScrollbar(list_card, command=list_canvas.yview)
        list_sb.grid(row=1, column=1, sticky="ns", pady=(0, 8))
        list_canvas.configure(yscrollcommand=list_sb.set)

        list_inner = tk.Frame(list_canvas, bg="white")
        list_win = list_canvas.create_window((0, 0), window=list_inner, anchor="nw")

        list_inner.bind("<Configure>", lambda _: list_canvas.configure(
            scrollregion=list_canvas.bbox("all")))
        list_canvas.bind("<Configure>", lambda e: list_canvas.itemconfig(
            list_win, width=e.width))

        def _on_dist_scroll(e):
            d = scroll_delta(e)
            if d:
                list_canvas.yview_scroll(d, "units")

        list_canvas.bind("<MouseWheel>", _on_dist_scroll)
        list_canvas.bind("<Button-4>", _on_dist_scroll)
        list_canvas.bind("<Button-5>", _on_dist_scroll)

        # (label, grid-weight, min-px, sort-key-fn)
        _COL_DEFS = [
            ("ID",      0, 42,  lambda d: d.get("district_id") or 0),
            ("Name",    1, 120, lambda d: (d.get("name") or "").lower()),
            ("X range", 0, 82,  lambda d: d.get("min_x") or 0),
            ("Y range", 0, 82,  lambda d: d.get("min_y") or 0),
            ("Bars",    0, 46,  lambda d: d.get("bar_count") or 0),
        ]

        _sort_state = {"col": None, "rev": False}

        mini_map = None  # assigned below; _load_list() is only called after that

        def _load_list():
            for w in list_inner.winfo_children():
                w.destroy()

            districts = list(self.controller.get_districts_detailed())

            # Apply sort
            sc = _sort_state["col"]
            if sc is not None:
                districts.sort(key=_COL_DEFS[sc][3], reverse=_sort_state["rev"])

            if not districts:
                ctk.CTkLabel(
                    list_inner, text="No districts found.",
                    fg_color="white", text_color="#a0aec0",
                    font=("Helvetica", 11),
                ).pack(padx=20, pady=20)
                if mini_map is not None:
                    mini_map.refresh()
                return

            table = tk.Frame(list_inner, bg="white")
            table.pack(fill="x", padx=4, pady=(4, 4))
            for ci, (_, wt, minw, _) in enumerate(_COL_DEFS):
                table.columnconfigure(ci, weight=wt, minsize=minw)

            # Clickable headers with sort indicator
            def _make_sort_click(col):
                def _click(_e=None):
                    if _sort_state["col"] == col:
                        _sort_state["rev"] = not _sort_state["rev"]
                    else:
                        _sort_state["col"] = col
                        _sort_state["rev"] = False
                    _load_list()
                return _click

            for ci, (col_name, _, _, _) in enumerate(_COL_DEFS):
                active   = _sort_state["col"] == ci
                bg_idle  = "#ddd6fe" if active else "#ede9fe"
                bg_hover = "#c4b5fd"
                if active:
                    arrow = " ▲" if not _sort_state["rev"] else " ▼"
                else:
                    arrow = " ⇅"
                lbl = tk.Label(
                    table, text=col_name + arrow,
                    fg="#3b0764" if active else "#5b21b6",
                    bg=bg_idle,
                    font=("Helvetica", 10, "bold"), anchor="w",
                    cursor=CURSOR_HAND, relief="flat", padx=4,
                )
                lbl.grid(row=0, column=ci, sticky="ew",
                         padx=(6 if ci == 0 else 2, 2), pady=(4, 4))
                lbl.bind("<Button-1>", _make_sort_click(ci))
                lbl.bind("<Enter>",    lambda _, l=lbl, bh=bg_hover: l.config(bg=bh))
                lbl.bind("<Leave>",    lambda _, l=lbl, bi=bg_idle:  l.config(bg=bi))

            # Divider below header
            tk.Frame(table, bg="#e9d5ff", height=1).grid(
                row=1, column=0, columnspan=len(_COL_DEFS), sticky="ew", padx=6)

            # Data rows
            def _make_focus(district):
                def _focus(_=None):
                    if mini_map is None:
                        return
                    try:
                        mini_map.focus_district(
                            int(district.get("min_x") or 0),
                            int(district.get("min_y") or 0),
                            int(district.get("max_x") or 100),
                            int(district.get("max_y") or 100),
                        )
                    except Exception:
                        pass
                return _focus

            for ri, d in enumerate(districts):
                bg_row = "#f9f5ff" if ri % 2 == 0 else "white"
                vals = [
                    str(d.get("district_id", "")),
                    d.get("name", ""),
                    f"{d.get('min_x', '?')}–{d.get('max_x', '?')}",
                    f"{d.get('min_y', '?')}–{d.get('max_y', '?')}",
                    str(d.get("bar_count", 0)),
                ]
                base_row = (ri + 1) * 2
                for ci, val in enumerate(vals):
                    if ci == 1:
                        # Name cell — clickable, focuses the district on the map
                        cell = tk.Label(
                            table, text=val, fg="#7c3aed", bg=bg_row,
                            font=("Helvetica", 10, "underline"), anchor="w",
                            cursor=CURSOR_HAND,
                        )
                        cell.grid(row=base_row, column=ci, sticky="ew",
                                  padx=(4, 4), pady=(4, 4))
                        _fn = _make_focus(d)
                        cell.bind("<Button-1>", _fn)
                        cell.bind("<Enter>", lambda _, c=cell: c.config(bg="#ede9fe"))
                        cell.bind("<Leave>", lambda _, c=cell, bg=bg_row: c.config(bg=bg))
                    else:
                        tk.Label(
                            table, text=val, fg="#2d3748", bg=bg_row,
                            font=("Helvetica", 10), anchor="w",
                        ).grid(row=base_row, column=ci, sticky="ew",
                               padx=(10 if ci == 0 else 4, 4), pady=(4, 4))
                tk.Frame(table, bg="#e9d5ff", height=1).grid(
                    row=base_row + 1, column=0,
                    columnspan=len(_COL_DEFS), sticky="ew", padx=6)

            if mini_map is not None:
                mini_map.refresh()

        # ── Interactive district map ──────────────────────────────────────
        map_card = ctk.CTkFrame(body, fg_color="white", corner_radius=12,
                                 border_width=1, border_color="#e9d5ff")
        map_card.grid(row=1, column=1, sticky="nsew")
        map_card.rowconfigure(1, weight=1)
        map_card.columnconfigure(0, weight=1)

        ctk.CTkLabel(
            map_card, text="District Map",
            fg_color="white", text_color="#4c1d95",
            font=("Helvetica", 12, "bold"),
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 4))

        mini_map = MiniDistrictMap(map_card, self.controller)
        mini_map.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 14))

        _load_list()

    # --------------------------------------------------
    # Per-bar management popup (opened from each card)
    # --------------------------------------------------
    def _open_bar_manage_popup(self, bar: dict):
        from tkinter import messagebox as mb

        bar_id = bar.get("id")
        bar_name = bar.get("name", "")

        # Fetch full bar detail (license info etc.) from the council query
        detail = next(
            (b for b in self.controller.council_get_all_bars() if b.get("bar_id") == bar_id),
            {},
        )

        popup = tk.Toplevel(self.winfo_toplevel())
        popup.title(f"Manage – {bar_name}")
        popup.geometry("500x520")
        popup.resizable(True, True)
        popup.grab_set()

        # ── header ──
        hdr = tk.Frame(popup, bg="#0891b2")
        hdr.pack(fill="x")
        ctk.CTkLabel(hdr, text=f"⚙  {bar_name}", text_color="white", fg_color="#0891b2",
                     font=("Helvetica", 14, "bold")).pack(side="left", padx=20, pady=12)
        ctk.CTkButton(
            hdr,
            text="← Back",
            fg_color="#0e7490",
            hover_color="#155e75",
            text_color="white",
            corner_radius=8,
            height=28,
            width=76,
            font=("Helvetica", 10),
            command=popup.destroy,
        ).pack(side="right", padx=12, pady=10)

        # ── scrollable body ──
        scroll_wrap = tk.Frame(popup, bg="#f0f9ff")
        scroll_wrap.pack(fill="both", expand=True)
        scroll_wrap.rowconfigure(0, weight=1)
        scroll_wrap.columnconfigure(0, weight=1)

        canvas = tk.Canvas(scroll_wrap, bg="#f0f9ff", highlightthickness=0)
        canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar = tk.Scrollbar(scroll_wrap, orient="vertical", command=canvas.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        canvas.configure(yscrollcommand=scrollbar.set)

        body = tk.Frame(canvas, bg="#f0f9ff")
        body_win = canvas.create_window((0, 0), window=body, anchor="nw")

        body.bind("<Configure>", lambda _: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(body_win, width=e.width))

        def _on_scroll(e):
            canvas.yview_scroll(scroll_delta(e), "units")

        canvas.bind("<MouseWheel>", _on_scroll)
        body.bind("<MouseWheel>", _on_scroll)

        body_inner = tk.Frame(body, bg="#f0f9ff")
        body_inner.pack(fill="both", expand=True, padx=24, pady=20)

        # ── info row ──
        info_row = tk.Frame(body_inner, bg="#f0f9ff")
        info_row.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(info_row, text=f"{bar.get('address', '—')}  ·  {bar.get('district', '—')}",
                     text_color="#64748b", fg_color="transparent", font=("Helvetica", 10)).pack(side="left")
        lic = detail.get("license_type") or "No license"
        ctk.CTkLabel(info_row, text=f"License: {lic}", text_color="#0891b2", fg_color="transparent",
                     font=("Helvetica", 10, "bold")).pack(side="right")

        # ── Edit fields card ──
        edit_card = ctk.CTkFrame(body_inner, fg_color="white", corner_radius=12,
                                  border_width=1, border_color="#bae6fd")
        edit_card.pack(fill="x", pady=(0, 14))

        ctk.CTkLabel(edit_card, text="Edit Bar Details", text_color="#0c4a6e", fg_color="transparent",
                     font=("Helvetica", 12, "bold"), anchor="w").pack(anchor="w", padx=16, pady=(14, 10))

        ctk.CTkLabel(edit_card, text="Only name, address, and capacity may be modified.\nLicense type and number are read-only.",
                     text_color="#94a3b8", fg_color="transparent", font=("Helvetica", 9), anchor="w",
                     justify="left").pack(anchor="w", padx=16, pady=(0, 10))

        fields_frame = tk.Frame(edit_card, bg="white")
        fields_frame.pack(fill="x", padx=16, pady=(0, 14))
        fields_frame.columnconfigure(1, weight=1)

        entries: dict[str, ctk.CTkEntry] = {}
        field_defs = [
            ("Name", "name", bar_name),
            ("Address", "address", bar.get("address", "")),
            ("Capacity", "capacity", str(detail.get("capacity") or "")),
        ]
        for i, (label, key, current) in enumerate(field_defs):
            ctk.CTkLabel(fields_frame, text=label, text_color="#0c4a6e", fg_color="transparent",
                         font=("Helvetica", 10, "bold"), anchor="w").grid(row=i, column=0, sticky="w", pady=5, padx=(0, 12))
            e = ctk.CTkEntry(fields_frame, height=32, corner_radius=8)
            e.insert(0, current)
            e.grid(row=i, column=1, sticky="ew", pady=5)
            entries[key] = e

        save_status = tk.Label(edit_card, text="", fg="#16a34a", bg="white", font=("Helvetica", 10))
        save_status.pack(anchor="w", padx=16, pady=(0, 4))

        def _do_save():
            new_name = entries["name"].get().strip()
            new_address = entries["address"].get().strip()
            cap_raw = entries["capacity"].get().strip()
            if not new_name and not new_address and not cap_raw:
                save_status.config(text="No changes to save.", fg="#dc2626")
                return
            if cap_raw:
                try:
                    int(cap_raw)
                except ValueError:
                    save_status.config(text="Capacity must be a whole number.", fg="#dc2626")
                    return
            # Council directly applies changes — no request flow needed
            from mysql.connector import Error
            from Model.db import Database
            conn = cursor = None
            try:
                conn = Database.get_connection()
                cursor = conn.cursor()
                cursor.execute(
                    """UPDATE bars
                       SET name     = COALESCE(NULLIF(%s,''), name),
                           address  = COALESCE(NULLIF(%s,''), address),
                           capacity = COALESCE(NULLIF(%s,''), capacity)
                       WHERE bar_id = %s""",
                    (new_name or None, new_address or None,
                     int(cap_raw) if cap_raw else None, bar_id),
                )
                conn.commit()
                save_status.config(text="✔  Changes saved successfully.", fg="#16a34a")
                self.reload_bars()
            except Error as e:
                save_status.config(text=f"DB error: {e}", fg="#dc2626")
            finally:
                if cursor: cursor.close()
                if conn: conn.close()

        ctk.CTkButton(
            edit_card,
            text="💾  Save Changes",
            fg_color="#0891b2",
            hover_color="#0e7490",
            text_color="white",
            corner_radius=10,
            height=34,
            font=("Helvetica", 11),
            command=_do_save,
        ).pack(fill="x", padx=16, pady=(0, 14))

        # ── Danger zone card ──
        danger_card = ctk.CTkFrame(body_inner, fg_color="white", corner_radius=12,
                                    border_width=1, border_color="#fecaca")
        danger_card.pack(fill="x")

        ctk.CTkLabel(danger_card, text="Danger Zone", text_color="#b91c1c", fg_color="transparent",
                     font=("Helvetica", 12, "bold"), anchor="w").pack(anchor="w", padx=16, pady=(14, 10))

        btn_row = tk.Frame(danger_card, bg="white")
        btn_row.pack(fill="x", padx=16, pady=(0, 14))

        has_license = bool(detail.get("license_id"))

        def _do_revoke():
            if mb.askyesno("Revoke License",
                           f"Revoke the license for '{bar_name}'?\n\n"
                           "The bar remains in the system but loses its license.",
                           parent=popup):
                res = self.controller.council_revoke_license(bar_id)
                if res.get("ok"):
                    mb.showinfo("Done", "License revoked.", parent=popup)
                    popup.destroy()
                    self.reload_bars()
                else:
                    mb.showerror("Error", res.get("error", "Failed."), parent=popup)

        def _do_delete():
            if mb.askyesno("Delete Bar",
                           f"Permanently delete '{bar_name}'?\n\n"
                           "All sensors, readings, license, and ownership records will be removed.\n"
                           "This cannot be undone.",
                           parent=popup, icon="warning"):
                res = self.controller.council_delete_bar(bar_id)
                if res.get("ok"):
                    mb.showinfo("Done", f"'{bar_name}' has been deleted.", parent=popup)
                    popup.destroy()
                    self.reload_bars()
                else:
                    mb.showerror("Error", res.get("error", "Failed."), parent=popup)

        if has_license:
            ctk.CTkButton(
                btn_row,
                text="🔒  Revoke License",
                fg_color="#f59e0b",
                hover_color="#d97706",
                text_color="white",
                corner_radius=10,
                height=34,
                font=("Helvetica", 11),
                command=_do_revoke,
            ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_row,
            text="🗑  Delete Bar",
            fg_color="#dc2626",
            hover_color="#b91c1c",
            text_color="white",
            corner_radius=10,
            height=34,
            font=("Helvetica", 11),
            command=_do_delete,
        ).pack(side="left")

    def on_show(self):
        super().on_show()
        self.update_district_badge()
        self._bind_scroll()
        self.reload_bars()
        self.update_inbox_badge()

    def on_hide(self):
        super().on_hide()
        self._unbind_scroll()

    def auto_refresh(self) -> None:
        self.reload_bars()
        self.update_inbox_badge()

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
