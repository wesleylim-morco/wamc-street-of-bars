import tkinter as tk
import customtkinter as ctk
from Views.BaseView import BaseView
from PIL import Image, ImageTk

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


class PoliceOfficerView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Police Officer Loaded")

        self.sub_role_label.config(text="District Monitoring Unit")
        self.role_label.config(text="Police Officer")
        self.subtitle_label.config(
            text="🔒 Live monitoring feed — read only. Data refreshes automatically."
        )

        self._scroll_canvas = None
        self._scroll_frame = None
        self._scrollbar = None

    def _setup_scroll(self):
        if self._scroll_canvas:
            self._scroll_canvas.destroy()
        if self._scrollbar:
            self._scrollbar.destroy()

        container = self.main_container.master
        self.main_container.pack_forget()

        self._scrollbar = tk.Scrollbar(container, orient="vertical", cursor="arrow")
        self._scrollbar.pack(side="right", fill="y")

        self._scroll_canvas = tk.Canvas(
            container,
            bg="#f0f4f8",
            highlightthickness=0,
            yscrollcommand=self._scrollbar.set
        )
        self._scroll_canvas.pack(side="left", fill="both", expand=True)

        self._scrollbar.config(command=self._scroll_canvas.yview)

        self._scroll_frame = tk.Frame(self._scroll_canvas, bg="#f0f4f8")
        self._canvas_window = self._scroll_canvas.create_window(
            (0, 0), window=self._scroll_frame, anchor="nw"
        )

        def on_frame_configure(event):
            self._scroll_canvas.configure(
                scrollregion=self._scroll_canvas.bbox("all")
            )

        def on_canvas_configure(event):
            self._scroll_canvas.itemconfig(
                self._canvas_window, width=event.width
            )

        self._scroll_frame.bind("<Configure>", on_frame_configure)
        self._scroll_canvas.bind("<Configure>", on_canvas_configure)

        self._scroll_canvas.bind_all("<MouseWheel>", lambda e: self._scroll_canvas.yview_scroll(int(-1 * (e.delta / 120)), "units"))
        self._scroll_canvas.bind_all("<Button-4>", lambda e: self._scroll_canvas.yview_scroll(-1, "units"))
        self._scroll_canvas.bind_all("<Button-5>", lambda e: self._scroll_canvas.yview_scroll(1, "units"))

        self.main_container = self._scroll_frame

    def on_show(self):
        super().on_show()

        if self._scroll_canvas is None:
            self._setup_scroll()

        self.clear_main()
        self.build_dashboard()

    def build_dashboard(self):
        self.build_stats_row()
        self.build_districts()

    def build_stats_row(self):
        stats = self.controller.get_police_stats()

        row = tk.Frame(self.main_container, bg="#f0f4f8")
        row.pack(fill="x", pady=(0, 16))
        for i in range(4):
            row.columnconfigure(i, weight=1)

        cards = [
            ("Active cameras",    stats.get("active_cameras", 0),      "#378ADD"),
            ("Open alerts",       stats.get("open_alerts", 0),         "#E24B4A"),
            ("Districts monitored", stats.get("districts_monitored", 0), "#378ADD"),
            ("Total bars",        stats.get("total_bars", 0),          "#378ADD"),
        ]

        for i, (label, value, accent_color) in enumerate(cards):
            padx_left  = 0 if i == 0 else 5
            padx_right = 0 if i == 3 else 5

            # Outer white rounded card
            card = ctk.CTkFrame(
                row,
                fg_color="white",
                corner_radius=12,
                border_width=1,
                border_color="#e2e8f0"
            )
            card.grid(row=0, column=i, padx=(padx_left, padx_right), sticky="nsew")

            inner = tk.Frame(card, bg="white")
            inner.pack(fill="both", expand=True, padx=(0, 12), pady=12)

            # Colored left accent stripe
            stripe = tk.Frame(inner, bg=accent_color, width=4)
            stripe.pack(side="left", fill="y", padx=(10, 12))
            stripe.pack_propagate(False)

            text_block = tk.Frame(inner, bg="white")
            text_block.pack(side="left", fill="both", expand=True)

            tk.Label(
                text_block,
                text=label,
                fg="#718096", bg="white",
                font=("Helvetica", 11)
            ).pack(anchor="w")

            value_color = "#E24B4A" if accent_color == "#E24B4A" else "#2d3748"
            tk.Label(
                text_block,
                text=str(value),
                fg=value_color, bg="white",
                font=("Helvetica", 22, "bold")
            ).pack(anchor="w")

    def build_districts(self):
        districts = self.controller.get_police_bars_by_district()

        if not districts:
            tk.Label(
                self.main_container,
                text="No district data available.",
                fg="#718096", bg="#f0f4f8",
                font=("Helvetica", 13)
            ).pack(anchor="w", pady=20)
            return

        for district_data in districts:
            self.build_district_section(district_data)

    def build_district_section(self, district_data: dict):
        district_name = district_data["district_name"]
        bars = district_data["bars"]

        section = ctk.CTkFrame(
            self.main_container,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0"
        )
        section.pack(fill="x", pady=(0, 12))

        # District header
        header = tk.Frame(section, bg="white")
        header.pack(fill="x", padx=16, pady=(14, 12))

        tk.Label(
            header,
            text=district_name,
            fg="#2d3748", bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(side="left")

        bar_count = len(bars)
        alert_count = sum(1 for b in bars if b["alerts"])

        tk.Label(
            header,
            text=f"{bar_count} bar{'s' if bar_count != 1 else ''}",
            fg="#a0aec0", bg="white",
            font=("Helvetica", 11)
        ).pack(side="left", padx=(10, 0))

        if alert_count > 0:
            tk.Label(
                header,
                text=f"⚠ {alert_count} alert{'s' if alert_count != 1 else ''}",
                fg="#791F1F", bg="#FCEBEB",
                font=("Helvetica", 10, "bold"),
                padx=8, pady=3
            ).pack(side="right")

        tk.Frame(section, bg="#e2e8f0", height=1).pack(fill="x", padx=16, pady=(0, 12))

        # Bar cards grid
        grid = tk.Frame(section, bg="white")
        grid.pack(fill="x", padx=16, pady=(0, 16))

        cols = 3
        for i in range(cols):
            grid.columnconfigure(i, weight=1)

        for idx, bar in enumerate(bars):
            col = idx % cols
            row_num = idx // cols
            self.build_bar_card(grid, bar, row_num, col, cols, idx, len(bars))

    def build_bar_card(self, parent, bar: dict, row_num: int, col: int, cols: int, idx: int, total: int):
        occupancy = bar.get("occupancy", "empty")
        aqi = bar.get("aqi", 0)
        alerts = bar.get("alerts", [])

        has_crowd = "Crowd alert" in alerts
        has_air = aqi > 100

        if has_crowd or has_air:
            if occupancy in ("busy", "packed"):
                border_color = "#F09595"
                bg_color = "#FCEBEB"
                name_color = "#791F1F"
                addr_color = "#A32D2D"
                cam_bg = "#f7d8d8"
                cam_text_color = "#A32D2D"
            else:
                border_color = "#FAC775"
                bg_color = "#FAEEDA"
                name_color = "#633806"
                addr_color = "#854F0B"
                cam_bg = "#f5e6c8"
                cam_text_color = "#854F0B"
        else:
            border_color = "#e2e8f0"
            bg_color = "white"
            name_color = "#2d3748"
            addr_color = "#a0aec0"
            cam_bg = "#edf2f7"
            cam_text_color = "#378ADD"

        padx_left = 0 if col == 0 else 4
        padx_right = 0 if col == cols - 1 else 4
        last_row_start = (total // cols) * cols
        is_last_row = idx >= last_row_start
        pady_bottom = 0 if is_last_row else 8

        card = tk.Frame(
            parent,
            bg=bg_color,
            highlightbackground=border_color,
            highlightthickness=1
        )
        card.grid(
            row=row_num, column=col,
            padx=(padx_left, padx_right),
            pady=(0, pady_bottom),
            sticky="nsew"
        )

        # Bar name + address
        tk.Label(card, text=bar["name"],
                 fg=name_color, bg=bg_color,
                 font=("Helvetica", 12, "bold")).pack(anchor="w", padx=12, pady=(12, 0))
        tk.Label(card, text=bar.get("address", ""),
                 fg=addr_color, bg=bg_color,
                 font=("Helvetica", 10)).pack(anchor="w", padx=12, pady=(0, 8))

        tk.Frame(card, bg=border_color, height=1).pack(fill="x", padx=12, pady=(0, 8))

        # Occupancy badge
        occ_row = tk.Frame(card, bg=bg_color)
        occ_row.pack(fill="x", padx=12, pady=(0, 4))
        tk.Label(occ_row, text="👥  Occupancy:",
                 fg="#4a5568", bg=bg_color,
                 font=("Helvetica", 10)).pack(side="left")

        occ_colors = {
            "empty":    ("#27500A", "#EAF3DE"),
            "quiet":    ("#27500A", "#EAF3DE"),
            "moderate": ("#633806", "#FAEEDA"),
            "busy":     ("#791F1F", "#FCEBEB"),
            "packed":   ("#791F1F", "#FCEBEB"),
        }
        occ_fg, occ_bg = occ_colors.get(occupancy, ("#718096", "#f0f4f8"))
        tk.Label(occ_row, text=occupancy.title(),
                 fg=occ_fg, bg=occ_bg,
                 font=("Helvetica", 10, "bold"),
                 padx=6, pady=2).pack(side="right")

        # AQI badge
        aqi_row = tk.Frame(card, bg=bg_color)
        aqi_row.pack(fill="x", padx=12, pady=(0, 8))
        tk.Label(aqi_row, text="🌿  AQI:",
                 fg="#4a5568", bg=bg_color,
                 font=("Helvetica", 10)).pack(side="left")

        if aqi <= 50:
            aqi_fg, aqi_bg, aqi_label = "#27500A", "#EAF3DE", f"{aqi} — Good"
        elif aqi <= 100:
            aqi_fg, aqi_bg, aqi_label = "#633806", "#FAEEDA", f"{aqi} — Moderate"
        else:
            aqi_fg, aqi_bg, aqi_label = "#791F1F", "#FCEBEB", f"{aqi} — Poor"

        tk.Label(aqi_row, text=aqi_label,
                 fg=aqi_fg, bg=aqi_bg,
                 font=("Helvetica", 10, "bold"),
                 padx=6, pady=2).pack(side="right")

        # Alert tags
        if alerts:
            alert_row = tk.Frame(card, bg=bg_color)
            alert_row.pack(fill="x", padx=12, pady=(0, 8))
            for alert_text in alerts:
                tk.Label(alert_row, text=f"⚠ {alert_text}",
                         fg="#791F1F", bg="#F7C1C1",
                         font=("Helvetica", 9, "bold"),
                         padx=5, pady=2).pack(side="left", padx=(0, 4))

        # Camera feed area
        camera_active = bar.get("camera_active", False)

        cam_frame = tk.Frame(card, bg=cam_bg, height=64,
                             cursor="hand2" if camera_active else "arrow")
        cam_frame.pack(fill="x", padx=12, pady=(0, 12))
        cam_frame.pack_propagate(False)

        if camera_active:
            cam_label = tk.Label(
                cam_frame,
                text="🎥  Click to view camera feed",
                fg=cam_text_color, bg=cam_bg,
                font=("Helvetica", 10)
            )
            cam_label.place(relx=0.5, rely=0.5, anchor="center")
            cam_frame.bind("<Button-1>", lambda e, b=bar: self.open_camera_modal(
                b["name"], b.get("image_blob"), b.get("occupancy", "empty")))
            cam_label.bind("<Button-1>", lambda e, b=bar: self.open_camera_modal(
                b["name"], b.get("image_blob"), b.get("occupancy", "empty")))
        else:
            tk.Label(
                cam_frame,
                text="📷  Camera offline",
                fg="#a0aec0", bg=cam_bg,
                font=("Helvetica", 10)
            ).place(relx=0.5, rely=0.5, anchor="center")

    def open_camera_modal(self, bar_name: str, image_blob: bytes, occupancy: str):
        modal = tk.Toplevel(self)
        modal.title(f"{bar_name} — Camera Feed")
        modal.geometry("520x400")
        modal.resizable(False, False)
        modal.configure(bg="white")
        modal.grab_set()

        header = tk.Frame(modal, bg="white")
        header.pack(fill="x", padx=20, pady=(16, 0))

        tk.Label(
            header,
            text=f"{bar_name} — Camera Feed",
            fg="#2d3748", bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(side="left")

        tk.Button(
            header,
            text="✕",
            fg="#718096", bg="white",
            font=("Helvetica", 12),
            bd=0, cursor="hand2",
            command=modal.destroy
        ).pack(side="right")

        tk.Label(
            modal,
            text="Outdoor seating area",
            fg="#a0aec0", bg="white",
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=20, pady=(2, 12))

        img_frame = tk.Frame(modal, bg="#f0f4f8", width=480, height=240)
        img_frame.pack(padx=20)
        img_frame.pack_propagate(False)

        if image_blob:
            try:
                img = Image.open(io.BytesIO(image_blob))
                img.thumbnail((480, 240))
                photo = ImageTk.PhotoImage(img)
                lbl = tk.Label(img_frame, image=photo, bg="#f0f4f8")
                lbl.image = photo
                lbl.place(relx=0.5, rely=0.5, anchor="center")
            except Exception as e:
                print(f"Error loading image blob: {e}")
                tk.Label(
                    img_frame,
                    text="⚠️  Could not load image",
                    fg="#a0aec0", bg="#f0f4f8",
                    font=("Helvetica", 11)
                ).place(relx=0.5, rely=0.5, anchor="center")
        else:
            tk.Label(
                img_frame,
                text="📷  No camera image available",
                fg="#a0aec0", bg="#f0f4f8",
                font=("Helvetica", 11)
            ).place(relx=0.5, rely=0.5, anchor="center")

        footer = tk.Frame(modal, bg="white")
        footer.pack(fill="x", padx=20, pady=(12, 16))

        dot_canvas = tk.Canvas(footer, width=8, height=8, bg="white", highlightthickness=0)
        dot_canvas.pack(side="left", padx=(0, 6))
        dot_canvas.create_oval(1, 1, 7, 7, fill="#639922", outline="")

        tk.Label(footer, text="Feed active",
                 fg="#718096", bg="white",
                 font=("Helvetica", 10)).pack(side="left")

        occ_colors = {
            "empty":    ("#27500A", "#EAF3DE"),
            "quiet":    ("#27500A", "#EAF3DE"),
            "moderate": ("#633806", "#FAEEDA"),
            "busy":     ("#791F1F", "#FCEBEB"),
            "packed":   ("#791F1F", "#FCEBEB"),
        }
        occ_fg, occ_bg = occ_colors.get(occupancy, ("#718096", "#f0f4f8"))

        tk.Label(
            footer,
            text=occupancy.title(),
            fg=occ_fg, bg=occ_bg,
            font=("Helvetica", 11, "bold"),
            padx=8, pady=3
        ).pack(side="right")