import tkinter as tk
from tkinter import messagebox, simpledialog
import customtkinter as ctk
from datetime import datetime
import os
from PIL import Image, ImageOps
from Views.BaseView import BaseView

class BarOwnerView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Bar Owner Loaded")

        self.sub_role_label.config(text="Smart Venue Dashboard")
        self.role_label.config(text="Bar Owner")
        self.subtitle_label.config(text="📡 Automatic monitoring from the sensor hub.\nReview and respond to assigned incidents.")
        self._image_refs: list[ctk.CTkImage] = []

    def setup_scroll(self):
        return

    def on_show(self):
        super().on_show()
        user = self.controller.model.current_user
        if not user or (user.role or "").strip().lower() != "bar owner":
            self.controller.nav.route("Login")
            return

        self.clear_main()
        self.build_dashboard()
    
    def build_dashboard(self):
        self._image_refs = []
        owned_bars = self.controller.load_bars_for_current_owner()

        dashboard = ctk.CTkScrollableFrame(
            self.main_container,
            fg_color="#f0f4f8",
            corner_radius=0,
            scrollbar_button_color="#a0aec0",
            scrollbar_button_hover_color="#718096",
        )
        dashboard.pack(fill="both", expand=True)

        if not owned_bars:
            self.build_empty_state(dashboard)
            return

        self.build_incident_section(dashboard)

        for index, bar in enumerate(owned_bars):
            sensor = self.controller.get_sensor_data_for_bar(
                bar.get("id"),
                bar.get("district", "")
            )
            self.build_bar_dashboard(
                dashboard,
                bar,
                sensor,
                pady=(0, 18 if index < len(owned_bars) - 1 else 0)
            )

    def build_incident_section(self, parent):
        incidents = self.controller.get_incidents_for_current_owner()
        active_incidents = [
            incident for incident in incidents
            if (incident.get("status") or "").strip().lower() != "resolved"
        ]

        section = ctk.CTkFrame(
            parent,
            fg_color="white",
            corner_radius=18,
            border_width=0
        )
        section.pack(fill="x", pady=(0, 18))

        header = tk.Frame(section, bg="white")
        header.pack(fill="x", padx=22, pady=(18, 8))

        tk.Label(
            header,
            text="Assigned Incidents",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 16, "bold")
        ).pack(side="left")

        count_text = f"{len(active_incidents)} active"
        tk.Label(
            header,
            text=count_text,
            fg="#7c3aed" if active_incidents else "#38a169",
            bg="white",
            font=("Helvetica", 11, "bold")
        ).pack(side="right")

        tk.Label(
            section,
            text="City Council incidents for your venues. Add a response or update the working status.",
            fg="#718096",
            bg="white",
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=22, pady=(0, 12))

        if not active_incidents:
            tk.Label(
                section,
                text="No active incidents for your venues.",
                fg="#38a169",
                bg="#f0fff4",
                font=("Helvetica", 10, "bold"),
                padx=12,
                pady=8
            ).pack(fill="x", padx=22, pady=(0, 18))
            return

        for incident in active_incidents:
            self.build_incident_card(section, incident)

    def build_incident_card(self, parent, incident):
        card = ctk.CTkFrame(
            parent,
            fg_color="#f8fafc",
            corner_radius=12,
            border_width=1,
            border_color="#e2e8f0"
        )
        card.pack(fill="x", padx=22, pady=(0, 12))

        top = tk.Frame(card, bg="#f8fafc")
        top.pack(fill="x", padx=14, pady=(12, 4))

        tk.Label(
            top,
            text=f"#{incident.get('id')}  {incident.get('bar_name', 'Unknown Bar')}",
            fg="#2d3748",
            bg="#f8fafc",
            font=("Helvetica", 12, "bold")
        ).pack(side="left")

        status = incident.get("status", "Open")
        status_fg, status_bg = self._incident_status_colors(status)
        tk.Label(
            top,
            text=status,
            fg=status_fg,
            bg=status_bg,
            font=("Helvetica", 9, "bold"),
            padx=8,
            pady=3
        ).pack(side="right")

        detail = (
            f"{incident.get('type', 'General')} • {incident.get('severity', 'Medium')} "
            f"• Created {incident.get('created_at', '')}"
        )
        tk.Label(
            card,
            text=detail,
            fg="#718096",
            bg="#f8fafc",
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=14, pady=(0, 8))

        notes = incident.get("notes") if isinstance(incident.get("notes"), list) else []
        latest_note = "No notes yet."
        if notes:
            note = notes[-1]
            latest_note = f"{note.get('author_role', 'User')}: {note.get('text', '')}"

        tk.Label(
            card,
            text=latest_note,
            fg="#4a5568",
            bg="#f8fafc",
            justify="left",
            wraplength=820,
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=14, pady=(0, 10))

        actions = tk.Frame(card, bg="#f8fafc")
        actions.pack(fill="x", padx=14, pady=(0, 12))

        ctk.CTkButton(
            actions,
            text="Add Response",
            fg_color="#4da6ff",
            hover_color="#3d96ef",
            text_color="white",
            corner_radius=8,
            height=32,
            width=120,
            font=("Helvetica", 10),
            command=lambda item=incident: self.add_incident_response(item)
        ).pack(side="left")

        if str(status).lower() == "open":
            ctk.CTkButton(
                actions,
                text="Acknowledge",
                fg_color="#d69e2e",
                hover_color="#b7791f",
                text_color="white",
                corner_radius=8,
                height=32,
                width=115,
                font=("Helvetica", 10),
                command=lambda item=incident: self.update_owner_incident_status(item, "Acknowledged")
            ).pack(side="left", padx=(8, 0))

        if str(status).lower() in ("open", "acknowledged"):
            ctk.CTkButton(
                actions,
                text="In Progress",
                fg_color="#7c3aed",
                hover_color="#6d28d9",
                text_color="white",
                corner_radius=8,
                height=32,
                width=115,
                font=("Helvetica", 10),
                command=lambda item=incident: self.update_owner_incident_status(item, "In Progress")
            ).pack(side="left", padx=(8, 0))

    def add_incident_response(self, incident):
        note = simpledialog.askstring(
            "Add Response",
            f"Add a response for incident #{incident.get('id')}:",
            parent=self,
        )
        if note is None:
            return

        if self.controller.add_incident_note(incident.get("id"), note, "Bar Owner"):
            messagebox.showinfo("Response Saved", "Your response was added to the incident.")
            self.reload_dashboard()
        else:
            messagebox.showerror("Response Error", "Could not save your response.")

    def update_owner_incident_status(self, incident, status):
        if self.controller.update_incident_status(incident.get("id"), status):
            messagebox.showinfo("Incident Updated", f"Incident marked as {status}.")
            self.reload_dashboard()
        else:
            messagebox.showerror("Incident Error", "Could not update the incident.")

    def reload_dashboard(self):
        self.clear_main()
        self.build_dashboard()

    def _incident_status_colors(self, status):
        status_key = str(status).strip().lower()
        colors = {
            "open": ("#c53030", "#fed7d7"),
            "acknowledged": ("#d69e2e", "#fef3c7"),
            "in progress": ("#2b6cb0", "#ebf8ff"),
            "resolved": ("#276749", "#c6f6d5"),
            "escalated": ("#7c2d12", "#ffedd5"),
        }
        return colors.get(status_key, ("#4a5568", "#edf2f7"))

    def build_empty_state(self, parent):
        empty_card = ctk.CTkFrame(
            parent,
            fg_color="white",
            corner_radius=18,
            border_width=0
        )
        empty_card.pack(fill="x", pady=(10, 0))

        tk.Label(
            empty_card,
            text="No bars assigned to your account.",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 14, "bold")
        ).pack(pady=(24, 6))

        tk.Label(
            empty_card,
            text="Ask the system administrator to add your user id as the owner_id in bars.json.",
            fg="#718096",
            bg="white",
            font=("Helvetica", 11)
        ).pack(pady=(0, 24))

    def build_bar_dashboard(self, parent, bar, sensor, pady):
        card = ctk.CTkFrame(
            parent,
            fg_color="white",
            corner_radius=18,
            border_width=0
        )
        card.pack(fill="x", pady=pady)

        header = tk.Frame(card, bg="white")
        header.pack(fill="x", padx=22, pady=(18, 8))

        title_area = tk.Frame(header, bg="white")
        title_area.pack(side="left", fill="x", expand=True)

        tk.Label(
            title_area,
            text=bar.get("name", "Unknown Bar"),
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 16, "bold")
        ).pack(anchor="w")

        details = self._format_bar_details(bar)
        tk.Label(
            title_area,
            text=details,
            fg="#718096",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", pady=(4, 0))

        status_text, status_color = self._overall_status(sensor)
        tk.Label(
            header,
            text=status_text,
            fg=status_color,
            bg="white",
            font=("Helvetica", 11, "bold")
        ).pack(side="right", padx=(12, 0))

        metrics = tk.Frame(card, bg="white")
        metrics.pack(fill="x", padx=22, pady=(8, 16))

        for column in range(3):
            metrics.grid_columnconfigure(column, weight=1, uniform="metric")

        light_value = self._first_sensor_value(sensor, "light_level", "lighting", "light")
        air_value = self._first_sensor_value(sensor, "air_quality", "aqi", "air")
        crowd_value, crowd_is_count = self._crowd_reading(sensor)

        self.build_light_card(metrics, 0, light_value)
        self.build_air_card(metrics, 1, air_value)
        self.build_crowd_card(
            metrics,
            2,
            crowd_value,
            bar.get("capacity"),
            crowd_is_count,
            sensor,
            bar
        )
        metrics.bind("<Configure>", lambda _e, frame=metrics: self._sync_metric_layout(frame))
        metrics.after_idle(lambda frame=metrics: self._sync_metric_layout(frame))

        self.build_bottom_info(card, sensor)

    def _sync_metric_layout(self, metrics):
        stacked = metrics.winfo_width() < 760
        for index, child in enumerate(metrics.winfo_children()):
            if stacked:
                child.grid_configure(
                    row=index,
                    column=0,
                    sticky="nsew",
                    padx=0,
                    pady=(0 if index == 0 else 12, 0),
                )
            else:
                child.grid_configure(
                    row=0,
                    column=index,
                    sticky="nsew",
                    padx=(0 if index == 0 else 14, 0),
                    pady=0,
                )

        for column in range(3):
            metrics.grid_columnconfigure(
                column,
                weight=1 if not stacked or column == 0 else 0,
                uniform="metric" if not stacked else "",
            )

    def build_light_card(self, parent, column, light_value):
        light = self._to_number(light_value)
        progress = min((light or 0) / 100, 1)

        card = self._sensor_card(parent, column)

        tk.Label(
            card,
            text="Ambient Light & Outdoor Lights",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(anchor="w", padx=18, pady=(16, 4))

        tk.Label(
            card,
            text="LDR sensor decides when facade lights turn on.",
            fg="#a0aec0",
            bg="white",
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=18, pady=(0, 14))

        row = tk.Frame(card, bg="white")
        row.pack(fill="x", padx=18)

        tk.Label(row, text="💡", bg="white", font=("Helvetica", 16)).pack(side="left")
        tk.Label(
            row,
            text="Ambient light:",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 10)
        ).pack(side="left", padx=(12, 0))

        tk.Label(
            row,
            text=f"{int(light) if light is not None else 'N/A'} lx",
            fg="#2b6cb0",
            bg="#ebf8ff",
            font=("Helvetica", 10, "bold"),
            padx=12,
            pady=6
        ).pack(side="right")

        self._progress_line(card, progress, "#3182ce")

        if light is not None and light < 30:
            light_status = "Lights: ON"
            status_color = "#2f855a"
        else:
            light_status = "Lights: OFF (daylight)"
            status_color = "#2f855a"

        tk.Label(
            card,
            text=light_status,
            fg=status_color,
            bg="white",
            font=("Helvetica", 10, "bold")
        ).pack(anchor="w", padx=18, pady=(8, 10))

        self._divider(card)
        self._bullet(card, "#2f855a", "Lights turn ON automatically when lux < 30")
        self._bullet(card, "#3182ce", "Current sensor reading from venue")

    def build_air_card(self, parent, column, air_value):
        air = self._to_number(air_value)
        progress = min((air or 0) / 150, 1)

        card = self._sensor_card(parent, column)

        tk.Label(
            card,
            text="Indoor Air Quality",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(anchor="w", padx=18, pady=(16, 4))

        tk.Label(
            card,
            text="Live AQI from the interior sensor.",
            fg="#a0aec0",
            bg="white",
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=18, pady=(0, 14))

        row = tk.Frame(card, bg="white")
        row.pack(fill="x", padx=18)

        tk.Label(row, text="🌿", bg="white", font=("Helvetica", 16)).pack(side="left")
        tk.Label(
            row,
            text="AQI:",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 10)
        ).pack(side="left", padx=(12, 0))

        tk.Label(
            row,
            text=f"{int(air) if air is not None else 'N/A'} AQI",
            fg="#742a2a",
            bg="#fff5f5",
            font=("Helvetica", 10, "bold"),
            padx=12,
            pady=6
        ).pack(side="right")

        if air is not None and air > 100:
            line_color = "#e53e3e"
        elif air is not None and air > 50:
            line_color = "#d69e2e"
        else:
            line_color = "#38a169"

        self._progress_line(card, progress, line_color)

        status = self._air_status(air_value)
        status_text = "URGENT — Ventilate now!" if status == "Poor" else f"Air quality: {status}"

        tk.Label(
            card,
            text=status_text,
            fg=line_color,
            bg="white",
            font=("Helvetica", 10, "bold")
        ).pack(anchor="w", padx=18, pady=(8, 10))

        self._divider(card)
        self._bullet(card, "#38a169", "0-50: Good")
        self._bullet(card, "#d69e2e", "51-100: Moderate")
        self._bullet(card, "#e53e3e", "100+: Poor — ventilation needed")

    def build_crowd_card(self, parent, column, crowd_value, capacity, crowd_is_count, sensor, bar):
        crowd_percent = self._crowd_percent(crowd_value, capacity, crowd_is_count)
        progress = min((crowd_percent or 0) / 100, 1)
        camera_count = self._first_sensor_value(sensor, "camera_count")
        camera = self._camera_for_bar(bar)

        card = self._sensor_card(parent, column)

        tk.Label(
            card,
            text="Outdoor Seating & Crowd",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(anchor="w", padx=18, pady=(16, 4))

        tk.Label(
            card,
            text="Camera + ultrasonic crowd monitoring.",
            fg="#a0aec0",
            bg="white",
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=18, pady=(0, 14))

        camera_row = tk.Frame(card, bg="white")
        camera_row.pack(fill="x", padx=18)

        tk.Label(camera_row, text="📷", bg="white", font=("Helvetica", 14)).pack(side="left")
        tk.Label(
            camera_row,
            text="Camera count:",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 10)
        ).pack(side="left", padx=(12, 0))

        tk.Label(
            camera_row,
            text=f"{camera_count if camera_count is not None else 'N/A'} cameras",
            fg="#2b6cb0",
            bg="#ebf8ff",
            font=("Helvetica", 10, "bold"),
            padx=12,
            pady=6
        ).pack(side="right")

        self._divider(card)

        crowd_row = tk.Frame(card, bg="white")
        crowd_row.pack(fill="x", padx=18, pady=(8, 0))

        tk.Label(crowd_row, text="👥", bg="white", font=("Helvetica", 14)).pack(side="left")
        tk.Label(
            crowd_row,
            text="Occupancy:",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 10)
        ).pack(side="left", padx=(12, 0))

        tk.Label(
            crowd_row,
            text=self._crowd_value(crowd_value, capacity, crowd_is_count),
            fg="#742a2a",
            bg="#fff5f5",
            font=("Helvetica", 10, "bold"),
            padx=12,
            pady=6
        ).pack(side="right")

        self._progress_line(card, progress, "#3182ce")

        tk.Label(
            card,
            text=f"Capacity: {capacity if capacity else 'N/A'} guests",
            fg="#718096",
            bg="white",
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=18, pady=(8, 12))

        camera_box = tk.Frame(card, bg="#f1f5f9", height=90)
        camera_box.pack(fill="x", padx=18, pady=(0, 16))
        camera_box.pack_propagate(False)

        if camera is None:
            tk.Label(
                camera_box,
                text="📷 No camera assigned to this bar",
                fg="#a0aec0",
                bg="#f1f5f9",
                font=("Helvetica", 10, "bold")
            ).pack(expand=True)
            return

        frame_paths = camera.get("frames", [])
        camera_content = tk.Frame(camera_box, bg="#f1f5f9")
        camera_content.pack(fill="both", expand=True, padx=12, pady=10)

        tk.Label(
            camera_content,
            text=f"{camera['camera_id']}  •  {camera['location']}",
            fg="#2d3748",
            bg="#f1f5f9",
            font=("Helvetica", 10, "bold"),
            wraplength=180,
            justify="left"
        ).pack(side="left", fill="x", expand=True, anchor="w")

        view_button = ctk.CTkButton(
            camera_content,
            text="View Camera",
            state="normal" if frame_paths else "disabled",
            command=lambda current=camera: self.open_camera_modal(current),
            fg_color="#378ADD" if frame_paths else "#a0aec0",
            hover_color="#2b6cb0" if frame_paths else "#a0aec0",
            text_color="white",
            corner_radius=8,
            height=32,
            width=120,
            font=("Helvetica", 10)
        )
        view_button.pack(side="right", padx=(10, 0))

    def _camera_for_bar(self, bar):
        bar_id = bar.get("id")
        if bar_id is None:
            return None

        try:
            cameras = self.controller.police.get_cameras()
        except Exception as error:
            print(f"Could not load bar owner camera: {error}")
            return None

        for camera in cameras:
            if str(camera.get("bar_id")) == str(bar_id):
                return camera

        return None

    def open_camera_modal(self, camera):
        frame_paths = camera.get("frames", [])
        modal_frames = []
        for path in frame_paths:
            image = self._create_ctk_image(path, size=(700, 430))
            if image is not None:
                modal_frames.append({"path": path, "image": image})

        if not modal_frames:
            return

        modal = ctk.CTkToplevel(self)
        modal.title(f"{camera['bar_name']} - Camera Feed")
        modal.geometry("760x560")
        modal.resizable(False, False)
        modal.configure(fg_color="white")
        modal.grab_set()

        animation = {
            "running": True,
            "index": 0,
            "after_id": None,
        }

        header = ctk.CTkFrame(modal, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(16, 0))

        ctk.CTkLabel(
            header,
            text=f"{camera['bar_name']} - Camera Feed",
            text_color="#2d3748",
            font=("Helvetica", 14, "bold"),
        ).pack(side="left")

        ctk.CTkLabel(
            header,
            text="LIVE FEED",
            text_color="#276749",
            fg_color="#c6f6d5",
            corner_radius=6,
            font=("Helvetica", 9, "bold"),
        ).pack(side="right", ipadx=8, ipady=3)

        ctk.CTkLabel(
            modal,
            text=(
                f"{camera['camera_id']}  •  {camera['location']}  •  "
                f"{camera['district']}"
            ),
            text_color="#718096",
            font=("Helvetica", 10),
            anchor="w",
        ).pack(fill="x", padx=20, pady=(3, 12))

        frame_label = ctk.CTkLabel(
            modal,
            text="",
            image=modal_frames[0]["image"],
            fg_color="#131722",
            width=700,
            height=430,
        )
        frame_label.pack(padx=20)

        feed_meta = ctk.CTkFrame(modal, fg_color="transparent")
        feed_meta.pack(fill="x", padx=20, pady=(8, 14))

        timestamp_label = ctk.CTkLabel(
            feed_meta,
            text="",
            text_color="#718096",
            font=("Helvetica", 10),
        )
        timestamp_label.pack(side="left")

        def close_modal():
            animation["running"] = False
            if animation["after_id"] is not None:
                try:
                    modal.after_cancel(animation["after_id"])
                except Exception:
                    pass
            modal.destroy()

        ctk.CTkButton(
            feed_meta,
            text="Close",
            command=close_modal,
            fg_color="#378ADD",
            hover_color="#2b6cb0",
            text_color="white",
            corner_radius=8,
            height=32,
            width=90,
            font=("Helvetica", 11),
        ).pack(side="right")

        ctk.CTkLabel(
            feed_meta,
            text="● REC",
            text_color="#e53e3e",
            font=("Helvetica", 10, "bold"),
        ).pack(side="right", padx=(0, 12))

        def update_feed():
            if not animation["running"] or not modal.winfo_exists():
                return

            current_frame = modal_frames[animation["index"]]
            frame_label.configure(image=current_frame["image"])
            timestamp_label.configure(
                text=datetime.now().strftime("%Y-%m-%d  %H:%M:%S")
            )
            animation["index"] = (animation["index"] + 1) % len(modal_frames)
            animation["after_id"] = modal.after(1400, update_feed)

        modal.protocol("WM_DELETE_WINDOW", close_modal)
        update_feed()

    def _create_ctk_image(self, image_path, size):
        if not image_path or not os.path.isfile(image_path):
            return None

        try:
            with Image.open(image_path) as source:
                prepared = ImageOps.pad(
                    source.convert("RGB"),
                    size,
                    method=Image.Resampling.LANCZOS,
                    color="#131722",
                    centering=(0.5, 0.5),
                )

            ctk_image = ctk.CTkImage(
                light_image=prepared,
                dark_image=prepared,
                size=size,
            )
            self._image_refs.append(ctk_image)
            return ctk_image
        except OSError as error:
            print(f"Could not load camera image '{image_path}': {error}")
            return None

    def build_bottom_info(self, parent, sensor):
        info = ctk.CTkFrame(
            parent,
            fg_color="#eef6ff",
            corner_radius=14,
            border_width=0
        )
        info.pack(fill="x", padx=22, pady=(0, 18))

        timestamp = self._first_sensor_value(sensor, "timestamp", "time", "last_updated")
        if timestamp not in (None, ""):
            updated_text = f"Last sensor update: {timestamp}"
        else:
            updated_text = "Last sensor update: No readings available"

        tk.Label(
            info,
            text=updated_text,
            fg="#2b6cb0",
            bg="#eef6ff",
            font=("Helvetica", 10, "bold")
        ).pack(anchor="w", padx=14, pady=(10, 2))

        tk.Label(
            info,
            text="Automatic sensor dashboard. Values are display-only for bar owners.",
            fg="#5a6c7d",
            bg="#eef6ff",
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=14, pady=(0, 10))

    def _sensor_card(self, parent, column):
        card = ctk.CTkFrame(
            parent,
            fg_color="white",
            corner_radius=18,
            border_width=0
        )
        card.grid(
            row=0,
            column=column,
            sticky="nsew",
            padx=(0 if column == 0 else 14, 0)
        )
        return card

    def _progress_line(self, parent, value, color):
        bar = ctk.CTkProgressBar(
            parent,
            height=7,
            corner_radius=0,
            fg_color="#e2e8f0",
            progress_color=color
        )
        bar.pack(fill="x", padx=18, pady=(10, 0))
        bar.set(value)

    def _divider(self, parent):
        tk.Frame(
            parent,
            bg="#e2e8f0",
            height=1
        ).pack(fill="x", padx=18, pady=(10, 10))

    def _bullet(self, parent, color, text):
        row = tk.Frame(parent, bg="white")
        row.pack(fill="x", padx=18, pady=(2, 0))

        tk.Label(
            row,
            text="●",
            fg=color,
            bg="white",
            font=("Helvetica", 9)
        ).pack(side="left", padx=(0, 10))

        tk.Label(
            row,
            text=text,
            fg="#718096",
            bg="white",
            font=("Helvetica", 10)
        ).pack(side="left")

    def _format_bar_details(self, bar):
        parts = []

        if bar.get("district"):
            parts.append(f"📍 {bar.get('district')}")
        if bar.get("address"):
            parts.append(bar.get("address"))
        if bar.get("capacity"):
            parts.append(f"Capacity: {bar.get('capacity')}")

        return "  •  ".join(parts) if parts else "Venue details unavailable"

    def _first_sensor_value(self, sensor, *keys):
        if not sensor:
            return None

        for key in keys:
            value = sensor.get(key)
            if value not in (None, ""):
                return value

        return None

    def _display_value(self, value, fallback):
        return fallback if value in (None, "") else str(value)

    def _to_number(self, value):
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    def _crowd_reading(self, sensor):
        if not sensor:
            return None, False

        for key in ("people_count", "current_count", "visitor_count"):
            value = sensor.get(key)
            if value not in (None, ""):
                return value, True

        return self._first_sensor_value(sensor, "crowd_density", "occupancy", "crowd"), False

    def _crowd_percent(self, value, capacity, is_count):
        crowd = self._to_number(value)
        if crowd is None:
            return None

        capacity_number = self._to_number(capacity)
        if is_count and capacity_number:
            return (crowd / capacity_number) * 100

        return crowd

    def _overall_status(self, sensor):
        if not sensor:
            return "No Live Data", "#a0aec0"

        air_value = self._first_sensor_value(sensor, "air_quality", "aqi", "air")
        crowd_value, crowd_is_count = self._crowd_reading(sensor)

        air = self._to_number(air_value)
        crowd = self._crowd_percent(crowd_value, None, crowd_is_count)

        if (air is not None and air > 100) or (crowd is not None and crowd >= 80):
            return "Needs Attention", "#e53e3e"
        if (air is not None and air > 50) or (crowd is not None and crowd >= 50):
            return "Monitor", "#d69e2e"

        return "Normal", "#38a169"

    def _light_status(self, value):
        light = self._to_number(value)

        if light is None:
            return "Unavailable"
        if light < 30:
            return "Dim"
        if light <= 75:
            return "Comfortable"

        return "Bright"

    def _light_color(self, value):
        light = self._to_number(value)

        if light is None:
            return "#a0aec0"
        if light < 30:
            return "#d69e2e"
        if light <= 75:
            return "#38a169"

        return "#3182ce"

    def _air_status(self, value):
        air = self._to_number(value)

        if air is None:
            return "Unavailable"
        if air <= 50:
            return "Good"
        if air <= 100:
            return "Moderate"

        return "Poor"

    def _air_color(self, value):
        air = self._to_number(value)

        if air is None:
            return "#a0aec0"
        if air <= 50:
            return "#38a169"
        if air <= 100:
            return "#d69e2e"

        return "#e53e3e"

    def _crowd_value(self, value, capacity, is_count):
        if value in (None, ""):
            return "N/A"

        crowd = self._to_number(value)
        capacity_number = self._to_number(capacity)

        if is_count and crowd is not None and capacity_number:
            return f"{int(crowd)} / {int(capacity_number)}"
        if crowd is not None:
            return f"{int(crowd)}%"

        return str(value)

    def _crowd_status(self, value, capacity=None, is_count=False):
        crowd = self._crowd_percent(value, capacity, is_count)

        if crowd is None:
            return "Unavailable"
        if crowd < 50:
            return "Low"
        if crowd < 80:
            return "Busy"

        return "Packed"

    def _crowd_color(self, value, capacity=None, is_count=False):
        crowd = self._crowd_percent(value, capacity, is_count)

        if crowd is None:
            return "#a0aec0"
        if crowd < 50:
            return "#38a169"
        if crowd < 80:
            return "#d69e2e"

        return "#e53e3e"
