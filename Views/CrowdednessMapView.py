import tkinter as tk
from tkinter import Scrollbar, Listbox, END
from Views.BaseView import BaseView
import customtkinter as ctk

class CrowdednessMapView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Map Loaded")

        self.map_button.destroy()
        self.welcome_text.destroy()
        self.sub_role_label.destroy()
        self.hide_subtitle()

        # Header
        self.header.configure(fg_color="#4da6ff", height=80)
        self.header.pack_propagate(False)
        self.header_wrap.configure(bg="#f0f4f8")
        self.inner.configure(bg="#4da6ff")

        for widget in self.inner.winfo_children():
            widget.grid_forget()
            widget.pack_forget()

        self.inner.grid_rowconfigure(0, weight=1)
        self.inner.grid_columnconfigure(0, weight=1)
        self.inner.grid_columnconfigure(1, weight=0)
        self.inner.grid_columnconfigure(2, weight=0)

        self.role_label = tk.Label(
            self.inner,
            text="Live Bar Crowdedness Map",
            font=("Helvetica", 20, "bold"),
            bg="#4da6ff",
            fg="white"
        )
        self.role_label.grid(row=0, column=0, sticky="w", padx=20, pady=10)

        self.update_label = tk.Label(
            self.inner,
            text="Last updated: --:--:--",
            font=("Helvetica", 10),
            bg="#4da6ff",
            fg="#cce5ff",
        )
        self.update_label.grid(row=0, column=1, sticky="e", padx=(0, 10), pady=10)

        self.back_btn = ctk.CTkButton(
            self.inner,
            text="← Back",
            font=("Helvetica", 11),
            fg_color="#1e88e5",
            hover_color="#1669c1",
            text_color="white",
            corner_radius=10,
            height=36,
            width=100,
            command=self.on_back_clicked
        )
        self.back_btn.grid(row=0, column=2, sticky="e", padx=(10, 5), pady=10)

        # Main body
        self.main_container.config(bg="#f0f4f8")
        self.main_frame.config(bg="#f0f4f8")

        self.main_container.grid_rowconfigure(0, weight=1)
        self.main_container.grid_columnconfigure(0, weight=4)
        self.main_container.grid_columnconfigure(1, weight=1)

        # Map frame
        self.map_frame = ctk.CTkFrame(
            self.main_container,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0"
        )
        self.map_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        # Canvas for the map
        self.canvas = tk.Canvas(
            self.map_frame,
            bg="white",
            highlightthickness=0
        )
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=16, pady=16)
        self.canvas.bind("<Configure>", lambda e: self._draw_map())

        # Tooltip label
        self.tooltip = tk.Label(
            self.map_frame,
            text="",
            bg="#1e293b",
            fg="white",
            font=("Helvetica", 10),
            padx=10,
            pady=6,
            relief="flat",
            justify="left"
        )

        # Sidebar
        self.sidebar_frame = ctk.CTkFrame(
            self.main_container,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0",
            width=300
        )
        self.sidebar_frame.grid(row=0, column=1, sticky="nsew")
        self.sidebar_frame.grid_propagate(False)

        # Crowdedness Levels title
        tk.Label(
            self.sidebar_frame,
            text="Crowdedness Levels",
            font=("Helvetica", 13, "bold"),
            bg="white",
            fg="#2d3748",
        ).pack(anchor="w", padx=16, pady=(16, 8))

        # Legend
        crowd_levels = [
            {"color": "#10b981", "label": "Empty",    "range": "0–20%"},
            {"color": "#34d399", "label": "Quiet",    "range": "20–40%"},
            {"color": "#fbbf24", "label": "Moderate", "range": "40–60%"},
            {"color": "#fb923c", "label": "Busy",     "range": "60–80%"},
            {"color": "#ef4444", "label": "Packed",   "range": "80–100%"},
        ]

        for level in crowd_levels:
            row = tk.Frame(self.sidebar_frame, bg="white")
            row.pack(fill=tk.X, padx=16, pady=4)

            dot = tk.Canvas(row, width=12, height=12, bg="white",
                            highlightthickness=0)
            dot.pack(side=tk.LEFT, padx=(0, 10))
            dot.create_oval(1, 1, 11, 11, fill=level["color"], outline="")

            tk.Label(
                row,
                text=level["label"],
                font=("Helvetica", 11, "bold"),
                bg="white",
                fg="#2d3748"
            ).pack(side=tk.LEFT)

            tk.Label(
                row,
                text=level["range"],
                font=("Helvetica", 10),
                bg="white",
                fg="#a0aec0"
            ).pack(side=tk.RIGHT)

            tk.Frame(self.sidebar_frame, bg="#e2e8f0", height=1).pack(
                fill=tk.X, padx=16
            )

        # Divider
        tk.Frame(self.sidebar_frame, bg="#e2e8f0", height=1).pack(
            fill=tk.X, padx=16, pady=(8, 0)
        )

        # Bars list label
        self.bars_label = tk.Label(
            self.sidebar_frame,
            text="All Bars",
            font=("Helvetica", 13, "bold"),
            bg="white",
            fg="#2d3748",
        )
        self.bars_label.pack(anchor="w", padx=16, pady=(12, 8))

        # Bars list
        self.list_container = tk.Frame(self.sidebar_frame, bg="white")
        self.list_container.pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 16))

        self.scrollbar = Scrollbar(self.list_container)
        self.scrollbar.pack(side="right", fill="y")

        self.mylist = Listbox(
            self.list_container,
            yscrollcommand=self.scrollbar.set,
            bg="white",
            fg="#2d3748",
            font=("Helvetica", 11),
            relief="flat",
            borderwidth=0,
            highlightthickness=0,
            selectbackground="#E6F1FB",
            selectforeground="#0C447C"
        )
        self.mylist.pack(side="left", fill="both", expand=True)
        self.scrollbar.config(command=self.mylist.yview)

        self._bars_data = []

    def on_show(self):
        current_user = self.controller.model.current_user
        user_role = current_user.role if current_user else ""

        self.bars_label.config(
            text="Your Bar(s)" if user_role == "bar_owner" else "All Bars"
        )

        self._bars_data = self.controller.load_bars_for_map()

        self.mylist.delete(0, END)
        for bar in self._bars_data:
            self.mylist.insert(END, bar.get("name"))

        self._draw_map()

    def _get_color(self, pct):
        if pct < 20:  return "#10b981"
        if pct < 40:  return "#34d399"
        if pct < 60:  return "#fbbf24"
        if pct < 80:  return "#fb923c"
        return "#ef4444"

    def _get_level(self, pct):
        if pct < 20:  return "Empty"
        if pct < 40:  return "Quiet"
        if pct < 60:  return "Moderate"
        if pct < 80:  return "Busy"
        return "Packed"

    def _draw_map(self):
        self.canvas.delete("all")
        if not self._bars_data:
            self.canvas.create_text(
                self.canvas.winfo_width() / 2,
                self.canvas.winfo_height() / 2,
                text="No bars to display",
                fill="#a0aec0",
                font=("Helvetica", 13)
            )
            return

        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        if w < 10 or h < 10:
            return

        # Draw street
        street_y = h // 2
        self.canvas.create_rectangle(
            20, street_y - 25,
            w - 20, street_y + 25,
            fill="#d1d5db", outline=""
        )
        self.canvas.create_text(
            w // 2, street_y,
            text="STREET OF BARS",
            fill="#6b7280",
            font=("Helvetica", 9)
        )

        # Position bars evenly along the street
        bar_w, bar_h = 100, 70
        n = len(self._bars_data)
        spacing = (w - 40) / (n + 1)

        self._bar_rects = []

        for i, bar in enumerate(self._bars_data):
            pct = bar.get("occupancy_pct", 0)
            color = self._get_color(pct)
            x = int(20 + spacing * (i + 1))
            # Alternate above and below the street
            y = street_y - 80 if i % 2 == 0 else street_y + 40

            # Connector line
            line_y = street_y - 25 if i % 2 == 0 else street_y + 25
            self.canvas.create_line(
                x, line_y,
                x, y + (bar_h if i % 2 != 0 else 0),
                fill="#9ca3af", width=1, dash=(3, 3)
            )

            # Bar block
            x1, y1 = x - bar_w // 2, y
            x2, y2 = x + bar_w // 2, y + bar_h

            rect = self.canvas.create_rectangle(
                x1, y1, x2, y2,
                fill=color,
                outline=color,
                width=2
            )

            self.canvas.create_text(
                x, y1 + 16,
                text=bar["name"],
                fill="#1e293b",
                font=("Helvetica", 9, "bold"),
                width=bar_w - 10
            )
            self.canvas.create_text(
                x, y1 + 38,
                text=f"{pct}%",
                fill=color,
                font=("Helvetica", 14, "bold")
            )
            self.canvas.create_text(
                x, y1 + 56,
                text=f"{bar['people_count']}/{bar['capacity']} guests",
                fill="#64748b",
                font=("Helvetica", 8)
            )

            self._bar_rects.append((rect, x1, y1, x2, y2, bar))

        # Bind hover
        self.canvas.bind("<Motion>", self._on_mouse_move)
        self.canvas.bind("<Leave>", lambda e: self.tooltip.place_forget())

    def _on_mouse_move(self, event):
        for rect, x1, y1, x2, y2, bar in self._bar_rects:
            if x1 <= event.x <= x2 and y1 <= event.y <= y2:
                pct = bar.get("occupancy_pct", 0)
                self.tooltip.config(
                    text=f"{bar['name']}\n"
                         f"People: {bar['people_count']} / {bar['capacity']}\n"
                         f"Occupancy: {pct}%\n"
                         f"Status: {self._get_level(pct)}"
                )
                self.tooltip.place(x=event.x + 12, y=event.y + 12)
                return
        self.tooltip.place_forget()

    def on_back_clicked(self):
        self.controller.nav.go_back(fallback="Customer")