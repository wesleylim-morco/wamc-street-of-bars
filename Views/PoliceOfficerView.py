import tkinter as tk
import customtkinter as ctk
import os
from Views.BaseView import BaseView


class PoliceOfficerView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Police Officer Loaded")

        self.sub_role_label.config(text="Smart City")
        self.role_label.config(text="Police Surveillance")
        self.subtitle_label.config(
            text="Camera frame inventory, recent captures, and quick actions for Street of Bars"
        )

    def on_show(self):
        super().on_show()
        self.clear_main()
        self.build_dashboard()

        if hasattr(self, "update_district_badge"):
            self.update_district_badge()

    def build_dashboard(self):
        self.dashboard_wrap = tk.Frame(self.main_container, bg="#f0f4f8")
        self.dashboard_wrap.pack(fill="both", expand=True)

        if not self.controller.get_police_districts():
            self.build_assignment_warning()
            return

        self.police_cameras = self.controller.get_police_cameras()
        self.build_stats_row()
        self.build_content_row()

    def build_assignment_warning(self):
        warning_card = ctk.CTkFrame(
            self.dashboard_wrap,
            fg_color="white",
            corner_radius=12,
            border_width=1,
            border_color="#e2e8f0"
        )
        warning_card.pack(fill="x", padx=0, pady=(0, 20))

        tk.Label(
            warning_card,
            text="No police district assignment found for this account.",
            fg="#c53030",
            bg="white",
            font=("Helvetica", 14, "bold")
        ).pack(anchor="w", padx=18, pady=(18, 6))

        tk.Label(
            warning_card,
            text="Camera frames, recent captures, and bar details are hidden until this officer is assigned to a station district.",
            fg="#718096",
            bg="white",
            font=("Helvetica", 11),
            wraplength=680,
            justify="left"
        ).pack(anchor="w", padx=18, pady=(0, 18))

    def build_stats_row(self):
        stats_row = tk.Frame(self.dashboard_wrap, bg="#f0f4f8")
        stats_row.pack(fill="x", pady=(0, 20))

        self.create_stat_card(
            stats_row, "Active Cameras", str(self.count_active_cameras())
        ).pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.create_stat_card(
            stats_row, "Recent Captures", str(len(self.get_recent_captures()))
        ).pack(side="left", fill="x", expand=True, padx=10)

    def count_active_cameras(self):
        return sum(
            1 for camera in getattr(self, "police_cameras", [])
            if (camera.get("status") or "").lower() == "live"
        )

    def get_recent_captures(self):
        captures = [
            camera for camera in getattr(self, "police_cameras", [])
            if camera.get("image_ref")
        ]

        return sorted(
            captures,
            key=lambda camera: str(camera.get("timestamp") or ""),
            reverse=True
        )

    def create_stat_card(self, parent, title, value):
        card = ctk.CTkFrame(
            parent,
            fg_color="white",
            corner_radius=12,
            border_width=1,
            border_color="#e2e8f0"
        )

        tk.Label(
            card,
            text=title,
            fg="#718096",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=15, pady=(12, 4))

        tk.Label(
            card,
            text=value,
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 20, "bold")
        ).pack(anchor="w", padx=15, pady=(0, 12))

        return card

    def build_content_row(self):
        content_row = tk.Frame(self.dashboard_wrap, bg="#f0f4f8")
        content_row.pack(fill="both", expand=True)

        left_side = tk.Frame(content_row, bg="#f0f4f8")
        left_side.pack(side="left", fill="both", expand=True, padx=(0, 10))

        right_side = tk.Frame(content_row, bg="#f0f4f8", width=320)
        right_side.pack(side="right", fill="y")
        right_side.pack_propagate(False)

        self.build_camera_section(left_side)
        self.build_recent_captures_section(right_side)

    def build_camera_section(self, parent):
        camera_card = ctk.CTkFrame(
            parent,
            fg_color="white",
            corner_radius=12,
            border_width=1,
            border_color="#e2e8f0"
        )
        camera_card.pack(fill="both", expand=True)

        tk.Label(
            camera_card,
            text="Camera Frames",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 14, "bold")
        ).pack(anchor="w", padx=15, pady=(15, 10))

        self.selected_camera_bar = tk.StringVar(value="All Bars")

        if not self.police_cameras:
            tk.Label(
                camera_card,
                text="No camera frames available",
                fg="#718096",
                bg="white",
                font=("Helvetica", 11)
            ).pack(anchor="w", padx=15, pady=(0, 15))
            return

        filter_row = tk.Frame(camera_card, bg="white")
        filter_row.pack(fill="x", padx=15, pady=(0, 12))

        tk.Label(
            filter_row,
            text="Filter by bar",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11, "bold")
        ).pack(side="left", padx=(0, 10))

        bar_names = ["All Bars"]
        for camera in self.police_cameras:
            bar_name = camera.get("bar_name")
            if bar_name and bar_name not in bar_names:
                bar_names.append(bar_name)

        self.camera_filter = ctk.CTkComboBox(
            filter_row,
            values=bar_names,
            variable=self.selected_camera_bar,
            command=self.on_camera_filter_change,
            width=220,
            fg_color="white",
            border_color="#cbd5e0",
            button_color="#378ADD",
            button_hover_color="#2b6cb0",
            dropdown_fg_color="white",
            text_color="#2d3748"
        )
        self.camera_filter.pack(side="left")

        self.view_details_button = ctk.CTkButton(
            filter_row,
            text="View Details",
            command=self.open_selected_bar_details,
            fg_color="#4a5568",
            hover_color="#2d3748",
            width=120,
            height=32,
            state="disabled"
        )
        self.view_details_button.pack(side="left", padx=(10, 0))

        scroll_wrap = tk.Frame(camera_card, bg="white")
        scroll_wrap.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        self.camera_canvas = tk.Canvas(scroll_wrap, bg="white", highlightthickness=0)
        self.camera_canvas.pack(side="left", fill="both", expand=True)

        self.camera_scrollbar = tk.Scrollbar(
            scroll_wrap,
            orient="vertical",
            command=self.camera_canvas.yview
        )
        self.camera_scrollbar.pack(side="right", fill="y")

        self.camera_canvas.configure(yscrollcommand=self.camera_scrollbar.set)

        self.camera_list_frame = tk.Frame(self.camera_canvas, bg="white")
        self.camera_window = self.camera_canvas.create_window(
            (0, 0),
            window=self.camera_list_frame,
            anchor="nw"
        )

        self.camera_list_frame.bind("<Configure>", self._on_camera_frame_configure)
        self.camera_canvas.bind("<Configure>", self._on_camera_canvas_configure)

        self.render_camera_items()

    def on_camera_filter_change(self, _choice=None):
        self.render_camera_items()

    def open_selected_bar_details(self):
        selected_bar = self.selected_camera_bar.get()
        if selected_bar == "All Bars":
            return

        for camera in self.police_cameras:
            if camera.get("bar_name") == selected_bar:
                self.open_bar_details(camera)
                return

    def render_camera_items(self):
        for child in self.camera_list_frame.winfo_children():
            child.destroy()

        selected_bar = self.selected_camera_bar.get()
        if hasattr(self, "view_details_button"):
            state = "normal" if selected_bar != "All Bars" else "disabled"
            self.view_details_button.configure(state=state)

        cameras = self.police_cameras
        if selected_bar != "All Bars":
            cameras = [
                camera for camera in cameras
                if camera.get("bar_name") == selected_bar
            ]

        for camera in cameras:
            self.create_camera_item(self.camera_list_frame, camera)

        self.camera_canvas.yview_moveto(0)
        self.camera_canvas.configure(scrollregion=self.camera_canvas.bbox("all"))

    def _on_camera_frame_configure(self, _event):
        self.camera_canvas.configure(scrollregion=self.camera_canvas.bbox("all"))

    def _on_camera_canvas_configure(self, event):
        self.camera_canvas.itemconfig(self.camera_window, width=event.width)

    def create_camera_item(self, parent, camera):
        item = ctk.CTkFrame(
            parent,
            fg_color="#f8fafc",
            corner_radius=10,
            border_width=1,
            border_color="#e2e8f0"
        )
        item.pack(fill="x", pady=(0, 12))

        frame_wrap = tk.Frame(item, bg="#f8fafc")
        frame_wrap.pack(fill="x", padx=12, pady=(12, 10))

        feed_area = tk.Frame(frame_wrap, bg="#0f172a", height=160)
        feed_area.pack(side="left", fill="both", expand=True)
        feed_area.pack_propagate(False)

        tk.Label(
            feed_area,
            text=camera.get("image_ref") or "No picture frame available",
            fg="white",
            bg="#0f172a",
            font=("Helvetica", 16, "bold"),
            wraplength=360
        ).pack(expand=True)

        action_wrap = tk.Frame(frame_wrap, bg="#f8fafc")
        action_wrap.pack(side="right", fill="y", padx=(12, 0))

        ctk.CTkButton(
            action_wrap,
            text="Take Picture",
            command=lambda: None,
            fg_color="#378ADD",
            hover_color="#2b6cb0",
            width=120,
            height=34
        ).pack(anchor="n")

        info_wrap = tk.Frame(item, bg="#f8fafc")
        info_wrap.pack(fill="x", padx=12, pady=(0, 12))

        bar_line = camera.get("bar_name") or "Unknown bar"
        district = camera.get("district")
        if district:
            bar_line = f"{bar_line} • {district}"

        tk.Label(
            info_wrap,
            text=bar_line,
            fg="#2d3748",
            bg="#f8fafc",
            font=("Helvetica", 11, "bold")
        ).pack(anchor="w")

        status_color = "#38a169" if camera["status"].lower() == "live" else "#e53e3e"

        tk.Label(
            info_wrap,
            text=f"{camera['name']} • {camera['location']} • Status: {camera['status']}",
            fg=status_color,
            bg="#f8fafc",
            font=("Helvetica", 10)
        ).pack(anchor="w", pady=(4, 0))

        timestamp = camera.get("timestamp")
        if timestamp:
            tk.Label(
                info_wrap,
                text=f"Latest frame: {timestamp}",
                fg="#718096",
                bg="#f8fafc",
                font=("Helvetica", 10)
            ).pack(anchor="w", pady=(4, 0))

    def open_bar_details(self, camera):
        bar_id = camera.get("bar_id")
        bar_info = self.get_bar_info(bar_id)
        sensor_data = self.controller.get_bar_with_sensor_data(bar_id) if bar_id else {}
        cameras = [
            cam for cam in self.police_cameras
            if cam.get("bar_id") == bar_id
        ]

        detail_window = ctk.CTkToplevel(self)
        detail_window.title(f"{camera.get('bar_name', 'Bar')} Details")
        detail_window.geometry("520x640")
        detail_window.configure(fg_color="#f0f4f8")
        detail_window.transient(self.winfo_toplevel())
        detail_window.grab_set()

        card = ctk.CTkFrame(
            detail_window,
            fg_color="white",
            corner_radius=12,
            border_width=1,
            border_color="#e2e8f0"
        )
        card.pack(fill="both", expand=True, padx=18, pady=18)

        title = bar_info.get("name") or camera.get("bar_name") or "Unknown Bar"
        district = bar_info.get("district") or camera.get("district") or "Unknown district"

        tk.Label(
            card,
            text=title,
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 18, "bold")
        ).pack(anchor="w", padx=18, pady=(18, 2))

        tk.Label(
            card,
            text=district,
            fg="#718096",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=18, pady=(0, 16))

        self.create_detail_section_header(card, "Bar Information")
        self.create_detail_row(card, "Address", bar_info.get("address") or "No address available")
        self.create_detail_row(card, "Capacity", sensor_data.get("capacity", "No capacity available"))

        self.create_detail_section_header(card, "Current Sensor Readings")
        self.create_detail_row(card, "Occupancy", self.format_sensor_value(sensor_data, "occupancy"))
        self.create_detail_row(card, "Air Quality", self.format_sensor_value(sensor_data, "aqi_value"))
        self.create_detail_row(card, "Light Level", self.format_sensor_value(sensor_data, "lux_value"))
        self.create_detail_row(card, "Latest Picture", sensor_data.get("image_ref") or "No picture frame available")

        self.create_detail_section_header(card, "Camera Locations")
        if cameras:
            for cam in cameras:
                camera_name = cam.get("name") or "Camera unavailable"
                location = cam.get("location") or "No location available"
                status = cam.get("status") or "Offline"
                self.create_detail_row(card, camera_name, f"{location} • {status}")
        else:
            self.create_detail_row(card, "Cameras", "No camera sensor registered")

        ctk.CTkButton(
            card,
            text="Close",
            command=detail_window.destroy,
            fg_color="#378ADD",
            hover_color="#2b6cb0",
            width=120,
            height=36
        ).pack(anchor="e", padx=18, pady=(16, 18))

    def get_bar_info(self, bar_id):
        if not bar_id:
            return {}

        for bar in self.controller.load_bars():
            if bar.get("id") == bar_id:
                return bar

        return {}

    def format_sensor_value(self, sensor_data, key):
        value = sensor_data.get(key)
        fallback_values = {
            "occupancy": "empty",
            "aqi_value": 50,
            "lux_value": 1000,
        }

        if value is None or value == fallback_values.get(key):
            return "No data found"

        return value

    def create_detail_section_header(self, parent, title):
        tk.Label(
            parent,
            text=title,
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 12, "bold")
        ).pack(anchor="w", padx=18, pady=(12, 6))

    def create_detail_row(self, parent, label, value):
        row = tk.Frame(parent, bg="white")
        row.pack(fill="x", padx=18, pady=3)

        tk.Label(
            row,
            text=label,
            fg="#718096",
            bg="white",
            font=("Helvetica", 10),
            width=18,
            anchor="w"
        ).pack(side="left")

        tk.Label(
            row,
            text=str(value),
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 10, "bold"),
            anchor="w",
            wraplength=300,
            justify="left"
        ).pack(side="left", fill="x", expand=True)

    def build_recent_captures_section(self, parent):
        captures_card = ctk.CTkFrame(
            parent,
            fg_color="white",
            corner_radius=12,
            border_width=1,
            border_color="#e2e8f0"
        )
        captures_card.pack(fill="both", expand=True)

        tk.Label(
            captures_card,
            text="Recent Captures",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 14, "bold")
        ).pack(anchor="w", padx=15, pady=(15, 10))

        captures = self.get_recent_captures()
        if not captures:
            tk.Label(
                captures_card,
                text="No recent captures",
                fg="#718096",
                bg="white",
                font=("Helvetica", 11)
            ).pack(anchor="w", padx=15, pady=10)
            return

        scroll_wrap = tk.Frame(captures_card, bg="white")
        scroll_wrap.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        self.capture_canvas = tk.Canvas(scroll_wrap, bg="white", highlightthickness=0)
        self.capture_canvas.pack(side="left", fill="both", expand=True)

        self.capture_scrollbar = tk.Scrollbar(
            scroll_wrap,
            orient="vertical",
            command=self.capture_canvas.yview
        )
        self.capture_scrollbar.pack(side="right", fill="y")

        self.capture_canvas.configure(yscrollcommand=self.capture_scrollbar.set)

        self.capture_list_frame = tk.Frame(self.capture_canvas, bg="white")
        self.capture_window = self.capture_canvas.create_window(
            (0, 0),
            window=self.capture_list_frame,
            anchor="nw"
        )

        self.capture_list_frame.bind("<Configure>", self._on_capture_frame_configure)
        self.capture_canvas.bind("<Configure>", self._on_capture_canvas_configure)

        for camera in captures:
            self.create_capture_item(self.capture_list_frame, camera)

    def _on_capture_frame_configure(self, _event):
        self.capture_canvas.configure(scrollregion=self.capture_canvas.bbox("all"))

    def _on_capture_canvas_configure(self, event):
        self.capture_canvas.itemconfig(self.capture_window, width=event.width)

    def create_capture_item(self, parent, camera):
        item = ctk.CTkFrame(
            parent,
            fg_color="#f7fafc",
            corner_radius=10,
            border_width=1,
            border_color="#e2e8f0"
        )
        item.pack(fill="x", pady=(0, 10))
        item.bind("<Button-1>", lambda _event, cam=camera: self.open_capture_preview(cam))

        title_label = tk.Label(
            item,
            text=camera.get("bar_name") or "Unknown bar",
            fg="#2d3748",
            bg="#f7fafc",
            font=("Helvetica", 11, "bold"),
            cursor="hand2"
        )
        title_label.pack(anchor="w", padx=10, pady=(10, 2))
        title_label.bind("<Button-1>", lambda _event, cam=camera: self.open_capture_preview(cam))

        district = camera.get("district") or "Unknown district"
        location = camera.get("location") or "No camera location"
        image_ref = camera.get("image_ref") or "No image reference"

        meta_label = tk.Label(
            item,
            text=f"{district} • {camera.get('name') or 'Camera'} • {location}",
            fg="#718096",
            bg="#f7fafc",
            font=("Helvetica", 10),
            cursor="hand2"
        )
        meta_label.pack(anchor="w", padx=10, pady=(0, 4))
        meta_label.bind("<Button-1>", lambda _event, cam=camera: self.open_capture_preview(cam))

        image_label = tk.Label(
            item,
            text=image_ref,
            fg="#2d3748",
            bg="#f7fafc",
            font=("Helvetica", 10, "bold"),
            wraplength=250,
            justify="left",
            cursor="hand2"
        )
        image_label.pack(anchor="w", padx=10, pady=(0, 4))
        image_label.bind("<Button-1>", lambda _event, cam=camera: self.open_capture_preview(cam))

        timestamp = camera.get("timestamp")
        if timestamp:
            timestamp_label = tk.Label(
                item,
                text=f"Captured: {timestamp}",
                fg="#718096",
                bg="#f7fafc",
                font=("Helvetica", 10),
                cursor="hand2"
            )
            timestamp_label.pack(anchor="w", padx=10, pady=(0, 8))
            timestamp_label.bind("<Button-1>", lambda _event, cam=camera: self.open_capture_preview(cam))

        ctk.CTkButton(
            item,
            text="Preview",
            command=lambda cam=camera: self.open_capture_preview(cam),
            fg_color="#378ADD",
            hover_color="#2b6cb0",
            width=90,
            height=28
        ).pack(anchor="e", padx=10, pady=(0, 10))

    def resolve_capture_image_path(self, image_ref):
        if not image_ref:
            return None

        candidates = [
            image_ref,
            os.path.join(os.getcwd(), image_ref),
            os.path.join(os.getcwd(), "Images", image_ref),
            os.path.join(os.getcwd(), "tmp", image_ref),
        ]

        for candidate in candidates:
            if os.path.isfile(candidate):
                return candidate

        return None

    def open_capture_preview(self, camera):
        image_ref = camera.get("image_ref") or "No image reference"
        title = camera.get("bar_name") or "Capture Preview"
        district = camera.get("district") or "Unknown district"
        location = camera.get("location") or "No camera location"
        timestamp = camera.get("timestamp")

        preview_window = ctk.CTkToplevel(self)
        preview_window.title(f"{title} Capture")
        preview_window.geometry("640x560")
        preview_window.configure(fg_color="#f0f4f8")
        preview_window.transient(self.winfo_toplevel())
        preview_window.grab_set()

        card = ctk.CTkFrame(
            preview_window,
            fg_color="white",
            corner_radius=12,
            border_width=1,
            border_color="#e2e8f0"
        )
        card.pack(fill="both", expand=True, padx=18, pady=18)

        tk.Label(
            card,
            text=title,
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 18, "bold")
        ).pack(anchor="w", padx=18, pady=(18, 2))

        details = f"{district} • {camera.get('name') or 'Camera'} • {location}"
        tk.Label(
            card,
            text=details,
            fg="#718096",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=18, pady=(0, 4))

        if timestamp:
            tk.Label(
                card,
                text=f"Captured: {timestamp}",
                fg="#718096",
                bg="white",
                font=("Helvetica", 10)
            ).pack(anchor="w", padx=18, pady=(0, 12))

        preview_frame = tk.Frame(card, bg="#0f172a", height=360)
        preview_frame.pack(fill="both", expand=True, padx=18, pady=(0, 12))
        preview_frame.pack_propagate(False)

        image_path = self.resolve_capture_image_path(image_ref)
        if image_path:
            try:
                from PIL import Image, ImageTk

                image = Image.open(image_path)
                image.thumbnail((560, 340))
                preview_window.capture_photo = ImageTk.PhotoImage(image)

                tk.Label(
                    preview_frame,
                    image=preview_window.capture_photo,
                    bg="#0f172a"
                ).pack(expand=True)
            except Exception:
                self.show_missing_capture(preview_frame, image_ref)
        else:
            self.show_missing_capture(preview_frame, image_ref)

        tk.Label(
            card,
            text=image_ref,
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 10, "bold"),
            wraplength=560,
            justify="left"
        ).pack(anchor="w", padx=18, pady=(0, 12))

        ctk.CTkButton(
            card,
            text="Close",
            command=preview_window.destroy,
            fg_color="#378ADD",
            hover_color="#2b6cb0",
            width=120,
            height=36
        ).pack(anchor="e", padx=18, pady=(0, 18))

    def show_missing_capture(self, parent, image_ref):
        tk.Label(
            parent,
            text=f"Image file not found\n{image_ref}",
            fg="white",
            bg="#0f172a",
            font=("Helvetica", 16, "bold"),
            justify="center",
            wraplength=420
        ).pack(expand=True)
