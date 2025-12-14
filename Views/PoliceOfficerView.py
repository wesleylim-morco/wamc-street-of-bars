import tkinter as tk
from typing import Callable

from Model.app_state import PoliceCamera


# Darken on hover
def darken_color(hex_color, factor=0.85):
    hex_color = hex_color.lstrip('#')
    r = int(hex_color[0:2], 16)
    g = int(hex_color[2:4], 16)
    b = int(hex_color[4:6], 16)
    r = int(r * factor)
    g = int(g * factor)
    b = int(b * factor)
    return f"#{r:02x}{g:02x}{b:02x}"


def add_hover_darkening(widget, normal_color, factor=0.85):
    darker = darken_color(normal_color, factor)
    widget.bind("<Enter>", lambda e: widget.config(bg=darker))
    widget.bind("<Leave>", lambda e: widget.config(bg=normal_color))

class PoliceOfficerView(tk.Frame):
    def __init__(self, master: tk.Misc, controller):
        super().__init__(master, bg="white")
        self.controller = controller 
        # Colors
        self.bg_color = "#e8ecf1"
        self.card_bg = "#ffffff"
        self.primary_blue = "#4da6ff"
        self.green = "#00d084"
        self.red = "#ff4757"
        self.orange = "#ffa502"
        self.dark_bg = "#1e2739"
        self.text_dark = "#2c3e50"
        self.text_light = "#7f8c8d"

        # Widget
        self.time_label = None
        self.camera_count_label = None
        self.active_count_label = None
        self.alerts_count_label = None
        self.camera_name_label = None
        self.camera_location_label = None
        self.camera_address_label = None
        self.camera_status_label = None
        self.alerts_tab_label = None
        self.alerts_display = None

        self.create_widgets()

    def create_widgets(self):
        # Header
        header = tk.Frame(self, bg=self.primary_blue, height=80)
        header.pack(fill=tk.X, padx=20, pady=20)
        header.pack_propagate(False)

        # --- Welcome label (updated in refresh) ---
        self.welcome_label = tk.Label(
            header,
            text="Hello Dear Guest",   # temporary
            font=("Arial", 12),
            bg=self.primary_blue,
            fg="white"
        )
        self.welcome_label.pack(anchor="w", padx=20, pady=(8, 0))


        header_left = tk.Frame(header, bg=self.primary_blue)
        header_left.pack(side=tk.LEFT, padx=20)

        tk.Label(header_left, text="Smart City", font=("Arial", 12),
                 bg=self.primary_blue, fg="white").pack(anchor="w")
        tk.Label(header_left, text="Police Surveillance", font=("Arial", 24, "bold"),
                 bg=self.primary_blue, fg="white").pack(anchor="w")

        # Alert button
        alert_btn_frame = tk.Frame(header, bg=self.red, height=40)
        alert_btn_frame.pack(side=tk.RIGHT, padx=20)
        self.alerts_button_label = tk.Label(alert_btn_frame, text="🔔 6 Alerts",
                                            font=("Arial", 14, "bold"),
                                            bg=self.red, fg="white", padx=20, pady=8,
                                            cursor="hand2")
        self.alerts_button_label.pack()
        add_hover_darkening(self.alerts_button_label, self.red)

        # Subtitle
        subtitle_frame = tk.Frame(self, bg=self.card_bg, height=60)
        subtitle_frame.pack(fill=tk.X, padx=20, pady=(0, 20))
        subtitle_frame.pack_propagate(False)

        tk.Label(subtitle_frame,
                 text="Live camera inventory, alert triage, and quick actions for Street of Bars",
                 font=("Arial", 13), bg=self.card_bg, fg=self.text_dark).pack(expand=True)

        # Stats cards
        stats_frame = tk.Frame(self, bg=self.bg_color)
        stats_frame.pack(fill=tk.X, padx=20, pady=(0, 20))

        self.camera_count_label = self.create_stat_card(stats_frame, "📷", "0", "Cameras",
                                                        self.primary_blue, clickable=True)
        self.active_count_label = self.create_stat_card(stats_frame, "●", "0", "Active",
                                                        self.green, clickable=True)
        self.alerts_count_label = self.create_stat_card(stats_frame, "●", "0", "Total Alerts",
                                                        self.orange, clickable=True)

        # Main content area
        content_frame = tk.Frame(self, bg=self.bg_color)
        content_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))

        # Left panel
        left_panel = tk.Frame(content_frame, bg=self.card_bg, width=850)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))

        # Tabs
        tab_frame = tk.Frame(left_panel, bg=self.card_bg)
        tab_frame.pack(fill=tk.X, padx=20, pady=20)

        self.all_cameras_tab = tk.Label(tab_frame, text="All Cameras",
                                        font=("Arial", 11, "bold"),
                                        bg=self.primary_blue, fg="white",
                                        padx=20, pady=8, cursor="hand2")
        self.all_cameras_tab.pack(side=tk.LEFT, padx=(0, 5))
        add_hover_darkening(self.all_cameras_tab, self.primary_blue)

        self.alerts_tab_label = tk.Label(tab_frame, text="Alerts Only (0)",
                                         font=("Arial", 11),
                                         bg="#f0f0f0", fg=self.text_dark,
                                         padx=20, pady=8, cursor="hand2")
        self.alerts_tab_label.pack(side=tk.LEFT)
        add_hover_darkening(self.alerts_tab_label, "#f0f0f0")

        # Camera info
        camera_info = tk.Frame(left_panel, bg=self.card_bg)
        camera_info.pack(fill=tk.X, padx=20, pady=(0, 15))

        cam_left = tk.Frame(camera_info, bg=self.card_bg)
        cam_left.pack(side=tk.LEFT)

        tk.Label(cam_left, text="📷", font=("Arial", 24),
                 bg=self.card_bg).pack(side=tk.LEFT, padx=(0, 15))

        cam_details = tk.Frame(cam_left, bg=self.card_bg)
        cam_details.pack(side=tk.LEFT)

        self.camera_name_label = tk.Label(cam_details, text="Camera Name",
                                          font=("Arial", 14, "bold"),
                                          bg=self.card_bg, fg=self.text_dark)
        self.camera_name_label.pack(anchor="w")

        self.camera_location_label = tk.Label(cam_details, text="Location",
                                              font=("Arial", 11),
                                              bg=self.card_bg, fg=self.text_light)
        self.camera_location_label.pack(anchor="w")

        self.camera_address_label = tk.Label(cam_details, text="Address",
                                             font=("Arial", 10),
                                             bg=self.card_bg, fg=self.text_light)
        self.camera_address_label.pack(anchor="w")

        # Active badge
        self.camera_status_label = tk.Label(camera_info, text="● active",
                                            font=("Arial", 10, "bold"),
                                            bg="#e6faf3", fg=self.green,
                                            padx=12, pady=5)
        self.camera_status_label.pack(side=tk.RIGHT)

        # Video frame
        video_frame = tk.Frame(left_panel, bg=self.dark_bg, height=400)
        video_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))
        video_frame.pack_propagate(False)

        # Live badge
        live_badge = tk.Label(video_frame, text="● LIVE", font=("Arial", 10, "bold"),
                              bg=self.red, fg="white", padx=10, pady=5)
        live_badge.place(x=15, y=15)

        # Video icon and time
        video_content = tk.Frame(video_frame, bg=self.dark_bg)
        video_content.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(video_content, text="🎥", font=("Arial", 48),
                 bg=self.dark_bg, fg="#4a5568").pack()
        tk.Label(video_content, text="Live Feed", font=("Arial", 14),
                 bg=self.dark_bg, fg="#a0aec0").pack()

        tk.Label(video_content, text="🕐", font=("Arial", 24),
                 bg=self.dark_bg, fg="#4a5568").pack(pady=5)

        self.time_label = tk.Label(video_content, text="00:00:00",
                                   font=("Arial", 14), bg=self.dark_bg, fg="#a0aec0")
        self.time_label.pack()

        # Right panel
        right_panel = tk.Frame(content_frame, bg=self.card_bg, width=350)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, padx=(10, 0))
        right_panel.pack_propagate(False)

        tk.Label(right_panel, text="Operational Cues", font=("Arial", 16, "bold"),
                 bg=self.card_bg, fg=self.text_dark).pack(anchor="w", padx=20, pady=20)

        # Status section
        status_frame = tk.Frame(right_panel, bg=self.card_bg)
        status_frame.pack(fill=tk.X, padx=20, pady=(0, 20))

        tk.Label(status_frame, text="● Status", font=("Arial", 11, "bold"),
                 bg=self.card_bg, fg=self.primary_blue).pack(anchor="w")

        status_info = tk.Frame(status_frame, bg=self.card_bg)
        status_info.pack(fill=tk.X, pady=5)

        tk.Label(status_info, text="● Active", font=("Arial", 10),
                 bg=self.card_bg, fg=self.green).pack(side=tk.LEFT, padx=(20, 10))
        tk.Label(status_info, text="● Inactive", font=("Arial", 10),
                 bg=self.card_bg, fg=self.text_light).pack(side=tk.LEFT)

        # Alerts section
        alerts_header_frame = tk.Frame(right_panel, bg=self.card_bg)
        alerts_header_frame.pack(fill=tk.X, padx=20)

        tk.Label(alerts_header_frame, text="⚠ Recent Alerts", font=("Arial", 11, "bold"),
                 bg=self.card_bg, fg="#f39c12").pack(anchor="w")

        # Scrollable alerts display
        alerts_container = tk.Frame(right_panel, bg=self.card_bg)
        alerts_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        self.alerts_display = tk.Text(alerts_container, height=15, width=35,
                                      font=("Arial", 9), bg=self.card_bg,
                                      fg=self.text_dark, wrap=tk.WORD,
                                      relief=tk.FLAT)
        self.alerts_display.pack(fill=tk.BOTH, expand=True)
        self.alerts_display.config(state=tk.DISABLED)

    def create_stat_card(self, parent, icon, number, label, color, clickable=False):
        card = tk.Frame(parent, bg=self.card_bg, width=360, height=120)
        card.pack(side=tk.LEFT, expand=True, fill=tk.BOTH, padx=5)
        card.pack_propagate(False)

        if clickable:
            card.config(cursor="hand2")
            add_hover_darkening(card, self.card_bg, factor=0.95)

        tk.Label(card, text=icon, font=("Arial", 20),
                 bg=self.card_bg, fg=color).pack(pady=(20, 5))

        number_label = tk.Label(card, text=number, font=("Arial", 32, "bold"),
                                bg=self.card_bg, fg=color)
        number_label.pack()

        tk.Label(card, text=label, font=("Arial", 12),
                 bg=self.card_bg, fg=self.text_dark).pack()

        return number_label

    def update_stats(self, total_cameras: int, active_cameras: int, total_alerts: int):
        self.camera_count_label.config(text=str(total_cameras))
        self.active_count_label.config(text=str(active_cameras))
        self.alerts_count_label.config(text=str(total_alerts))
        self.alerts_button_label.config(text=f"🔔 {total_alerts} Alerts")
        self.alerts_tab_label.config(text=f"Alerts Only ({total_alerts})")

    def update_camera_info(self, camera: PoliceCamera):
        self.camera_name_label.config(text=camera.name)
        self.camera_location_label.config(text=camera.location)
        self.camera_address_label.config(text=f"📍 {camera.address}")

        if camera.is_active:
            self.camera_status_label.config(text="● active", bg="#e6faf3", fg=self.green)
        else:
            self.camera_status_label.config(text="● inactive", bg="#f5f5f5", fg=self.text_light)

    def update_alerts_display(self, alerts):
        # Update the alerts panel
        self.alerts_display.config(state=tk.NORMAL)
        self.alerts_display.delete(1.0, tk.END)

        if not alerts:
            self.alerts_display.insert(tk.END, "No alerts at this time.\n")
        else:
            for alert in alerts:
                alert_text = f"[{alert.alert_type.upper()}] Camera {alert.camera_id}\n"
                alert_text += f"{alert.message}\n"
                alert_text += f"{alert.timestamp}\n"
                alert_text += "-" * 35 + "\n\n"
                self.alerts_display.insert(tk.END, alert_text)

        self.alerts_display.config(state=tk.DISABLED)

    def update_time(self, time_str: str):
        self.time_label.config(text=time_str)

    def bind_all_cameras_tab(self, callback: Callable):
        self.all_cameras_tab.bind("<Button-1>", lambda e: callback())

    def bind_alerts_tab(self, callback: Callable):
        self.alerts_tab_label.bind("<Button-1>", lambda e: callback())

    def bind_alerts_button(self, callback: Callable):
        self.alerts_button_label.bind("<Button-1>", lambda e: callback())

    def bind_camera_card_click(self, callback: Callable):
        # Make camera count card clickable
        parent = self.camera_count_label.master
        parent.bind("<Button-1>", lambda e: callback())

    def bind_active_card_click(self, callback: Callable):
        parent = self.active_count_label.master
        parent.bind("<Button-1>", lambda e: callback())

    def bind_alert_card_click(self, callback: Callable):
        parent = self.alerts_count_label.master
        parent.bind("<Button-1>", lambda e: callback())

    def refresh(self):
        user = getattr(self.controller.model, "current_user", None)

        if user is not None:
            text = f"Hello Dear {user.role.title()} {user.name}"
        else:
            text = "Hello Dear Guest"

        self.welcome_label.config(text=text)
