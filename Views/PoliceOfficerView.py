import tkinter as tk
import customtkinter as ctk
from Views.BaseView import BaseView


class PoliceOfficerView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Police Officer Loaded")

        self.sub_role_label.config(text="Smart City")
        self.role_label.config(text="Police Surveillance")
        self.subtitle_label.config(
            text="Live camera inventory, alert triage, and quick actions for Street of Bars"
        )

        self.clear_main()
        self.build_dashboard()

    def build_dashboard(self):
        self.dashboard_wrap = tk.Frame(self.main_container, bg="#f0f4f8")
        self.dashboard_wrap.pack(fill="both", expand=True)

        self.build_stats_row()
        self.build_content_row()

    def build_stats_row(self):
        stats_row = tk.Frame(self.dashboard_wrap, bg="#f0f4f8")
        stats_row.pack(fill="x", pady=(0, 20))

        stats = self.controller.get_police_stats()

        self.create_stat_card(
            stats_row, "Active Cameras", str(stats.get("active_cameras", 0))
        ).pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.create_stat_card(
            stats_row, "Open Alerts", str(stats.get("open_alerts", 0))
        ).pack(side="left", fill="x", expand=True, padx=10)

        self.create_stat_card(
            stats_row, "Units Nearby", str(stats.get("units_nearby", 0))
        ).pack(side="left", fill="x", expand=True, padx=10)

        self.create_stat_card(
            stats_row, "Reports Today", str(stats.get("reports_today", 0))
        ).pack(side="left", fill="x", expand=True, padx=(10, 0))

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
        self.build_alerts_section(right_side)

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
            text="Live Camera Feed",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 14, "bold")
        ).pack(anchor="w", padx=15, pady=(15, 10))

        cameras = self.controller.get_police_cameras()

        if not cameras:
            tk.Label(
                camera_card,
                text="No camera feeds available",
                fg="#718096",
                bg="white",
                font=("Helvetica", 11)
            ).pack(anchor="w", padx=15, pady=(0, 15))
            return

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

        for camera in cameras:
            self.create_camera_item(self.camera_list_frame, camera)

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

        feed_area = tk.Frame(item, bg="#0f172a", height=160)
        feed_area.pack(fill="x", padx=12, pady=(12, 10))
        feed_area.pack_propagate(False)

        tk.Label(
            feed_area,
            text=camera["name"],
            fg="white",
            bg="#0f172a",
            font=("Helvetica", 16, "bold")
        ).pack(expand=True)

        info_wrap = tk.Frame(item, bg="#f8fafc")
        info_wrap.pack(fill="x", padx=12, pady=(0, 12))

        tk.Label(
            info_wrap,
            text=camera["location"],
            fg="#2d3748",
            bg="#f8fafc",
            font=("Helvetica", 11, "bold")
        ).pack(anchor="w")

        status_color = "#38a169" if camera["status"].lower() == "live" else "#e53e3e"

        tk.Label(
            info_wrap,
            text=f"Status: {camera['status']}",
            fg=status_color,
            bg="#f8fafc",
            font=("Helvetica", 10)
        ).pack(anchor="w", pady=(4, 0))

    def build_alerts_section(self, parent):
        alerts_card = ctk.CTkFrame(
            parent,
            fg_color="white",
            corner_radius=12,
            border_width=1,
            border_color="#e2e8f0"
        )
        alerts_card.pack(fill="both", expand=True)

        tk.Label(
            alerts_card,
            text="Active Alerts",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 14, "bold")
        ).pack(anchor="w", padx=15, pady=(15, 10))

        alerts = self.controller.get_active_alerts()

        if not alerts:
            tk.Label(
                alerts_card,
                text="No active alerts",
                fg="#718096",
                bg="white",
                font=("Helvetica", 11)
            ).pack(anchor="w", padx=15, pady=10)
            return

        for alert in alerts:
            self.create_alert_item(
                alerts_card,
                alert["message"],
                alert["source"]
            )

    def create_alert_item(self, parent, title, source):
        item = ctk.CTkFrame(
            parent,
            fg_color="#f7fafc",
            corner_radius=10,
            border_width=1,
            border_color="#e2e8f0"
        )
        item.pack(fill="x", padx=15, pady=6)

        tk.Label(
            item,
            text=title,
            fg="#2d3748",
            bg="#f7fafc",
            font=("Helvetica", 11, "bold")
        ).pack(anchor="w", padx=10, pady=(10, 2))

        tk.Label(
            item,
            text=source,
            fg="#718096",
            bg="#f7fafc",
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=10, pady=(0, 10))