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

        # Live camera state
        self.camera_running = False
        self.camera_thread = None
        self.camera_latest_frame = None

        # Localized headers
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
        for widget in self.main_container.winfo_children():
            widget.destroy()

        self.main_container.grid_rowconfigure(0, weight=1)
        self.main_container.grid_columnconfigure(0, weight=1)
        self.main_container.grid_columnconfigure(1, weight=0)

        self._scroll_canvas = tk.Canvas(
            self.main_container,
            bg="#f0f4f8",
            highlightthickness=0
        )
        self._scroll_canvas.grid(row=0, column=0, sticky="nsew")

        self._scrollbar = tk.Scrollbar(
            self.main_container,
            orient="vertical",
            cursor="arrow",
            command=self._scroll_canvas.yview
        )
        self._scrollbar.grid(row=0, column=1, sticky="ns")

        self._scroll_canvas.configure(
            yscrollcommand=self._scrollbar.set
        )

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

        self._scroll_canvas.bind_all(
            "<MouseWheel>",
            lambda e: self._scroll_canvas.yview_scroll(
                int(-1 * (e.delta / 120)),
                "units"
            )
        )

        self._scroll_canvas.bind_all(
            "<Button-4>",
            lambda e: self._scroll_canvas.yview_scroll(-1, "units")
        )

        self._scroll_canvas.bind_all(
            "<Button-5>",
            lambda e: self._scroll_canvas.yview_scroll(1, "units")
        )

        self.main_container = self._scroll_frame

    # ─────────────────────────────────────────────
    # View Lifecycle
    # ─────────────────────────────────────────────

    def on_show(self):
        super().on_show()

        if self._scroll_canvas is None:
            self._setup_scroll()

        self.clear_main()
        self.build_dashboard()

        if hasattr(self, "update_district_badge"):
            self.update_district_badge()

    # ─────────────────────────────────────────────
    # Dashboard
    # ─────────────────────────────────────────────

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

        # Header state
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
                text=self._t(
                    'sub_role',
                    default='Smart Venue Dashboard',
                    area='header'
                )
            )

        # Requests button
        actions_row = tk.Frame(self.main_container, bg="#f0f4f8")
        actions_row.pack(fill="x", pady=(0, 12))

        ctk.CTkButton(
            actions_row,
            text=self._t("requests", default="Requests", area="main"),
            fg_color="#4da6ff",
            hover_color="#3d96ef",
            text_color="white",
            corner_radius=12,
            height=36,
            font=("Helvetica", 12),
            command=self.open_requests_popup,
        ).pack(side="right")

        # Bars
        for entry in bars_with_sensors:
            bar = entry["bar"]
            sensor_data = entry["sensors"]

            lux_value = sensor_data.get("lux_value", 1000)
            aqi_value = sensor_data.get("aqi_value", 50)
            capacity = bar.get("capacity") or 160
            occupancy = sensor_data.get("occupancy", "empty")
            people_count = sensor_data.get("people_count", 0)
            image_blob = sensor_data.get("image_blob", None)

            bar_id = bar.get("bar_id")
            camera_stream_url = sensor_data.get("camera_stream_url", "")

            bar_header = tk.Frame(self.main_container, bg="#f0f4f8")
            bar_header.pack(fill="x", pady=(0, 8))

            tk.Label(
                bar_header,
                text=self._t(
                    "bar_header",
                    default=f"📍 {bar['name']} — {bar['district']}",
                    area="main",
                ).format(
                    name=bar["name"],
                    district=bar["district"]
                ),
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

            # No sensors
            if not sensor_data.get("has_sensors", True):
                tk.Label(
                    self.main_container,
                    text=self._t(
                        "no_sensors_warning",
                        default="⚠️  No sensors assigned to this bar yet. Please contact the system administrator.",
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
