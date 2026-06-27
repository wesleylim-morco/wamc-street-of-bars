import math
import tkinter as tk

import customtkinter as ctk

from Views.BaseView import BaseView


BG = "#f0f4f8"
PANEL = "#ffffff"
TEXT = "#2d3748"
MUTED = "#718096"
BORDER = "#d9e2ec"
BLUE = "#4da6ff"

OCC = {
    "empty": ("Empty", "#10b981", 10),
    "quiet": ("Quiet", "#34d399", 30),
    "moderate": ("Moderate", "#fbbf24", 50),
    "busy": ("Busy", "#fb923c", 70),
    "packed": ("Packed", "#ef4444", 90),
}

DISTRICT_COLORS = [
    ("#dbeafe", "#2563eb"),
    ("#e0e7ff", "#4338ca"),
    ("#fce7f3", "#be185d"),
    ("#cffafe", "#0e7490"),
    ("#f3e8ff", "#7c3aed"),
    ("#f1f5f9", "#475569"),
]

BAR_COLORS = [
    "#2563eb",
    "#ef4444",
    "#f59e0b",
    "#0e7490",
    "#7c3aed",
    "#10b981",
    "#be185d",
    "#4338ca",
]

CARD_W = 92
CARD_H = 64
SIDEBAR_W = 330


