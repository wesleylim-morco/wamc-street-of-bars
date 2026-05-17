import io
import tkinter as tk
import customtkinter as ctk
from Views.BaseView import BaseView
from Views.RequestsView import RequestsView
from PIL import Image, ImageTk
import requests
import cv2
import numpy as np
import threading

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


class BarOwnerView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Bar Owner Loaded")

        self.camera_running = False
        self.camera_thread = None
        self.camera_latest_frame = None

        self.sub_role_label.config(
            text=self._t("sub_role", default="Smart Venue Dashboard", area="header")
        )
        self.role_label.config(text=self._t("role", default="Bar Owner", area="header"))
        self.subtitle_label.config(
            text="📡 Automatic monitoring from the sensor hub. Display-only dashboard."
        )

        self.subtitle_label.config(
            text=self._t(
                "subtitle",
                default="Automatic monitoring from the sensor hub. Display-only dashboard.",
                area="main",
            )
        )

        self._scroll_canvas = None
        self._scroll_frame = None
        self._scrollbar = None

    # ─────────────────────────────────────────────
    # Translation
    # ─────────────────────────────────────────────

    def _t(self, key: str, default: str = "", area: str | None = None) -> str:
        return self.controller.t(
            "bar_owner",
            key,
            default=default,
            area=area
        )

    def set_language(self, lang: str) -> None:
        self.update_language_buttons()

        self.sub_role_label.config(
            text=self._t("sub_role", default="Smart Venue Dashboard", area="header")
        )

        self.role_label.config(
            text=self._t("role", default="Bar Owner", area="header")
        )

        self.subtitle_label.config(
            text=self._t(
                "subtitle",
                default="📡 Automatic monitoring from the sensor hub. Display-only dashboard.",
                area="main",
            )
        )

        message_panel = getattr(self, "_message_panel", None)
        if message_panel and message_panel.winfo_exists() and hasattr(message_panel, "set_language"):
            message_panel.set_language(lang)
            return

        self.clear_main()
        self.build_dashboard()

    # ─────────────────────────────────────────────
    # Scroll Area
    # ─────────────────────────────────────────────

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

    def build_dashboard(self):
        bars_with_sensors = self.controller.get_bar_sensor_data_for_owner()

        if not bars_with_sensors:
            tk.Label(
                self.main_container,
                text=self._t("no_bar_assigned", default="No bar assigned to your account yet.", area="main"),
                fg="#718096",
                bg="#f0f4f8",
                font=("Helvetica", 13)
            ).pack(anchor="w", pady=20)
            return

        if len(bars_with_sensors) == 1:
            bar = bars_with_sensors[0]["bar"]
            self.role_label.config(text=f"Bar Owner — {bar['name']}")
            self.sub_role_label.config(
                text=f"Smart Venue Dashboard · {bar['district']}"
            )
        else:
            self.role_label.config(text="Bar Owner — Multiple Bars")
            self.sub_role_label.config(text="Smart Venue Dashboard")

        owner_role = self._t("role", default="Bar Owner", area="header")
        dashboard_label = self._t("sub_role", default="Smart Venue Dashboard", area="header")
        if len(bars_with_sensors) == 1:
            bar = bars_with_sensors[0]["bar"]
            self.role_label.config(text=f"{owner_role} - {bar['name']}")
            self.sub_role_label.config(text=f"{dashboard_label} - {bar['district']}")
        else:
            multiple_bars = self._t("multiple_bars", default="Multiple Bars", area="main")
            self.role_label.config(text=f"{owner_role} - {multiple_bars}")
            self.sub_role_label.config(text=dashboard_label)

        actions_row = tk.Frame(self.main_container, bg="#f0f4f8")
        actions_row.pack(fill="x", pady=(0, 12))

        ctk.CTkButton(
            actions_row,
            text=self._t("requests_button", default="Requests", area="main"),
            fg_color="#4da6ff",
            hover_color="#3d96ef",
            text_color="white",
            corner_radius=12,
            height=36,
            font=("Helvetica", 12),
            command=self.open_requests_popup,
        ).pack(side="right")

        for entry in bars_with_sensors:
            bar = entry["bar"]
            sensor_data = entry["sensors"]

            lux_value = sensor_data.get("lux_value", 1000)
            aqi_value = sensor_data.get("aqi_value", 50)
            capacity = bar.get("capacity") or 160
            occupancy = sensor_data.get("occupancy", "empty")
            people_count = sensor_data.get("people_count", 0)
            image_blob = sensor_data.get("image_blob", None)  # ← NEW
            bar_id = bar.get("bar_id")
            camera_stream_url = sensor_data.get("camera_stream_url", "")

            bar_header = tk.Frame(self.main_container, bg="#f0f4f8")
            bar_header.pack(fill="x", pady=(0, 8))

            tk.Label(
                bar_header,
                text=self._t(
                    "bar_header",
                    default="{name} - {district}",
                    area="main",
                ).format(name=bar["name"], district=bar["district"]),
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

            if not sensor_data.get("has_sensors", True):
                tk.Label(
                    self.main_container,
                    text=self._t(
                        "no_sensors_assigned",
                        default="No sensors assigned to this bar yet. Please contact the system administrator.",
                        area="main",
                    ),
                    fg="#718096",
                    bg="#f0f4f8",
                    font=("Helvetica", 11)
                ).pack(anchor="w", pady=(0, 8))
            else:
                grid = tk.Frame(self.main_container, bg="#f0f4f8")
                grid.pack(fill="x", pady=(0, 8))
                grid.columnconfigure(0, weight=1)
                grid.columnconfigure(1, weight=1)
                grid.columnconfigure(2, weight=1)

                self.build_light_card(grid, lux_value)
                self.build_air_card(grid, aqi_value)
                self.build_crowd_card(
                    grid,
                    people_count,
                    capacity,
                    occupancy,
                    image_blob,
                    bar["name"],
                    bar_id,
                    camera_stream_url,
                )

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
        status_text = (
            self._t("lights_on_status", default="Lights: ON (low light)", area="main")
            if is_on else
            self._t("lights_off_status", default="Lights: OFF (daylight)", area="main")
        )
        status_color = "#A32D2D" if is_on else "#27500A"
        tk.Label(card, text=status_text,
                 fg=status_color, bg="white",
                 font=("Helvetica", 10, "bold")).pack(anchor="w", padx=16, pady=(0, 8))

        tk.Frame(card, bg="#e2e8f0", height=1).pack(fill="x", padx=16, pady=(0, 8))

        for dot_color, text in [
            ("#27500A", self._t("lights_auto_text", default="Lights turn ON automatically when lux < 30", area="main")),
            ("#378ADD", self._t(
                "current_low_light" if is_on else "current_bright_daylight",
                default=f"Current: {'low light' if is_on else 'bright daylight'}",
                area="main",
            ))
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
            status_text = self._t("air_status_good", default="Air quality: Good", area="main")
            status_color = "#27500A"
        elif aqi_value <= 100:
            badge_fg, badge_bg = "#633806", "#FAEEDA"
            bar_color = "#EF9F27"
            status_text = self._t("air_status_moderate", default="Moderate - monitor closely", area="main")
            status_color = "#633806"
        else:
            badge_fg, badge_bg = "#791F1F", "#FCEBEB"
            bar_color = "#E24B4A"
            status_text = self._t("air_status_urgent", default="URGENT - Ventilate now!", area="main")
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
            ("#639922", self._t("aq_range_good", default="0-50: Good", area="main")),
            ("#EF9F27", self._t("aq_range_moderate", default="51-100: Moderate", area="main")),
            ("#E24B4A", self._t("aq_range_poor", default="100+: Poor - ventilation needed", area="main"))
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
                         image_blob: bytes = None, bar_name: str = "",
                         bar_id=None, camera_stream_url: str = ""):  # ← NEW params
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
        people_label = self._t("people_label", default="people", area="main")
        occupancy_text = self._t(
            f"occupancy_{occupancy}",
            default=occupancy.title(),
            area="main",
        )

        tk.Label(cam_row, text=self._t("camera_count_label", default="Camera count:", area="main"),
                 fg="#4a5568", bg="white",
                 font=("Helvetica", 11)).pack(side="left")
        tk.Label(cam_row, text=f"{people_count} {people_label}",
                 fg="#0C447C", bg="#E6F1FB",
                 font=("Helvetica", 11, "bold"),
                 padx=8, pady=3).pack(side="right")

        tk.Frame(card, bg="#e2e8f0", height=1).pack(fill="x", padx=16, pady=(0, 8))

        metric = tk.Frame(card, bg="white")
        metric.pack(fill="x", padx=16)
        tk.Label(metric, text="👥", bg="white",
                 font=("Helvetica", 16)).pack(side="left", padx=(0, 6))
        tk.Label(metric, text=self._t("occupancy_label", default="Occupancy:", area="main"),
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

        tk.Label(metric, text=f"{people_count} {people_label} - {occupancy_text}",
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
            text=self._t("camera_feed_hint", default="Click to view camera feed", area="main"),
            fg="#378ADD", bg="#edf2f7",
            font=("Helvetica", 11)
        )
        cam_label.place(relx=0.5, rely=0.5, anchor="center")

        cam_frame.bind("<Button-1>", lambda e: self.open_camera_modal(bar_name, image_blob, people_count, occupancy, bar_id, camera_stream_url))
        cam_label.bind("<Button-1>", lambda e: self.open_camera_modal(bar_name, image_blob, people_count, occupancy, bar_id, camera_stream_url))

    def open_camera_modal(self, bar_name: str, image_blob: bytes, people_count: int, occupancy: str, bar_id=None, camera_stream_url: str = ""):
        modal = tk.Toplevel(self)
        modal.title(f"{bar_name} — Camera Feed")
        modal.title(f"{bar_name} - {self._t('camera_modal_title', default='Camera Feed', area='main')}")
        modal.geometry("620x500")
        modal.resizable(False, False)
        modal.configure(bg="white")
        modal.grab_set()

        self.camera_running = True
        self.camera_latest_frame = None
        people_label = self._t("people_label", default="people", area="main")
        occupancy_text = self._t(
            f"occupancy_{occupancy}",
            default=occupancy.title(),
            area="main",
        )

        header = tk.Frame(modal, bg="white")
        header.pack(fill="x", padx=20, pady=(16, 0))

        tk.Label(
            header,
            text=f"{bar_name} - {self._t('camera_modal_title', default='Camera Feed', area='main')}",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(side="left")

        def close_modal():
            self.camera_running = False
            modal.destroy()

        tk.Button(
            header,
            text="✕",
            fg="#718096",
            bg="white",
            font=("Helvetica", 12),
            bd=0,
            cursor="hand2",
            command=close_modal
        ).pack(side="right")

        tk.Label(
            modal,
            text=self._t(
                "camera_stream_subtitle",
                default="ESP32-CAM live stream - Bar ID {bar_id}",
                area="main",
            ).format(bar_id=bar_id),
            fg="#a0aec0",
            bg="white",
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=20, pady=(2, 12))

        video_label = tk.Label(
            modal,
            bg="#f0f4f8",
            width=560,
            height=320,
            text=self._t("connecting_camera", default="Connecting to camera...", area="main"),
            fg="#718096",
            font=("Helvetica", 11)
        )
        video_label.pack(padx=20)

        if not camera_stream_url:
            video_label.config(
                text=self._t(
                    "no_stream_configured",
                    default="No live camera stream configured for Bar ID {bar_id}.",
                    area="main",
                ).format(bar_id=bar_id)
            )

        footer = tk.Frame(modal, bg="white")
        footer.pack(fill="x", padx=20, pady=(12, 16))

        status_label = tk.Label(
            footer,
            text=self._t("feed_loading", default="Feed loading...", area="main"),
            fg="#718096",
            bg="white",
            font=("Helvetica", 10)
        )
        status_label.pack(side="left")

        occupancy_colors = {
            "empty": ("#27500A", "#EAF3DE"),
            "quiet": ("#27500A", "#EAF3DE"),
            "moderate": ("#633806", "#FAEEDA"),
            "busy": ("#791F1F", "#FCEBEB"),
            "packed": ("#791F1F", "#FCEBEB"),
        }

        badge_fg, badge_bg = occupancy_colors.get(
            occupancy,
            ("#718096", "#f0f4f8")
        )

        tk.Label(
            footer,
            text=f"{people_count} {people_label} - {occupancy_text}",
            fg=badge_fg,
            bg=badge_bg,
            font=("Helvetica", 11, "bold"),
            padx=8,
            pady=3
        ).pack(side="right")

        def read_stream():
            if not camera_stream_url:
                status_label.config(text=self._t("no_stream_url", default="No stream URL configured", area="main"))
                self.camera_running = False
                return

            try:
                response = requests.get(
                    camera_stream_url,
                    stream=True,
                    timeout=(5, None)
                )

                if response.status_code != 200:
                    camera_error = self._t(
                        "camera_error",
                        default="Camera error: HTTP {status_code}",
                        area="main",
                    )
                    status_label.config(text=camera_error.format(status_code=response.status_code))
                    self.camera_running = False
                    return

                status_label.config(text=self._t("feed_active", default="Feed active", area="main"))

                bytes_data = b""

                for chunk in response.iter_content(chunk_size=4096):
                    if not self.camera_running:
                        break

                    if not chunk:
                        continue

                    bytes_data += chunk

                    start = bytes_data.find(b"\xff\xd8")
                    end = bytes_data.find(b"\xff\xd9")

                    if start != -1 and end != -1 and end > start:
                        jpg = bytes_data[start:end + 2]
                        bytes_data = bytes_data[end + 2:]

                        img_array = np.frombuffer(jpg, dtype=np.uint8)
                        frame = cv2.imdecode(img_array, cv2.IMREAD_COLOR)

                        if frame is not None:
                            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                            self.camera_latest_frame = frame

            except Exception as e:
                print("Camera stream error:", e)
                status_label.config(text=self._t("camera_connection_failed", default="Camera connection failed", area="main"))
                self.camera_running = False

        def update_video():
            if self.camera_running and self.camera_latest_frame is not None:
                frame = cv2.resize(self.camera_latest_frame, (560, 320))
                image = Image.fromarray(frame)
                photo = ImageTk.PhotoImage(image=image)

                video_label.config(image=photo, text="")
                video_label.image = photo

            if self.camera_running and modal.winfo_exists():
                modal.after(30, update_video)

        self.camera_thread = threading.Thread(
            target=read_stream,
            daemon=True
        )
        self.camera_thread.start()

        update_video()

        modal.protocol("WM_DELETE_WINDOW", close_modal)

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

    def open_requests_popup(self):
        self.requests_popup = RequestsView.bar_owner_requests(
            self.winfo_toplevel(),
            self.controller,
        )
