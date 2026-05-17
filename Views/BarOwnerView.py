import io
import tkinter as tk
import customtkinter as ctk
from Views.BaseView import BaseView
from PIL import Image, ImageTk

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


class BarOwnerView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Bar Owner Loaded")

        self.sub_role_label.config(
            text=self._t("sub_role", default="Smart Venue Dashboard", area="header")
        )
        self.role_label.config(
            text=self._t("role", default="Bar Owner", area="header")
        )
        self.subtitle_label.config(
            text=self._t(
                "subtitle",
                default="📡 Automatic monitoring from the sensor hub.\nDisplay-only dashboard.",
                area="main",
            )
        )

        self._scroll_canvas = None
        self._scroll_frame = None
        self._scrollbar = None

    def _setup_scroll(self):
        """Replace main_container content area with a scrollable canvas."""

        # Clear existing widgets inside main_container
        for widget in self.main_container.winfo_children():
            widget.destroy()

        # Make main_container expandable
        self.main_container.grid_rowconfigure(0, weight=1)
        self.main_container.grid_columnconfigure(0, weight=1)
        self.main_container.grid_columnconfigure(1, weight=0)

        # Scrollable canvas
        self._scroll_canvas = tk.Canvas(
            self.main_container,
            bg="#f0f4f8",
            highlightthickness=0
        )
        self._scroll_canvas.grid(row=0, column=0, sticky="nsew")

        # Scrollbar
        self._scrollbar = tk.Scrollbar(
            self.main_container,
            orient="vertical",
            cursor="arrow",
            command=self._scroll_canvas.yview
        )
        self._scrollbar.grid(row=0, column=1, sticky="ns")

        self._scroll_canvas.configure(yscrollcommand=self._scrollbar.set)

        # Inner scroll frame
        self._scroll_frame = tk.Frame(
            self._scroll_canvas,
            bg="#f0f4f8"
        )

        self._canvas_window = self._scroll_canvas.create_window(
            (0, 0),
            window=self._scroll_frame,
            anchor="nw"
        )

        def on_frame_configure(event):
            self._scroll_canvas.configure(
                scrollregion=self._scroll_canvas.bbox("all")
            )

        def on_canvas_configure(event):
            self._scroll_canvas.itemconfig(
                self._canvas_window,
                width=event.width
            )

        self._scroll_frame.bind("<Configure>", on_frame_configure)
        self._scroll_canvas.bind("<Configure>", on_canvas_configure)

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

        if hasattr(self, "update_district_badge"):
            self.update_district_badge()

    def _t(self, key: str, default: str = "", area: str | None = None) -> str:
        return self.controller.t("bar_owner", key, default=default, area=area)

    def set_language(self, lang: str) -> None:
        if hasattr(self, "welcome_text") and self.welcome_text.winfo_exists():
            self.welcome_text.config(text=self.controller.get_current_user())
        
        self.sub_role_label.config(
            text=self._t("sub_role", default="Smart Venue Dashboard", area="header")
        )
        self.role_label.config(
            text=self._t("role", default="Bar Owner", area="header")
        )
        self.subtitle_label.config(
            text=self._t(
                "subtitle",
                default="📡 Automatic monitoring from the sensor hub.\nDisplay-only dashboard.",
                area="main",
            )
        )
        self.clear_main()
        self.build_dashboard()

    def build_dashboard(self):
        bars_with_sensors = self.controller.get_bar_sensor_data_for_owner()

        if not bars_with_sensors:
            tk.Label(
                self.main_container,
                text=self._t(
                    "no_bar_assigned",
                    default="No bar assigned to your account yet.",
                    area="main",
                ),
                fg="#718096",
                bg="#f0f4f8",
                font=("Helvetica", 13)
            ).pack(anchor="w", pady=20)
            return

        if len(bars_with_sensors) == 1:
            bar = bars_with_sensors[0]["bar"]
            self.role_label.config(
                text=f"{self._t('role', default='Bar Owner', area='header')} — {bar['name']}"
            )
            self.sub_role_label.config(
                text=f"{self._t('sub_role', default='Smart Venue Dashboard', area='header')} · {bar['district']}"
            )
        else:
            self.role_label.config(
                text=f"{self._t('role', default='Bar Owner', area='header')} — {self._t('multiple_bars', default='Multiple Bars', area='main')}"
            )
            self.sub_role_label.config(
                text=self._t('sub_role', default='Smart Venue Dashboard', area='header')
            )

        for entry in bars_with_sensors:
            bar = entry["bar"]
            sensor_data = entry["sensors"]

            lux_value = sensor_data.get("lux_value", 1000)
            aqi_value = sensor_data.get("aqi_value", 50)
            capacity = bar.get("capacity") or 160
            occupancy = sensor_data.get("occupancy", "empty")
            people_count = sensor_data.get("people_count", 0)
            image_blob = sensor_data.get("image_blob", None)  # ← NEW

            bar_header = tk.Frame(self.main_container, bg="#f0f4f8")
            bar_header.pack(fill="x", pady=(0, 8))

            tk.Label(
                bar_header,
                text=self._t(
                    "bar_header",
                    default=f"📍 {bar['name']} — {bar['district']}",
                    area="main",
                ).format(name=bar['name'], district=bar['district']),
                fg="#2d3748",
                bg="#f0f4f8",
                font=("Helvetica", 13, "bold")
            ).pack(side="left")

            tk.Label(
                bar_header,
                text=bar.get("address", ""),
                fg="#a0aec0",
                bg="#f0f4f8",
                font=("Helvetica", 11)
            ).pack(side="left", padx=(10, 0))

            grid = tk.Frame(self.main_container, bg="#f0f4f8")
            grid.pack(fill="x", pady=(0, 8))
            grid.columnconfigure(0, weight=1)
            grid.columnconfigure(1, weight=1)
            grid.columnconfigure(2, weight=1)

            self.build_light_card(grid, lux_value)
            self.build_air_card(grid, aqi_value)
            self.build_crowd_card(grid, people_count, capacity, occupancy, image_blob, bar["name"])  # ← NEW

            tk.Frame(
                self.main_container,
                bg="#e2e8f0",
                height=1
            ).pack(fill="x", pady=(0, 16))

        self.build_info_card()

    def build_light_card(self, parent, lux_value: float = 1000):
        card = ctk.CTkFrame(
            parent,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0"
        )
        card.grid(row=0, column=0, padx=(0, 8), sticky="nsew")

        tk.Label(
            card, text=self._t("light_title", default="Ambient Light & Outdoor Lights", area="main"),
            fg="#2d3748", bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(anchor="w", padx=16, pady=(16, 2))

        tk.Label(
            card, text=self._t("light_desc", default="LDR sensor decides when facade lights turn on.", area="main"),
            fg="#a0aec0", bg="white", font=("Helvetica", 10)
        ).pack(anchor="w", padx=16, pady=(0, 12))

        metric = tk.Frame(card, bg="white")
        metric.pack(fill="x", padx=16)

        tk.Label(metric, text="💡", bg="white",
                 font=("Helvetica", 16)).pack(side="left", padx=(0, 6))
        tk.Label(metric, text=self._t("ambient_light_label", default="Ambient light:", area="main"),
                 fg="#4a5568", bg="white",
                 font=("Helvetica", 11)).pack(side="left")

        tk.Label(metric, text=f"{int(lux_value)} lx",
                 fg="#0C447C", bg="#E6F1FB",
                 font=("Helvetica", 11, "bold"),
                 padx=8, pady=3).pack(side="right")

        bar_bg = tk.Frame(card, bg="#e2e8f0", height=6)
        bar_bg.pack(fill="x", padx=16, pady=(8, 4))
        bar_bg.pack_propagate(False)
        pct = min(lux_value, 1000) / 1000
        tk.Frame(bar_bg, bg="#378ADD", height=6).place(relwidth=pct, relheight=1)

        is_on = lux_value < 30
        status_text = self._t(
            "lights_on_status",
            default="Lights: ON (low light)",
            area="main"
        ) if is_on else self._t(
            "lights_off_status",
            default="Lights: OFF (daylight)",
            area="main"
        )
        status_color = "#A32D2D" if is_on else "#27500A"
        tk.Label(card, text=status_text,
                 fg=status_color, bg="white",
                 font=("Helvetica", 10, "bold")).pack(anchor="w", padx=16, pady=(0, 8))

        tk.Frame(card, bg="#e2e8f0", height=1).pack(fill="x", padx=16, pady=(0, 8))

        details = [
            self._t(
                "lights_auto_text",
                default="Lights turn ON automatically when lux < 30",
                area="main"
            ),
            self._t(
                "current_low_light" if is_on else "current_bright_daylight",
                default=f"Current: {'low light' if is_on else 'bright daylight'}",
                area="main"
            )
        ]

        for dot_color, text in [
            ("#27500A", details[0]),
            ("#378ADD", details[1])
        ]:
            row = tk.Frame(card, bg="white")
            row.pack(fill="x", padx=16, pady=(0, 4))
            c = tk.Canvas(row, width=8, height=8, bg="white", highlightthickness=0)
            c.pack(side="left", padx=(0, 6))
            c.create_oval(1, 1, 7, 7, fill=dot_color, outline="")
            tk.Label(row, text=text, fg="#718096", bg="white",
                     font=("Helvetica", 10),
                     wraplength=180, justify="left").pack(side="left")

        tk.Frame(card, bg="white", height=8).pack()

    def build_air_card(self, parent, aqi_value: float = 50):
        card = ctk.CTkFrame(
            parent,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0"
        )
        card.grid(row=0, column=1, padx=8, sticky="nsew")

        tk.Label(
            card, text=self._t("air_title", default="Indoor Air Quality", area="main"),
            fg="#2d3748", bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(anchor="w", padx=16, pady=(16, 2))

        tk.Label(
            card, text=self._t("air_desc", default="Live AQI from the interior sensor.", area="main"),
            fg="#a0aec0", bg="white", font=("Helvetica", 10)
        ).pack(anchor="w", padx=16, pady=(0, 12))

        metric = tk.Frame(card, bg="white")
        metric.pack(fill="x", padx=16)

        tk.Label(metric, text="🌿", bg="white",
                 font=("Helvetica", 16)).pack(side="left", padx=(0, 6))
        tk.Label(metric, text=self._t("aqi_label", default="AQI:", area="main"),
                 fg="#4a5568", bg="white",
                 font=("Helvetica", 11)).pack(side="left")

        if aqi_value <= 50:
            badge_fg, badge_bg = "#27500A", "#EAF3DE"
            bar_color = "#639922"
            status_text = self._t(
                "air_status_good",
                default="Air quality: Good",
                area="main",
            )
            status_color = "#27500A"
        elif aqi_value <= 100:
            badge_fg, badge_bg = "#633806", "#FAEEDA"
            bar_color = "#EF9F27"
            status_text = self._t(
                "air_status_moderate",
                default="Moderate — monitor closely",
                area="main",
            )
            status_color = "#633806"
        else:
            badge_fg, badge_bg = "#791F1F", "#FCEBEB"
            bar_color = "#E24B4A"
            status_text = self._t(
                "air_status_urgent",
                default="URGENT — Ventilate now!",
                area="main",
            )
            status_color = "#A32D2D"

        tk.Label(metric, text=f"{int(aqi_value)} AQI",
                 fg=badge_fg, bg=badge_bg,
                 font=("Helvetica", 11, "bold"),
                 padx=8, pady=3).pack(side="right")

        bar_bg = tk.Frame(card, bg="#e2e8f0", height=6)
        bar_bg.pack(fill="x", padx=16, pady=(8, 4))
        bar_bg.pack_propagate(False)
        pct = min(aqi_value, 200) / 200
        tk.Frame(bar_bg, bg=bar_color, height=6).place(relwidth=pct, relheight=1)

        tk.Label(card, text=status_text,
                 fg=status_color, bg="white",
                 font=("Helvetica", 10, "bold")).pack(anchor="w", padx=16, pady=(0, 8))

        tk.Frame(card, bg="#e2e8f0", height=1).pack(fill="x", padx=16, pady=(0, 8))

        for dot_color, text in [
            ("#639922", self._t("aq_range_good", default="0–50: Good", area="main")),
            ("#EF9F27", self._t("aq_range_moderate", default="51–100: Moderate", area="main")),
            ("#E24B4A", self._t("aq_range_poor", default="100+: Poor — ventilation needed", area="main"))
        ]:
            row = tk.Frame(card, bg="white")
            row.pack(fill="x", padx=16, pady=(0, 4))
            c = tk.Canvas(row, width=8, height=8, bg="white", highlightthickness=0)
            c.pack(side="left", padx=(0, 6))
            c.create_oval(1, 1, 7, 7, fill=dot_color, outline="")
            tk.Label(row, text=text, fg="#718096", bg="white",
                     font=("Helvetica", 10)).pack(side="left")

        tk.Frame(card, bg="white", height=8).pack()

    def build_crowd_card(self, parent, people_count: int = 0,
                         capacity: int = 160, occupancy: str = "empty",
                         image_blob: bytes = None, bar_name: str = ""):  # ← NEW params
        card = ctk.CTkFrame(
            parent,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0"
        )
        card.grid(row=0, column=2, padx=(8, 0), sticky="nsew")

        tk.Label(
            card, text=self._t("crowd_title", default="Outdoor Seating & Crowd", area="main"),
            fg="#2d3748", bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(anchor="w", padx=16, pady=(16, 2))

        tk.Label(
            card, text=self._t("crowd_desc", default="Camera + ultrasonic crowd monitoring.", area="main"),
            fg="#a0aec0", bg="white", font=("Helvetica", 10)
        ).pack(anchor="w", padx=16, pady=(0, 12))

        cam_row = tk.Frame(card, bg="white")
        cam_row.pack(fill="x", padx=16, pady=(0, 6))
        tk.Label(cam_row, text="📷", bg="white",
                 font=("Helvetica", 16)).pack(side="left", padx=(0, 6))
        tk.Label(cam_row, text=self._t("camera_count_label", default="Camera count:", area="main"),
                 fg="#4a5568", bg="white",
                 font=("Helvetica", 11)).pack(side="left")
        badge_label = self._t(f"occupancy_{occupancy}", default=occupancy.title(), area="main")
        tk.Label(cam_row, text=f"{people_count} {self._t('people_label', default='people', area='main')} · {badge_label}",
                 fg="#0C447C", bg="#E6F1FB",
                 font=("Helvetica", 11, "bold"),
                 padx=8, pady=3).pack(side="right")

        tk.Frame(card, bg="#e2e8f0", height=1).pack(fill="x", padx=16, pady=(0, 8))

        metric = tk.Frame(card, bg="white")
        metric.pack(fill="x", padx=16)
        tk.Label(metric, text="👥", bg="white",
                 font=("Helvetica", 16)).pack(side="left", padx=(0, 6))
        tk.Label(metric, text="Occupancy:",
                 fg="#4a5568", bg="white",
                 font=("Helvetica", 11)).pack(side="left")

        occupancy_colors = {
            "empty": ("#27500A", "#EAF3DE"),
            "quiet": ("#27500A", "#EAF3DE"),
            "moderate": ("#633806", "#FAEEDA"),
            "busy": ("#791F1F", "#FCEBEB"),
            "packed": ("#791F1F", "#FCEBEB"),
        }
        badge_fg, badge_bg = occupancy_colors.get(occupancy, ("#718096", "#f0f4f8"))

        tk.Label(metric, text=f"{people_count} people · {occupancy.title()}",
                 fg=badge_fg, bg=badge_bg,
                 font=("Helvetica", 11, "bold"),
                 padx=8, pady=3).pack(side="right")

        occupancy_map = {
            "empty": 0.10,
            "quiet": 0.30,
            "moderate": 0.55,
            "busy": 0.75,
            "packed": 0.95,
        }
        pct = occupancy_map.get(occupancy, 0)

        bar_bg = tk.Frame(card, bg="#e2e8f0", height=6)
        bar_bg.pack(fill="x", padx=16, pady=(8, 4))
        bar_bg.pack_propagate(False)
        tk.Frame(bar_bg, bg="#378ADD", height=6).place(relwidth=pct, relheight=1)

        tk.Label(card, text=self._t("capacity_label", default="Capacity: {capacity} guests", area="main").format(capacity=capacity),
                 fg="#718096", bg="white",
                 font=("Helvetica", 10)).pack(anchor="w", padx=16, pady=(0, 8))

        # Clickable camera feed area ← CHANGED from static placeholder
        cam_frame = tk.Frame(card, bg="#edf2f7", height=80, cursor="hand2")
        cam_frame.pack(fill="x", padx=16, pady=(4, 16))
        cam_frame.pack_propagate(False)

        cam_label = tk.Label(
            cam_frame,
            text=self._t("camera_feed_hint", default="🎥  Click to view camera feed", area="main"),
            fg="#378ADD", bg="#edf2f7",
            font=("Helvetica", 11)
        )
        cam_label.place(relx=0.5, rely=0.5, anchor="center")

        cam_frame.bind("<Button-1>", lambda e: self.open_camera_modal(bar_name, image_blob, people_count, occupancy))
        cam_label.bind("<Button-1>", lambda e: self.open_camera_modal(bar_name, image_blob, people_count, occupancy))

    def open_camera_modal(self, bar_name: str, image_blob: bytes, people_count: int, occupancy: str):
        modal = tk.Toplevel(self)
        title_text = self._t("camera_modal_title", default="Camera Feed", area="main")
        modal.title(f"{bar_name} — {title_text}")
        modal.geometry("520x420")
        modal.resizable(False, False)
        modal.configure(bg="white")
        modal.grab_set()

        # Header
        header = tk.Frame(modal, bg="white")
        header.pack(fill="x", padx=20, pady=(16, 0))

        tk.Label(
            header,
            text=f"{bar_name} — {title_text}",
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
            text=self._t("camera_modal_subtitle", default="Outdoor seating area", area="main"),
            fg="#a0aec0", bg="white",
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=20, pady=(2, 12))

        # Image area
        img_frame = tk.Frame(modal, bg="#f0f4f8", width=480, height=260)
        img_frame.pack(padx=20)
        img_frame.pack_propagate(False)

        if image_blob:
            try:
                img = Image.open(io.BytesIO(image_blob))
                img.thumbnail((480, 260))
                photo = ImageTk.PhotoImage(img)
                lbl = tk.Label(img_frame, image=photo, bg="#f0f4f8")
                lbl.image = photo  # keep reference so it doesn't get garbage collected
                lbl.place(relx=0.5, rely=0.5, anchor="center")
            except Exception as e:
                print(f"Error loading image blob: {e}")
                tk.Label(
                    img_frame,
                    text=self._t("image_load_error", default="⚠️  Could not load image", area="main"),
                    fg="#a0aec0", bg="#f0f4f8",
                    font=("Helvetica", 11)
                ).place(relx=0.5, rely=0.5, anchor="center")
        else:
            tk.Label(
                img_frame,
                text=self._t("no_camera_image", default="📷  No camera image available", area="main"),
                fg="#a0aec0", bg="#f0f4f8",
                font=("Helvetica", 11)
            ).place(relx=0.5, rely=0.5, anchor="center")

        # Footer
        footer = tk.Frame(modal, bg="white")
        footer.pack(fill="x", padx=20, pady=(12, 16))

        dot_canvas = tk.Canvas(footer, width=8, height=8, bg="white", highlightthickness=0)
        dot_canvas.pack(side="left", padx=(0, 6))
        dot_canvas.create_oval(1, 1, 7, 7, fill="#639922", outline="")

        tk.Label(footer, text=self._t("feed_active", default="Feed active", area="main"),
                 fg="#718096", bg="white",
                 font=("Helvetica", 10)).pack(side="left")

        occupancy_colors = {
            "empty": ("#27500A", "#EAF3DE"),
            "quiet": ("#27500A", "#EAF3DE"),
            "moderate": ("#633806", "#FAEEDA"),
            "busy": ("#791F1F", "#FCEBEB"),
            "packed": ("#791F1F", "#FCEBEB"),
        }
        badge_fg, badge_bg = occupancy_colors.get(occupancy, ("#718096", "#f0f4f8"))

        tk.Label(
            footer,
            text=f"{people_count} {self._t('people_label', default='people', area='main')} · {self._t(f'occupancy_{occupancy}', default=occupancy.title(), area='main')}",
            fg=badge_fg, bg=badge_bg,
            font=("Helvetica", 11, "bold"),
            padx=8, pady=3
        ).pack(side="right")

    def build_info_card(self):
        card = ctk.CTkFrame(
            self.main_container,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0"
        )
        card.pack(fill="x", pady=(0, 16))

        tk.Label(
            card, text=self._t("system_reacts_title", default="How the System Reacts", area="main"),
            fg="#2d3748", bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(anchor="w", padx=16, pady=(16, 12))

        info_grid = tk.Frame(card, bg="white")
        info_grid.pack(fill="x", padx=16, pady=(0, 16))
        info_grid.columnconfigure(0, weight=1)
        info_grid.columnconfigure(1, weight=1)
        info_grid.columnconfigure(2, weight=1)

        items = [
            self._t("system_reacts_item_1", default="LDR Sensor: Lights turn ON when lux < 30.", area="main"),
            self._t("system_reacts_item_2", default="Camera: Tracks terrace crowd in real time.", area="main"),
            self._t("system_reacts_item_3", default="Air Quality Sensor: AQI > 100 requires ventilation.", area="main"),
        ]

        for i, text in enumerate(items):
            row = tk.Frame(info_grid, bg="white")
            row.grid(row=0, column=i, padx=(0, 12), sticky="w")
            c = tk.Canvas(row, width=8, height=8, bg="white", highlightthickness=0)
            c.pack(side="left", padx=(0, 6))
            c.create_oval(1, 1, 7, 7, fill="#378ADD", outline="")
            tk.Label(row, text=text, fg="#718096", bg="white",
                     font=("Helvetica", 10),
                     wraplength=200, justify="left").pack(side="left")