class CrowdednessMapView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        self.hide_subtitle()
        self.main_frame.config(bg=BG)
        self.main_container.config(bg=BG)
        self.main_container.pack_configure(fill="both", expand=True, padx=0, pady=0)

        self.bars = []
        self.districts = []
        self.active_district = None
        self.hit_boxes = []

        self._build_header()
        self._build_body()

    def _build_header(self):
        for widget in self.inner.winfo_children():
            widget.destroy()

        tk.Label(
            self.inner,
            text="Live Bar Map",
            bg=BLUE,
            fg="white",
            font=("Helvetica", 16, "bold"),
        ).pack(side="left")

        right = tk.Frame(self.inner, bg=BLUE)
        right.pack(side="right")

        ctk.CTkButton(
            right,
            text="Back",
            width=120,
            height=34,
            fg_color="#3a8fe8",
            hover_color="#2a7fd8",
            command=self.on_back_clicked,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            right,
            text="Show All",
            width=120,
            height=34,
            fg_color="#5bc8ff",
            hover_color="#3ab8f0",
            command=lambda: self._set_filter(None),
        ).pack(side="right")

    def _build_body(self):
        body = tk.Frame(self.main_container, bg=BG)
        body.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(body, bg="white", highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda _e: self._draw())
        self.canvas.bind("<Button-1>", self._on_canvas_click)
        self.canvas.bind("<Motion>", self._on_canvas_hover)
        self.canvas.bind("<Leave>", lambda _e: self.canvas.delete("tooltip"))

        self.sidebar = tk.Frame(body, bg=PANEL, width=SIDEBAR_W)
        self.sidebar.pack(side="right", fill="y")
        self.sidebar.pack_propagate(False)

        self.filter_frame = tk.Frame(self.sidebar, bg=PANEL)
        self.filter_frame.pack(fill="x", padx=12, pady=(14, 8))

        self.list_frame = tk.Frame(self.sidebar, bg=PANEL)
        self.list_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def on_show(self):
        super().on_show()
        self._load_data()
        self._build_filters()
        self._build_sidebar()
        self._draw()

    def on_back_clicked(self):
        self.controller.nav.go_back(fallback="Customer")

    def _load_data(self):
        rows = self.controller.load_bars_from_json()
        self.bars = [self._make_bar(row, i) for i, row in enumerate(rows)]

        seen = []
        for bar in self.bars:
            district = bar["district"]
            if district and district not in seen:
                seen.append(district)
        self.districts = seen

        if self.active_district not in self.districts:
            self.active_district = None

    def _make_bar(self, row, index):
        bar_id = row.get("bar_id", row.get("id", index + 1))
        district = row.get("district", "")
        capacity = int(row.get("capacity") or 0)

        sensor = {}
        try:
            sensor = self.controller.get_sensor_data_for_bar(bar_id, district) or {}
        except Exception:
            pass

        occ = str(sensor.get("occupancy") or sensor.get("status") or "").lower()
        pct_from_sensor = sensor.get("occupancy_pct")
        has_live_data = occ in OCC or pct_from_sensor is not None

        if occ not in OCC:
            occ = "empty"
        pct = int(pct_from_sensor if pct_from_sensor is not None else OCC[occ][2])

        return {
            "bar_id": bar_id,
            "name": row.get("name", "Bar"),
            "address": row.get("address", ""),
            "district": district,
            "capacity": capacity,
            "occupancy": occ,
            "occupancy_pct": pct if has_live_data else 0,
            "people_count": int(capacity * pct / 100) if has_live_data else None,
            "has_live_data": has_live_data,
        }

    def _set_filter(self, district):
        self.active_district = district
        self._build_filters()
        self._build_sidebar()
        self._draw()

    def _visible_districts(self):
        if self.active_district:
            return [self.active_district]
        return self.districts

    def _visible_bars(self):
        if self.active_district:
            return [b for b in self.bars if b["district"] == self.active_district]
        return self.bars

    def _build_filters(self):
        for widget in self.filter_frame.winfo_children():
            widget.destroy()

        tk.Label(
            self.filter_frame,
            text="District filter",
            bg=PANEL,
            fg=MUTED,
            font=("Helvetica", 10, "bold"),
        ).pack(anchor="w", pady=(0, 8))

        grid = tk.Frame(self.filter_frame, bg=PANEL)
        grid.pack(fill="x")

        buttons = [("All", None)] + [(d.split()[0], d) for d in self.districts]
        for i, (text, district) in enumerate(buttons):
            self._filter_button(grid, text, district, i)

    def _filter_button(self, parent, text, district, index):
        active = self.active_district == district
        ctk.CTkButton(
            parent,
            text=text,
            width=140,
            height=30,
            corner_radius=4,
            fg_color=BLUE if active else "#edf2f7",
            text_color="white" if active else MUTED,
            hover_color="#3a8fe8" if active else "#dbe4ef",
            command=lambda: self._set_filter(district),
        ).grid(row=index // 2, column=index % 2, sticky="ew", padx=3, pady=3)
        parent.columnconfigure(0, weight=1)
        parent.columnconfigure(1, weight=1)

    def _build_sidebar(self):
        for widget in self.list_frame.winfo_children():
            widget.destroy()

        bars = self._visible_bars()
        if not bars:
            tk.Label(
                self.list_frame,
                text="No bars found",
                bg=PANEL,
                fg=MUTED,
                font=("Helvetica", 11),
            ).pack(pady=20)
            return

        current = None
        for bar in sorted(bars, key=lambda b: (b["district"], b["name"])):
            if bar["district"] != current:
                current = bar["district"]
                self._district_title(current)
            self._bar_row(bar)

    def _district_title(self, district):
        tk.Label(
            self.list_frame,
            text=district.upper(),
            bg="#e8f0fe",
            fg="#2563eb",
            anchor="w",
            padx=10,
            pady=6,
            font=("Helvetica", 10, "bold"),
        ).pack(fill="x", pady=(8, 2))

    def _bar_row(self, bar):
        label, color, _pct = OCC[bar["occupancy"]]
        if not bar["has_live_data"]:
            label = "No data"
            color = self._bar_color(bar)

        card = tk.Frame(
            self.list_frame,
            bg=PANEL,
            highlightbackground=BORDER,
            highlightthickness=1,
            padx=10,
            pady=8,
        )
        card.pack(fill="x", pady=4)

        top = tk.Frame(card, bg=PANEL)
        top.pack(fill="x")

        tk.Label(
            top,
            text=bar["name"],
            bg=PANEL,
            fg=TEXT,
            font=("Helvetica", 11, "bold"),
        ).pack(side="left")

        tk.Label(
            top,
            text=label,
            bg="#f7fafc",
            fg=color,
            font=("Helvetica", 8, "bold"),
            padx=6,
        ).pack(side="right")

        if bar["has_live_data"]:
            detail = f'{bar["people_count"]} / {bar["capacity"]} people'
        else:
            detail = f'No live data   Capacity: {bar["capacity"]}'

        tk.Label(
            card,
            text=detail,
            bg=PANEL,
            fg=MUTED,
            anchor="w",
            font=("Helvetica", 9),
        ).pack(fill="x", pady=(4, 0))

        self._bind_bar_click(card, bar)

    def _bind_bar_click(self, widget, bar):
        widget.bind("<Button-1>", lambda _e, b=bar: self._show_bar(b))
        widget.configure(cursor="hand2")
        for child in widget.winfo_children():
            self._bind_bar_click(child, bar)

    def _bar_color(self, bar):
        try:
            index = int(bar["bar_id"]) - 1
        except (TypeError, ValueError):
            index = sum(ord(ch) for ch in bar["name"])
        return BAR_COLORS[index % len(BAR_COLORS)]

    def _draw(self):
        c = self.canvas
        c.delete("all")
        self.hit_boxes = []

        w = c.winfo_width()
        h = c.winfo_height()
        if w < 10 or h < 10:
            return

        self._draw_grid(w, h)

        districts = self._visible_districts()
        if not districts:
            c.create_text(w / 2, h / 2, text="No map data", fill=MUTED)
            return

        boxes = self._district_boxes(w, h, len(districts))
        for i, district in enumerate(districts):
            self._draw_district(district, boxes[i], i)

    def _draw_grid(self, w, h):
        for x in range(0, w, 40):
            self.canvas.create_line(x, 0, x, h, fill="#e2e8f0")
        for y in range(0, h, 40):
            self.canvas.create_line(0, y, w, y, fill="#e2e8f0")

    def _district_boxes(self, w, h, count):
        margin = 28
        gap = 18
        cols = 1 if count == 1 else math.ceil(math.sqrt(count))
        rows = math.ceil(count / cols)
        box_w = (w - margin * 2 - gap * (cols - 1)) / cols
        box_h = (h - margin * 2 - gap * (rows - 1)) / rows

        boxes = []
        for i in range(count):
            row, col = divmod(i, cols)
            x1 = margin + col * (box_w + gap)
            y1 = margin + row * (box_h + gap)
            boxes.append((x1, y1, x1 + box_w, y1 + box_h))
        return boxes

    def _draw_district(self, district, box, color_index):
        x1, y1, x2, y2 = box
        fill, accent = DISTRICT_COLORS[color_index % len(DISTRICT_COLORS)]
        bars = sorted(
            [b for b in self.bars if b["district"] == district],
            key=lambda b: b["name"],
        )

        self.canvas.create_rectangle(x1, y1, x2, y2, fill=fill, outline=accent, width=2)
        self.canvas.create_rectangle(x1, y1, x2, y1 + 38, fill=PANEL, outline="")
        self.canvas.create_text(
            x1 + 14,
            y1 + 19,
            text=district.upper(),
            fill=accent,
            anchor="w",
            font=("Helvetica", 10, "bold"),
        )
        self.canvas.create_text(
            x2 - 14,
            y1 + 19,
            text=f"{len(bars)} bars",
            fill=MUTED,
            anchor="e",
            font=("Helvetica", 9, "bold"),
        )

        if not bars:
            return

        inner_x1 = x1 + 20
        inner_y1 = y1 + 56
        inner_x2 = x2 - 20
        inner_y2 = y2 - 20
        cols = max(1, int((inner_x2 - inner_x1) // (CARD_W + 14)))
        rows = math.ceil(len(bars) / cols)
        cell_w = (inner_x2 - inner_x1) / cols
        cell_h = (inner_y2 - inner_y1) / max(rows, 1)

        for i, bar in enumerate(bars):
            row, col = divmod(i, cols)
            row_count = min(cols, len(bars) - row * cols)
            row_width = row_count * cell_w
            row_x = inner_x1 + max(0, (inner_x2 - inner_x1 - row_width) / 2)
            cx = row_x + col * cell_w + cell_w / 2
            cy = inner_y1 + row * cell_h + cell_h / 2
            self._draw_bar_card(bar, cx, cy)

    def _draw_bar_card(self, bar, cx, cy):
        label, color, _pct = OCC[bar["occupancy"]]
        if not bar["has_live_data"]:
            color = self._bar_color(bar)

        x1 = cx - CARD_W / 2
        y1 = cy - CARD_H / 2
        x2 = cx + CARD_W / 2
        y2 = cy + CARD_H / 2

        self.canvas.create_rectangle(x1, y1, x2, y2, fill=PANEL, outline=BORDER)
        self.canvas.create_rectangle(x1, y1, x2, y1 + 5, fill=color, outline="")
        self.canvas.create_oval(cx - 13, y1 + 16, cx + 13, y1 + 42, outline=color, width=2)
        self.canvas.create_text(
            cx,
            y1 + 29,
            text=bar["name"][:1].upper(),
            fill=color,
            font=("Helvetica", 9, "bold"),
        )
        self.canvas.create_text(
            cx,
            y2 - 10,
            text=bar["name"],
            fill=TEXT,
            width=CARD_W - 8,
            font=("Helvetica", 7, "bold"),
        )
        self.hit_boxes.append((x1, y1, x2, y2, bar))

    def _on_canvas_click(self, event):
        for x1, y1, x2, y2, bar in self.hit_boxes:
            if x1 <= event.x <= x2 and y1 <= event.y <= y2:
                self._show_bar(bar)
                return

    def _on_canvas_hover(self, event):
        for x1, y1, x2, y2, bar in self.hit_boxes:
            if x1 <= event.x <= x2 and y1 <= event.y <= y2:
                self._draw_tooltip(event.x, event.y, bar)
                return
        self.canvas.delete("tooltip")

    def _draw_tooltip(self, x, y, bar):
        self.canvas.delete("tooltip")

        if bar["has_live_data"]:
            crowd = f'{bar["people_count"]} / {bar["capacity"]} people'
        else:
            crowd = f'No live data | Capacity: {bar["capacity"]}'

        lines = [
            bar["name"],
            bar["district"],
            bar["address"],
            crowd,
        ]

        width = max(170, max(len(line) for line in lines) * 7 + 24)
        height = 82
        canvas_w = self.canvas.winfo_width()
        canvas_h = self.canvas.winfo_height()
        tx = min(x + 16, canvas_w - width - 8)
        ty = min(y + 16, canvas_h - height - 8)
        tx = max(8, tx)
        ty = max(8, ty)

        self.canvas.create_rectangle(
            tx, ty, tx + width, ty + height,
            fill=PANEL, outline=BORDER, tags="tooltip",
        )
        for i, line in enumerate(lines):
            self.canvas.create_text(
                tx + 12,
                ty + 12 + i * 18,
                text=line,
                anchor="nw",
                fill=TEXT if i == 0 else MUTED,
                font=("Helvetica", 9, "bold" if i == 0 else "normal"),
                tags="tooltip",
            )

    def _show_bar(self, bar):
        color = self._bar_color(bar) if not bar["has_live_data"] else OCC[bar["occupancy"]][1]
        if bar["has_live_data"]:
            crowd = f'{bar["people_count"]} / {bar["capacity"]} people'
            status = OCC[bar["occupancy"]][0]
        else:
            crowd = f'Capacity: {bar["capacity"]}'
            status = "No live data"

        popup = tk.Toplevel(self)
        popup.title(bar["name"])
        popup.geometry("360x300")
        popup.resizable(False, False)
        popup.configure(bg="#f8fafc")

        popup.update_idletasks()
        x = self.winfo_toplevel().winfo_x() + 90
        y = self.winfo_toplevel().winfo_y() + 90
        popup.geometry(f"360x300+{x}+{y}")

        header = tk.Frame(popup, bg=color, height=78)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header,
            text=bar["name"],
            bg=color,
            fg="white",
            font=("Helvetica", 18, "bold"),
        ).pack(anchor="w", padx=20, pady=(16, 0))
        tk.Label(
            header,
            text=bar["district"],
            bg=color,
            fg="#eef6ff",
            font=("Helvetica", 10),
        ).pack(anchor="w", padx=20)

        body = tk.Frame(popup, bg="#f8fafc")
        body.pack(fill="both", expand=True, padx=18, pady=16)

        chip = tk.Label(
            body,
            text=status,
            bg="#ffffff",
            fg=color,
            padx=10,
            pady=4,
            font=("Helvetica", 9, "bold"),
        )
        chip.pack(anchor="w", pady=(0, 12))

        self._popup_row(body, "Address", bar["address"])
        self._popup_row(body, "Crowd", crowd)
        if bar["has_live_data"]:
            self._popup_row(body, "Level", f'{bar["occupancy_pct"]}%')

        tk.Button(
            body,
            text="Close",
            bg=color,
            fg="white",
            activebackground=color,
            activeforeground="white",
            relief="flat",
            bd=0,
            cursor="hand2",
            font=("Helvetica", 10, "bold"),
            command=popup.destroy,
        ).pack(fill="x", side="bottom", ipady=8, pady=(14, 0))

    def _popup_row(self, parent, label, value):
        row = tk.Frame(parent, bg="#f8fafc")
        row.pack(fill="x", pady=5)
        tk.Label(
            row,
            text=label,
            bg="#f8fafc",
            fg=MUTED,
            width=10,
            anchor="w",
            font=("Helvetica", 9),
        ).pack(side="left")
        tk.Label(
            row,
            text=value,
            bg="#f8fafc",
            fg=TEXT,
            anchor="w",
            font=("Helvetica", 10, "bold"),
            wraplength=220,
            justify="left",
        ).pack(side="left", fill="x", expand=True)
