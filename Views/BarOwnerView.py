import io
import tkinter as tk
import customtkinter as ctk
from Views.BaseView import BaseView
from PIL import Image, ImageTk
import threading
import requests
import cv2
import numpy as np

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


class BarOwnerView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Bar Owner Loaded")

        self.sub_role_label.config(text="Smart Venue Dashboard")
        self.role_label.config(text="Bar Owner")
        self.subtitle_label.config(
            text="📡 Automatic monitoring from the sensor hub. Display-only dashboard."
        )

        self._scroll_canvas = None
        self._scroll_frame = None
        self._scrollbar = None

    def _setup_scroll(self):
        """Replace main_container content area with a scrollable canvas."""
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

        if hasattr(self, "update_district_badge"):
            self.update_district_badge()

    def build_dashboard(self):
        bars_with_sensors = self.controller.get_bar_sensor_data_for_owner()

        if not bars_with_sensors:
            tk.Label(
                self.main_container,
                text="No bar assigned to your account yet.",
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
                text=f"📍 {bar['name']} — {bar['district']}",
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
            card, text="Ambient Light & Outdoor Lights",
            fg="#2d3748", bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(anchor="w", padx=16, pady=(16, 2))

        tk.Label(
            card, text="LDR sensor decides when facade lights turn on.",
            fg="#a0aec0", bg="white", font=("Helvetica", 10)
        ).pack(anchor="w", padx=16, pady=(0, 12))

        metric = tk.Frame(card, bg="white")
        metric.pack(fill="x", padx=16)

        tk.Label(metric, text="💡", bg="white",
                 font=("Helvetica", 16)).pack(side="left", padx=(0, 6))
        tk.Label(metric, text="Ambient light:",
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
        status_text = "Lights: ON (low light)" if is_on else "Lights: OFF (daylight)"
        status_color = "#A32D2D" if is_on else "#27500A"
        tk.Label(card, text=status_text,
                 fg=status_color, bg="white",
                 font=("Helvetica", 10, "bold")).pack(anchor="w", padx=16, pady=(0, 8))

        tk.Frame(card, bg="#e2e8f0", height=1).pack(fill="x", padx=16, pady=(0, 8))

        for dot_color, text in [
            ("#27500A", "Lights turn ON automatically when lux < 30"),
            ("#378ADD", f"Current: {'low light' if is_on else 'bright daylight'}")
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
            card, text="Indoor Air Quality",
            fg="#2d3748", bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(anchor="w", padx=16, pady=(16, 2))

        tk.Label(
            card, text="Live AQI from the interior sensor.",
            fg="#a0aec0", bg="white", font=("Helvetica", 10)
        ).pack(anchor="w", padx=16, pady=(0, 12))

        metric = tk.Frame(card, bg="white")
        metric.pack(fill="x", padx=16)

        tk.Label(metric, text="🌿", bg="white",
                 font=("Helvetica", 16)).pack(side="left", padx=(0, 6))
        tk.Label(metric, text="AQI:",
                 fg="#4a5568", bg="white",
                 font=("Helvetica", 11)).pack(side="left")

        if aqi_value <= 50:
            badge_fg, badge_bg = "#27500A", "#EAF3DE"
            bar_color = "#639922"
            status_text = "Air quality: Good"
            status_color = "#27500A"
        elif aqi_value <= 100:
            badge_fg, badge_bg = "#633806", "#FAEEDA"
            bar_color = "#EF9F27"
            status_text = "Moderate — monitor closely"
            status_color = "#633806"
        else:
            badge_fg, badge_bg = "#791F1F", "#FCEBEB"
            bar_color = "#E24B4A"
            status_text = "URGENT — Ventilate now!"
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
            ("#639922", "0–50: Good"),
            ("#EF9F27", "51–100: Moderate"),
            ("#E24B4A", "100+: Poor — ventilation needed")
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
            card, text="Outdoor Seating & Crowd",
            fg="#2d3748", bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(anchor="w", padx=16, pady=(16, 2))

        tk.Label(
            card, text="Camera + ultrasonic crowd monitoring.",
            fg="#a0aec0", bg="white", font=("Helvetica", 10)
        ).pack(anchor="w", padx=16, pady=(0, 12))

        cam_row = tk.Frame(card, bg="white")
        cam_row.pack(fill="x", padx=16, pady=(0, 6))
        tk.Label(cam_row, text="📷", bg="white",
                 font=("Helvetica", 16)).pack(side="left", padx=(0, 6))
        tk.Label(cam_row, text="Camera count:",
                 fg="#4a5568", bg="white",
                 font=("Helvetica", 11)).pack(side="left")
        tk.Label(cam_row, text=f"{people_count} people",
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

        tk.Label(card, text=f"Capacity: {capacity} guests",
                 fg="#718096", bg="white",
                 font=("Helvetica", 10)).pack(anchor="w", padx=16, pady=(0, 8))

        # Clickable camera feed area ← CHANGED from static placeholder
        cam_frame = tk.Frame(card, bg="#edf2f7", height=80, cursor="hand2")
        cam_frame.pack(fill="x", padx=16, pady=(4, 16))
        cam_frame.pack_propagate(False)

        cam_label = tk.Label(
            cam_frame,
            text="🎥  Click to view camera feed",
            fg="#378ADD", bg="#edf2f7",
            font=("Helvetica", 11)
        )
        cam_label.place(relx=0.5, rely=0.5, anchor="center")

        cam_frame.bind("<Button-1>", lambda e: self.open_camera_modal(bar_name, image_blob, people_count, occupancy))
        cam_label.bind("<Button-1>", lambda e: self.open_camera_modal(bar_name, image_blob, people_count, occupancy))

    def open_camera_modal(self, bar_name: str, image_blob: bytes, people_count: int, occupancy: str):
        modal = tk.Toplevel(self)
        modal.title(f"{bar_name} — Camera Feed")
        modal.geometry("520x420")
        modal.resizable(False, False)
        modal.configure(bg="white")
        modal.grab_set()

        # Change this to your ESP32-CAM stream URL
        stream_url = "http://192.168.68.168:81/stream"

        running = {"active": True}
        latest_frame = {"frame": None}

        # Header
        header = tk.Frame(modal, bg="white")
        header.pack(fill="x", padx=20, pady=(16, 0))

        tk.Label(
            header,
            text=f"{bar_name} — Camera Feed",
            fg="#2d3748", bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(side="left")

        def close_modal():
            running["active"] = False
            modal.destroy()

        tk.Button(
            header,
            text="✕",
            fg="#718096", bg="white",
            font=("Helvetica", 12),
            bd=0, cursor="hand2",
            command=close_modal
        ).pack(side="right")

        tk.Label(
            modal,
            text="Outdoor seating area",
            fg="#a0aec0", bg="white",
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=20, pady=(2, 12))

        # Live stream area
        img_frame = tk.Frame(modal, bg="#f0f4f8", width=480, height=260)
        img_frame.pack(padx=20)
        img_frame.pack_propagate(False)

        stream_label = tk.Label(
            img_frame,
            text="Connecting to camera...",
            fg="#a0aec0",
            bg="#f0f4f8",
            font=("Helvetica", 11)
        )
        stream_label.place(relx=0.5, rely=0.5, anchor="center")

        def read_stream():
            try:
                response = requests.get(stream_url, stream=True, timeout=10)

                if response.status_code != 200:
                    print(f"Camera stream HTTP error: {response.status_code}")
                    running["active"] = False
                    return

                bytes_data = b""

                for chunk in response.iter_content(chunk_size=1024):
                    if not running["active"]:
                        break

                    bytes_data += chunk

                    start = bytes_data.find(b"\xff\xd8")
                    end = bytes_data.find(b"\xff\xd9")

                    if start != -1 and end != -1:
                        jpg = bytes_data[start:end + 2]
                        bytes_data = bytes_data[end + 2:]

                        img_array = np.frombuffer(jpg, dtype=np.uint8)
                        frame = cv2.imdecode(img_array, cv2.IMREAD_COLOR)

                        if frame is not None:
                            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                            latest_frame["frame"] = frame

            except Exception as e:
                print(f"Camera stream error: {e}")
                running["active"] = False

        def update_stream_image():
            if not running["active"]:
                return

            frame = latest_frame["frame"]

            if frame is not None:
                frame = cv2.resize(frame, (480, 260))
                img = Image.fromarray(frame)
                photo = ImageTk.PhotoImage(img)

                stream_label.config(image=photo, text="")
                stream_label.image = photo

            modal.after(30, update_stream_image)

        thread = threading.Thread(target=read_stream, daemon=True)
        thread.start()
        update_stream_image()

        # Footer
        footer = tk.Frame(modal, bg="white")
        footer.pack(fill="x", padx=20, pady=(12, 16))

        dot_canvas = tk.Canvas(footer, width=8, height=8, bg="white", highlightthickness=0)
        dot_canvas.pack(side="left", padx=(0, 6))
        dot_canvas.create_oval(1, 1, 7, 7, fill="#639922", outline="")

        tk.Label(
            footer,
            text="Feed active",
            fg="#718096", bg="white",
            font=("Helvetica", 10)
        ).pack(side="left")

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
            text=f"{people_count} people · {occupancy.title()}",
            fg=badge_fg, bg=badge_bg,
            font=("Helvetica", 11, "bold"),
            padx=8, pady=3
        ).pack(side="right")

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
            card, text="How the System Reacts",
            fg="#2d3748", bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(anchor="w", padx=16, pady=(16, 12))

        info_grid = tk.Frame(card, bg="white")
        info_grid.pack(fill="x", padx=16, pady=(0, 16))
        info_grid.columnconfigure(0, weight=1)
        info_grid.columnconfigure(1, weight=1)
        info_grid.columnconfigure(2, weight=1)

        items = [
            "LDR Sensor: Lights turn ON when lux < 30.",
            "Camera: Tracks terrace crowd in real time.",
            "Air Quality Sensor: AQI > 100 requires ventilation.",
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