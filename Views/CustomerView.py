import tkinter as tk
import customtkinter as ctk
from Views.BaseView import BaseView

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

class CustomerView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Customer Loaded")

        self.sub_role_label.config(text="Discover")
        self.role_label.config(text="Bars")
        self.subtitle_label.config(text="Live traffic and air quality data to plan your perfect evening")

        self.clear_main()

        self.selected_district = "All"
        self.search_query = ""
        self.tab_buttons = {}

        self.build_side_bar()
        self.build_scroll_area()
        self.reload_bars()

    # -----------------------
    # Scroll area (left)
    # -----------------------
    def build_scroll_area(self):
        self.content_wrap = tk.Frame(self.main_container, bg="#f7fafc")
        self.content_wrap.pack(side="left", fill="both", expand=True, padx=(0, 20))

        self.build_filter_tabs()
        self.build_search_box()

        self.canvas = tk.Canvas(self.content_wrap, bg="#f7fafc", highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True)

        self.scroll_bar = tk.Scrollbar(self.content_wrap, orient="vertical", command=self.canvas.yview)
        self.scroll_bar.pack(side="right", fill="y")

        self.canvas.configure(yscrollcommand=self.scroll_bar.set)

        self.cards_container = tk.Frame(self.canvas, bg="#f7fafc")
        self.cards_window = self.canvas.create_window((0, 0), window=self.cards_container, anchor="nw")

        self.cards_container.bind("<Configure>", self._on_cards_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def build_filter_tabs(self):
        filter_frame = tk.Frame(self.content_wrap, bg="#f7fafc")
        filter_frame.pack(fill="x", pady=(0, 8))

        tk.Label(
            filter_frame,
            text="District:",
            fg="#718096",
            bg="#f7fafc",
            font=("Helvetica", 11)
        ).pack(side="left", padx=(0, 10))

        tabs_frame = tk.Frame(filter_frame, bg="#f7fafc")
        tabs_frame.pack(side="left")

        districts = ["All"] + [
            d for d in self.controller.get_all_districts()
            if d != "All Districts"
        ]

        for district in districts:
            is_active = district == self.selected_district
            btn = ctk.CTkButton(
                tabs_frame,
                text=district,
                fg_color="#4da6ff" if is_active else "#f0f4f8",
                text_color="white" if is_active else "#718096",
                hover_color="#3d96ef",
                corner_radius=20,
                height=32,
                width=100,
                border_width=1,
                border_color="#4da6ff" if is_active else "#cbd5e0",
                font=("Helvetica", 11),
                command=lambda d=district: self._on_tab_click(d)
            )
            btn.pack(side="left", padx=(0, 8))
            self.tab_buttons[district] = btn

    def build_search_box(self):
        search_frame = tk.Frame(self.content_wrap, bg="#f7fafc")
        search_frame.pack(fill="x", pady=(0, 6))

        self.search_var = tk.StringVar()
        self.search_var.trace("w", self._on_search_change)

        self.search_entry = ctk.CTkEntry(
            search_frame,
            textvariable=self.search_var,
            placeholder_text="🔍  Search bars by name...",
            fg_color="white",
            border_color="#cbd5e0",
            border_width=1,
            corner_radius=10,
            height=38,
            font=("Helvetica", 12),
            text_color="#2d3748",
            placeholder_text_color="#a0aec0",
        )
        self.search_entry.pack(fill="x")

        self.count_label = tk.Label(
            self.content_wrap,
            text="",
            fg="#718096",
            bg="#f7fafc",
            font=("Helvetica", 10)
        )
        self.count_label.pack(anchor="w", pady=(4, 6))

    def _on_search_change(self, *args):
        self.search_query = self.search_var.get().lower().strip()
        self.reload_bars()

    def _on_tab_click(self, district: str):
        self.selected_district = district

        for d, btn in self.tab_buttons.items():
            if d == district:
                btn.configure(
                    fg_color="#4da6ff",
                    text_color="white",
                    border_color="#4da6ff"
                )
            else:
                btn.configure(
                    fg_color="#f0f4f8",
                    text_color="#718096",
                    border_color="#cbd5e0"
                )

        self.reload_bars()

    def _on_cards_configure(self, _event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self.canvas.itemconfig(self.cards_window, width=event.width)

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    # -----------------------
    # Sidebar (right)
    # -----------------------
    def build_side_bar(self):
        self.info_box = tk.Frame(
            self.main_container,
            bg="white",
            width=300,
            relief="solid",
            borderwidth=1
        )
        self.info_box.pack(side="right", fill="y")

        tk.Label(
            self.info_box,
            text="Understanding the Data",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(anchor="w", padx=20, pady=(25, 20))

        # Traffic Flow
        item_1 = tk.Frame(self.info_box, bg="white")
        item_1.pack(fill="x", padx=20, pady=(0, 20))
        tk.Label(item_1, text="👥", bg="white", font=("Helvetica", 16)).pack(side="left", padx=(0, 10))
        tf1 = tk.Frame(item_1, bg="white")
        tf1.pack(side="left")
        tk.Label(tf1, text="Traffic Flow", fg="#2d3748", bg="white",
                 font=("Helvetica", 11, "bold")).pack(anchor="w")
        tk.Label(tf1, text="Distance proxy from sensors indicates\ncrowd density",
                 fg="#a0aec0", bg="white", justify="left",
                 font=("Helvetica", 10)).pack(anchor="w")

        # Air Quality
        item_2 = tk.Frame(self.info_box, bg="white")
        item_2.pack(fill="x", padx=20, pady=(0, 20))
        tk.Label(item_2, text="🌿", bg="white", font=("Helvetica", 16)).pack(side="left", padx=(0, 10))
        tf2 = tk.Frame(item_2, bg="white")
        tf2.pack(side="left")
        tk.Label(tf2, text="Air Quality Index", fg="#2d3748", bg="white",
                 font=("Helvetica", 11, "bold")).pack(anchor="w")
        tk.Label(tf2, text="0-50 Good, 51-100 Moderate, 100+ Poor",
                 fg="#a0aec0", bg="white", justify="left",
                 font=("Helvetica", 10)).pack(anchor="w")

        # Request Button
        # Request bar section
        tk.Frame(self.info_box, bg="#e2e8f0", height=1).pack(fill="x", padx=20, pady=(10, 20))

        tk.Label(
            self.info_box,
            text="Want to open your own bar?",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 12, "bold")
        ).pack(anchor="w", padx=20, pady=(0, 8))

        tk.Label(
            self.info_box,
            text="Submit a request for city council review.",
            fg="#718096",
            bg="white",
            justify="left",
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=20, pady=(0, 12))

        ctk.CTkButton(
            self.info_box,
            text="Request to Open a Bar",
            fg_color="#4da6ff",
            hover_color="#3d96ef",
            text_color="white",
            corner_radius=10,
            height=40,
            font=("Helvetica", 12, "bold"),
            command=self.open_bar_request_form
        ).pack(fill="x", padx=20, pady=(0, 20))

    # -----------------------
    # Bar card
    # -----------------------
    def build_bar_card(self, bar_data, command):
        district = bar_data.get("district", "")
        sensor = self.controller.get_sensor_data_by_district(district)
        crowd = sensor.get("crowd_density", 50)
        air = sensor.get("air_quality", 50)

        # Status badge logic
        try:
            crowd_int = int(crowd)
            is_busy = crowd_int >= 50
        except (ValueError, TypeError):
            is_busy = False

        # Outer card
        card = ctk.CTkFrame(
            self.cards_container,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0"
        )
        card.pack(fill="x", pady=(0, 12))

        # Header row — name + status badge
        header = tk.Frame(card, bg="white")
        header.pack(fill="x", padx=20, pady=(16, 3))

        tk.Label(
            header,
            text=bar_data["name"],
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(side="left")

        badge_text = "📈 Busy" if is_busy else "🍃 Quiet"
        badge_fg = "#c53030" if is_busy else "#276749"
        badge_bg = "#fed7d7" if is_busy else "#c6f6d5"

        tk.Label(
            header,
            text=badge_text,
            fg=badge_fg,
            bg=badge_bg,
            font=("Helvetica", 10),
            padx=8, pady=3
        ).pack(side="right")

        # Address + district
        tk.Label(
            card,
            text=f"{bar_data['address']} · {district}",
            fg="#a0aec0",
            bg="white",
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=20, pady=(0, 12))

        # Traffic Flow section
        tf_frame = tk.Frame(card, bg="white")
        tf_frame.pack(fill="x", padx=20, pady=(0, 4))

        tf_header = tk.Frame(tf_frame, bg="white")
        tf_header.pack(fill="x")
        tk.Label(tf_header, text="👥 Traffic Flow", fg="#2d3748", bg="white",
                 font=("Helvetica", 11, "bold")).pack(side="left")

        try:
            crowd_int = int(crowd)
            avg_distance = round(10 - (crowd_int / 100) * 9, 1)
            tf_value = f"{avg_distance}m avg"
            crowd_desc = "Popular time" if crowd_int >= 50 else "Relaxed atmosphere"
            crowd_pct = min(crowd_int, 100) / 100
        except (ValueError, TypeError):
            tf_value = "N/A"
            crowd_desc = ""
            crowd_pct = 0

        tk.Label(tf_header, text=tf_value, fg="#a0aec0", bg="white",
                 font=("Helvetica", 10)).pack(side="right")

        # Traffic progress bar
        tf_bar_bg = tk.Frame(card, bg="#e2e8f0", height=6)
        tf_bar_bg.pack(fill="x", padx=20, pady=(4, 2))
        tf_bar_bg.pack_propagate(False)
        tf_bar_fill = tk.Frame(tf_bar_bg, bg="#4da6ff", height=6)
        tf_bar_fill.place(relwidth=crowd_pct, relheight=1)

        tk.Label(card, text=crowd_desc, fg="#a0aec0", bg="white",
                 font=("Helvetica", 10)).pack(anchor="w", padx=20, pady=(0, 10))

        # Air Quality section
        aq_frame = tk.Frame(card, bg="white")
        aq_frame.pack(fill="x", padx=20, pady=(0, 4))

        aq_header = tk.Frame(aq_frame, bg="white")
        aq_header.pack(fill="x")
        tk.Label(aq_header, text="🌿 Air Quality", fg="#2d3748", bg="white",
                 font=("Helvetica", 11, "bold")).pack(side="left")

        try:
            air_int = int(air)
            if air_int <= 50:
                air_color = "#38a169"
                air_label = f"Good ({air_int} AQI)"
                air_desc = "Fresh and pleasant"
            elif air_int <= 100:
                air_color = "#d69e2e"
                air_label = f"Moderate ({air_int} AQI)"
                air_desc = "Acceptable air quality"
            else:
                air_color = "#e53e3e"
                air_label = f"Poor ({air_int} AQI)"
                air_desc = "Poor air quality"
            air_pct = min(air_int, 200) / 200
        except (ValueError, TypeError):
            air_color = "#a0aec0"
            air_label = "N/A"
            air_desc = ""
            air_pct = 0

        tk.Label(aq_header, text=air_label, fg="#a0aec0", bg="white",
                 font=("Helvetica", 10)).pack(side="right")

        # Air quality progress bar
        aq_bar_bg = tk.Frame(card, bg="#e2e8f0", height=6)
        aq_bar_bg.pack(fill="x", padx=20, pady=(4, 2))
        aq_bar_bg.pack_propagate(False)
        aq_bar_fill = tk.Frame(aq_bar_bg, bg=air_color, height=6)
        aq_bar_fill.place(relwidth=air_pct, relheight=1)

        tk.Label(card, text=air_desc, fg="#a0aec0", bg="white",
                 font=("Helvetica", 10)).pack(anchor="w", padx=20, pady=(0, 10))

        # Divider
        tk.Frame(card, bg="#e2e8f0", height=1).pack(fill="x", padx=20, pady=(0, 12))

        # View Details button — only ONE
        ctk.CTkButton(
            card,
            text="View Details",
            fg_color="#4da6ff",
            hover_color="#3d96ef",
            text_color="white",
            corner_radius=8,
            height=38,
            font=("Helvetica", 12),
            command=command
        ).pack(fill="x", padx=20, pady=(0, 16))

    # -----------------------
    # Data loading
    # -----------------------
    def reload_bars(self):
        for w in self.cards_container.winfo_children():
            w.destroy()

        if self.selected_district == "All":
            bars = self.controller.load_bars_from_json()
        else:
            bars = self.controller.load_bars_by_district(self.selected_district)

        if self.search_query:
            bars = [
                b for b in bars
                if self.search_query in b.get("name", "").lower()
            ]

        count = len(bars)
        self.count_label.config(
            text=f"Showing {count} bar{'s' if count != 1 else ''}"
        )

        if not bars:
            tk.Label(
                self.cards_container,
                text="No bars found matching your search.",
                fg="#718096",
                bg="#f7fafc",
                font=("Helvetica", 11)
            ).pack(anchor="w", pady=(20, 0))
            return

        for b in bars:
            self.build_bar_card(b, command=lambda bar=b: self.open_detailed_window(bar))

    def open_detailed_window(self, bar):
        print(f"Open details for: {bar.get('name')} ({bar.get('id')})")

    def open_bar_request_form(self):
        self.request_window = ctk.CTkToplevel(self.winfo_toplevel())
        self.request_window.title("Request to Open a Bar")
        self.request_window.geometry("420x520")
        self.request_window.transient(self)
        self.request_window.grab_set()

        ctk.CTkLabel(
            self.request_window,
            text="Open a Bar Request",
            font=("Helvetica", 20, "bold")
        ).pack(pady=(20, 10))

        ctk.CTkLabel(
            self.request_window,
            text="Submit your request for city council review",
            font=("Helvetica", 11),
            text_color="#718096"
        ).pack(pady=(0, 20))

        self.req_bar_name = ctk.CTkEntry(
            self.request_window,
            placeholder_text="Bar Name",
            width=320
        )
        self.req_bar_name.pack(pady=10)

        self.req_bar_address = ctk.CTkEntry(
            self.request_window,
            placeholder_text="Bar Address",
            width=320
        )
        self.req_bar_address.pack(pady=10)

        self.req_license_type = ctk.CTkComboBox(
            self.request_window,
            values=["Alcohol", "Music", "Outdoor Seating", "Late Night", "VIP Service"],
            width=320
        )
        self.req_license_type.pack(pady=10)
        self.req_license_type.set("Alcohol")

        district_names = [
            d for d in self.controller.get_all_districts()
            if d != "All Districts" and d != "All"
        ]

        self.req_district = ctk.CTkComboBox(
            self.request_window,
            values=district_names if district_names else ["Central"],
            width=320
        )
        self.req_district.pack(pady=10)

        if district_names:
            self.req_district.set(district_names[0])
        else:
            self.req_district.set("Central")

        ctk.CTkButton(
            self.request_window,
            text="Submit Request",
            fg_color="#4da6ff",
            hover_color="#3d96ef",
            height=40,
            width=320,
            command=self.submit_bar_request
        ).pack(pady=(25, 10))

        self.request_status_label = ctk.CTkLabel(
            self.request_window,
            text="",
            font=("Helvetica", 11)
        )
        self.request_status_label.pack(pady=(5, 10))


    def submit_bar_request(self):
        data = {
            "bar_name": self.req_bar_name.get().strip(),
            "bar_address": self.req_bar_address.get().strip(),
            "license_type": self.req_license_type.get().strip(),
            "district": self.req_district.get().strip()
        }

        success, message = self.controller.submit_bar_request(data)

        if success:
            popup = ctk.CTkLabel(
                self.request_window,
                text=message,
                text_color="green",
                font=("Helvetica", 11)
            )
            popup.pack(pady=(5, 10))
            self.request_window.after(1200, self.request_window.destroy)
        else:
            popup = ctk.CTkLabel(
                self.request_window,
                text=message,
                text_color="red",
                font=("Helvetica", 11)
            )
            popup.pack(pady=(5, 10))