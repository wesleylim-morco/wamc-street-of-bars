import tkinter as tk
import customtkinter as ctk
from Views.BaseView import BaseView


OCCUPANCY_STATUS = {
    "empty": (10, "Quiet", "#276749", "#c6f6d5", "#38a169"),
    "quiet": (20, "Quiet", "#276749", "#c6f6d5", "#38a169"),
    "low": (30, "Low", "#276749", "#c6f6d5", "#38a169"),
    "moderate": (55, "Moderate", "#92400e", "#fef3c7", "#d69e2e"),
    "medium": (55, "Moderate", "#92400e", "#fef3c7", "#d69e2e"),
    "busy": (75, "Busy", "#742a2a", "#fed7d7", "#e53e3e"),
    "high": (85, "Busy", "#742a2a", "#fed7d7", "#e53e3e"),
    "full": (100, "Full", "#742a2a", "#fed7d7", "#e53e3e"),
}


class CustomerView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Customer Loaded")

        self.sub_role_label.config(text="Discover")
        self.role_label.config(text="Bars")
        self.subtitle_label.config(text="Live traffic and air quality data to plan your perfect evening")

        self.selected_district = "All"
        self.search_text = ""
        self.district_buttons = {}

        self.clear_main()
        self.build_sidebar()
        self.build_main_area()
        self.reload_bars()

    def on_show(self):
        super().on_show()
        self._bind_mousewheel()
        if hasattr(self, "cards_frame") and self.cards_frame.winfo_exists():
            self.reload_bars()

    def on_hide(self):
        self._unbind_mousewheel()

    def build_main_area(self):
        self.content_frame = tk.Frame(self.main_container, bg="#f0f4f8")
        self.content_frame.pack(side="left", fill="both", expand=True, padx=(0, 20))

        self.build_filters()
        self.build_search()
        self.build_bar_list()

    def build_filters(self):
        filters = tk.Frame(self.content_frame, bg="#f0f4f8")
        filters.pack(fill="x", pady=(0, 10))

        tk.Label(
            filters,
            text="District:",
            fg="#718096",
            bg="#f0f4f8",
            font=("Helvetica", 11)
        ).pack(side="left", padx=(0, 10))

        chip_wrap = tk.Frame(filters, bg="#f0f4f8")
        chip_wrap.pack(side="left", fill="x", expand=True)

        chip_scroll = tk.Scrollbar(chip_wrap, orient="horizontal")
        chip_scroll.pack(side="bottom", fill="x")

        self.district_canvas = tk.Canvas(
            chip_wrap,
            bg="#f0f4f8",
            highlightthickness=0,
            height=38,
            xscrollcommand=chip_scroll.set,
        )
        self.district_canvas.pack(side="left", fill="x", expand=True)
        chip_scroll.configure(command=self.district_canvas.xview)

        self.district_chip_frame = tk.Frame(self.district_canvas, bg="#f0f4f8")
        self.district_chip_window = self.district_canvas.create_window(
            (0, 0),
            window=self.district_chip_frame,
            anchor="nw",
        )
        self.district_chip_frame.bind(
            "<Configure>",
            lambda e: self.district_canvas.configure(
                scrollregion=self.district_canvas.bbox("all")
            ),
        )

        for district in ["All"] + self.controller.get_all_districts():
            button = ctk.CTkButton(
                self.district_chip_frame,
                text=district,
                width=100,
                height=32,
                corner_radius=18,
                font=("Helvetica", 11),
                command=lambda value=district: self.select_district(value)
            )
            button.pack(side="left", padx=(0, 8))
            self.district_buttons[district] = button

        self.update_district_buttons()

    def build_search(self):
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", self.search_changed)

        ctk.CTkEntry(
            self.content_frame,
            textvariable=self.search_var,
            placeholder_text="Search bars by name...",
            fg_color="white",
            border_color="#cbd5e0",
            corner_radius=10,
            height=38,
            font=("Helvetica", 12)
        ).pack(fill="x", pady=(0, 6))

        self.count_label = tk.Label(
            self.content_frame,
            text="",
            fg="#718096",
            bg="#f0f4f8",
            font=("Helvetica", 10)
        )
        self.count_label.pack(anchor="w", pady=(0, 8))

    def build_bar_list(self):
        self.canvas = tk.Canvas(self.content_frame, bg="#f0f4f8", highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True)

        scrollbar = tk.Scrollbar(self.content_frame, orient="vertical", command=self.canvas.yview)
        scrollbar.pack(side="right", fill="y")
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.cards_frame = tk.Frame(self.canvas, bg="#f0f4f8")
        self.cards_window = self.canvas.create_window((0, 0), window=self.cards_frame, anchor="nw")

        self.cards_frame.bind("<Configure>", self.update_scroll_area)
        self.canvas.bind("<Configure>", self.resize_cards)

    def build_sidebar(self):
        info_box = tk.Frame(
            self.main_container,
            bg="white",
            width=300,
            relief="solid",
            borderwidth=1
        )
        info_box.pack(side="right", fill="y")
        info_box.pack_propagate(False)

        tk.Label(
            info_box,
            text="Understanding the Data",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(anchor="w", padx=20, pady=(25, 20))

        self.sidebar_item(
            info_box,
            "👥",
            "Traffic Flow",
            "Distance proxy from sensors indicates\ncrowd density"
        )
        self.sidebar_item(
            info_box,
            "🌿",
            "Air Quality Index",
            "0-50 Good, 51-100 Moderate, 100+ Poor"
        )

        tk.Frame(info_box, bg="#e2e8f0", height=1).pack(fill="x", padx=20, pady=(10, 15))

    def sidebar_item(self, parent, icon, title, text):
        item = tk.Frame(parent, bg="white")
        item.pack(fill="x", padx=20, pady=(0, 20))

        tk.Label(item, text=icon, bg="white", font=("Helvetica", 16)).pack(side="left", padx=(0, 10))

        content = tk.Frame(item, bg="white")
        content.pack(side="left")

        tk.Label(
            content,
            text=title,
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 11, "bold")
        ).pack(anchor="w")

        tk.Label(
            content,
            text=text,
            fg="#a0aec0",
            bg="white",
            justify="left",
            font=("Helvetica", 10)
        ).pack(anchor="w")

    def select_district(self, district):
        self.selected_district = district
        self.update_district_buttons()
        self.reload_bars()

    def update_district_buttons(self):
        for district, button in self.district_buttons.items():
            active = district == self.selected_district
            button.configure(
                fg_color="#4da6ff" if active else "#f0f4f8",
                text_color="white" if active else "#718096",
                border_color="#4da6ff" if active else "#cbd5e0",
                border_width=1,
                hover_color="#3d96ef"
            )

    def search_changed(self, *_args):
        self.search_text = self.search_var.get().strip().lower()
        self.reload_bars()

    def update_scroll_area(self, _event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def resize_cards(self, event):
        self.canvas.itemconfig(self.cards_window, width=event.width)

    def scroll_cards(self, event):
        if not hasattr(self, "canvas") or not self.canvas.winfo_exists():
            return
        if getattr(event, "num", None) == 4:
            delta = -1
        elif getattr(event, "num", None) == 5:
            delta = 1
        else:
            delta = int(-1 * (event.delta / 120))
        self.canvas.yview_scroll(delta, "units")

    def _bind_mousewheel(self):
        self.bind_all("<MouseWheel>", self.scroll_cards)
        self.bind_all("<Button-4>", self.scroll_cards)
        self.bind_all("<Button-5>", self.scroll_cards)

    def _unbind_mousewheel(self):
        self.unbind_all("<MouseWheel>")
        self.unbind_all("<Button-4>")
        self.unbind_all("<Button-5>")

    def reload_bars(self):
        for widget in self.cards_frame.winfo_children():
            widget.destroy()

        bars = self.get_visible_bars()
        self.count_label.config(text=f"Showing {len(bars)} bar{'s' if len(bars) != 1 else ''}")

        if not bars:
            tk.Label(
                self.cards_frame,
                text="No bars found.",
                fg="#718096",
                bg="#f0f4f8",
                font=("Helvetica", 11)
            ).pack(anchor="w", pady=(20, 0))
            return

        for bar in bars:
            self.build_bar_card(bar)

    def get_visible_bars(self):
        if self.selected_district == "All":
            bars = self.controller.load_bars_from_json()
        else:
            bars = self.controller.load_bars_by_district(self.selected_district)

        if not self.search_text:
            return bars

        return [
            bar for bar in bars
            if self.search_text in bar.get("name", "").lower()
        ]

    def build_bar_card(self, bar):
        name = bar.get("name", "Unknown Bar")
        address = bar.get("address", "No address available")
        district = bar.get("district", "")
        sensor = self.controller.get_sensor_data_for_bar(bar.get("id"), district)
        details = self.get_popup_details(bar, sensor)

        card = tk.Frame(
            self.cards_frame,
            bg="white",
            relief="solid",
            borderwidth=1
        )
        card.pack(fill="x", pady=(0, 12))

        header = tk.Frame(card, bg="white")
        header.pack(fill="x", padx=20, pady=(16, 6))

        tk.Label(
            header,
            text=name,
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(side="left")

        if district:
            tk.Label(
                header,
                text=f"📍 {district}",
                fg="#718096",
                bg="white",
                font=("Helvetica", 9)
            ).pack(side="right")

        tk.Label(
            card,
            text=address,
            fg="#a0aec0",
            bg="white",
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=20, pady=(0, 12))

        self.build_card_metric(
            card,
            title="👥 Traffic Flow",
            value=f"{details['people_text']}/{details['capacity']} people",
            color=details["crowd_color"],
            percent=details["crowd_pct"] / 100,
            description="Popular time" if details["crowd_pct"] >= 60 else "Relaxed atmosphere"
        )

        air_value, air_detail, _, air_percent, air_color = details["air"]
        air_description = {
            "Good": "Fresh and pleasant",
            "Moderate": "Acceptable air quality",
            "Poor": "Poor air quality",
        }.get(air_detail, "")

        self.build_card_metric(
            card,
            title="🌿 Air Quality",
            value=f"{air_detail} ({air_value} AQI)" if air_detail != "N/A" else "N/A",
            color=air_color,
            percent=air_percent,
            description=air_description
        )

        tk.Frame(card, bg="#e2e8f0", height=1).pack(fill="x", padx=20, pady=(0, 12))

        ctk.CTkButton(
            card,
            text="View Details",
            fg_color="#4da6ff",
            hover_color="#3d96ef",
            text_color="white",
            corner_radius=8,
            height=38,
            font=("Helvetica", 12),
            command=lambda selected=bar: self.open_details(selected)
        ).pack(fill="x", padx=20, pady=(0, 16))

    def build_card_metric(self, parent, title, value, color, percent, description):
        header = tk.Frame(parent, bg="white")
        header.pack(fill="x", padx=20)

        tk.Label(
            header,
            text=title,
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 11, "bold")
        ).pack(side="left")

        tk.Label(
            header,
            text=value,
            fg="#a0aec0",
            bg="white",
            font=("Helvetica", 10)
        ).pack(side="right")

        bar_bg = tk.Frame(parent, bg="#e2e8f0", height=6)
        bar_bg.pack(fill="x", padx=20, pady=(4, 2))
        bar_bg.pack_propagate(False)

        tk.Frame(bar_bg, bg=color, height=6).place(
            relwidth=max(0, min(percent, 1)),
            relheight=1
        )

        if description:
            tk.Label(
                parent,
                text=description,
                fg="#a0aec0",
                bg="white",
                font=("Helvetica", 10)
            ).pack(anchor="w", padx=20, pady=(0, 10))

    def open_details(self, bar):
        sensor = self.controller.get_sensor_data_for_bar(
            bar.get("id"),
            bar.get("district", "")
        )
        self.open_detail_popup(bar, sensor)

    def open_detail_popup(self, bar, sensor):
        popup = self.make_popup(bar.get("name", "Bar Details"))
        details = self.get_popup_details(bar, sensor)

        header = ctk.CTkFrame(popup, fg_color="white", corner_radius=0)
        header.pack(fill="x", padx=20, pady=(18, 0))

        ctk.CTkLabel(
            header,
            text=bar.get("name", "Unknown Bar"),
            text_color="#2d3748",
            fg_color="white",
            font=("Helvetica", 14, "bold")
        ).pack(side="left")

        ctk.CTkButton(
            header,
            text="x",
            width=32,
            height=32,
            fg_color="white",
            hover_color="#f0f4f8",
            text_color="#718096",
            font=("Helvetica", 12),
            corner_radius=6,
            border_width=0,
            command=popup.destroy
        ).pack(side="right")

        ctk.CTkLabel(
            popup,
            text=f"{bar.get('address', '')} - {bar.get('district', '')}",
            text_color="#a0aec0",
            fg_color="white",
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=20, pady=(2, 10))

        self.build_status_strip(popup, details)
        self.build_sensor_tiles(popup, details)
        self.build_info_rows(popup, bar, details["capacity"])
        self.build_popup_footer(popup)

    def make_popup(self, title):
        popup = ctk.CTkToplevel(self.winfo_toplevel())
        popup.title(title)
        popup.geometry("540x500")
        popup.configure(fg_color="white")
        popup.resizable(False, False)
        popup.transient(self.winfo_toplevel())
        popup.grab_set()
        popup.focus()
        return popup

    def get_popup_details(self, bar, sensor):
        capacity = self.first_value(sensor, "capacity", default=bar.get("capacity", 1)) or 1
        people_count = self.first_value(sensor, "people_count", "current_count", "visitor_count")
        crowd_density = self.first_value(sensor, "crowd_density")
        occupancy = self.first_value(sensor, "occupancy", "crowd", default="empty")
        aqi = self.first_value(sensor, "aqi_value", "air_quality", "aqi", "air", default=0)
        lux = self.first_value(sensor, "lux_value", "light_level", "lighting", "light", default=1000)

        crowd_pct = self.occupancy_percent(occupancy, people_count, capacity, crowd_density)
        occupancy_status = self.occupancy_status(occupancy, crowd_pct)
        _, badge_text, badge_fg, badge_bg, crowd_color = OCCUPANCY_STATUS.get(
            occupancy_status,
            OCCUPANCY_STATUS["empty"]
        )

        return {
            "capacity": capacity,
            "people_text": people_count if people_count is not None else "N/A",
            "crowd_pct": crowd_pct,
            "badge_text": badge_text,
            "badge_fg": badge_fg,
            "badge_bg": badge_bg,
            "crowd_color": crowd_color,
            "air": self.air_details(aqi),
            "light": self.light_details(lux),
        }

    def build_status_strip(self, parent, details):
        status_strip = ctk.CTkFrame(parent, fg_color="#f8fafc", corner_radius=8)
        status_strip.pack(fill="x", padx=20, pady=(0, 14))

        ctk.CTkLabel(
            status_strip,
            text=details["badge_text"],
            text_color=details["badge_fg"],
            fg_color=details["badge_bg"],
            font=("Helvetica", 10),
            corner_radius=6
        ).pack(side="left", padx=(8, 0), pady=6)

        ctk.CTkLabel(
            status_strip,
            text=f"  {details['capacity']} guest capacity - {details['people_text']} people now",
            text_color="#718096",
            fg_color="#f8fafc",
            font=("Helvetica", 10)
        ).pack(side="left", padx=(8, 0))

    def build_sensor_tiles(self, parent, details):
        tiles = ctk.CTkFrame(parent, fg_color="#e2e8f0", corner_radius=0)
        tiles.pack(fill="x", padx=20, pady=(0, 14))

        for column in range(3):
            tiles.columnconfigure(column, weight=1)

        air_value, air_detail, air_detail_color, air_bar_pct, air_bar_color = details["air"]
        light_value, light_detail, light_bar_pct = details["light"]

        self.sensor_tile(
            tiles, 0, "👥", "Occupancy", f"{details['crowd_pct']}%",
            details["badge_text"], details["badge_fg"],
            details["crowd_pct"] / 100, details["crowd_color"]
        )
        self.sensor_tile(
            tiles, 1, "🌿", "Air quality", f"{air_value} AQI",
            air_detail, air_detail_color, air_bar_pct, air_bar_color
        )
        self.sensor_tile(
            tiles, 2, "💡", "Ambient light", f"{light_value} lx",
            light_detail, "#718096", light_bar_pct, "#378ADD"
        )

    def sensor_tile(self, parent, column, icon, label, value, detail, detail_color, bar_pct, bar_color):
        tile = ctk.CTkFrame(parent, fg_color="white", corner_radius=0)
        tile.grid(row=0, column=column, sticky="nsew", padx=(0 if column == 0 else 1, 0))

        self.ctk_label(tile, icon, "#2d3748", 18).pack(anchor="w", padx=12, pady=(12, 2))
        self.ctk_label(tile, label, "#718096", 10).pack(anchor="w", padx=12)
        self.ctk_label(tile, value, "#2d3748", 13, bold=True).pack(anchor="w", padx=12, pady=(2, 0))
        self.ctk_label(tile, detail, detail_color, 10).pack(anchor="w", padx=12, pady=(0, 8))

        progress = ctk.CTkProgressBar(
            tile,
            height=6,
            corner_radius=0,
            fg_color="#e2e8f0",
            progress_color=bar_color
        )
        progress.pack(fill="x", padx=12, pady=(0, 12))
        progress.set(max(0, min(bar_pct, 1)))

    def build_info_rows(self, parent, bar, capacity):
        info = ctk.CTkFrame(parent, fg_color="white", corner_radius=0)
        info.pack(fill="x", padx=20)

        rows = [
            ("District", bar.get("district", "-")),
            ("Address", bar.get("address", "-")),
            ("Capacity", f"{capacity} guests"),
        ]

        for index, (label, value) in enumerate(rows):
            if index:
                ctk.CTkFrame(info, fg_color="#e2e8f0", height=1, corner_radius=0).pack(fill="x")

            row = ctk.CTkFrame(info, fg_color="white", corner_radius=0)
            row.pack(fill="x", pady=5)
            self.ctk_label(row, label, "#a0aec0", 10).pack(side="left")
            self.ctk_label(row, value, "#2d3748", 10, bold=True).pack(side="right")

    def build_popup_footer(self, parent):
        ctk.CTkFrame(parent, fg_color="#e2e8f0", height=1, corner_radius=0).pack(
            fill="x",
            padx=20,
            pady=(14, 0)
        )

        footer = ctk.CTkFrame(parent, fg_color="white", corner_radius=0)
        footer.pack(fill="x", padx=20, pady=(8, 16))

        dot = tk.Canvas(footer, width=8, height=8, bg="white", highlightthickness=0)
        dot.pack(side="left", padx=(0, 6))
        dot.create_oval(1, 1, 7, 7, fill="#48bb78", outline="")

        self.ctk_label(footer, "Live sensor data", "#718096", 10).pack(side="left")
        self.ctk_label(footer, "Updated just now", "#a0aec0", 9).pack(side="right")

    def ctk_label(self, parent, text, color, size, bold=False):
        font = ("Helvetica", size, "bold") if bold else ("Helvetica", size)
        return ctk.CTkLabel(parent, text=text, text_color=color, fg_color="white", font=font)

    def first_value(self, data, *keys, default=None):
        if not data:
            return default

        for key in keys:
            value = data.get(key)
            if value not in (None, ""):
                return value

        return default

    def number(self, value):
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    def occupancy_percent(self, occupancy, people_count, capacity, crowd_density=None):
        people = self.number(people_count)
        capacity_number = self.number(capacity)

        if people is not None and capacity_number:
            return int(min((people / capacity_number) * 100, 100))

        crowd = self.number(crowd_density)
        if crowd is not None:
            return int(min(crowd, 100))

        occupancy_key = str(occupancy).strip().lower()
        return OCCUPANCY_STATUS.get(occupancy_key, OCCUPANCY_STATUS["empty"])[0]

    def occupancy_status(self, occupancy, crowd_pct):
        if self.number(occupancy) is None:
            return str(occupancy).strip().lower()

        if crowd_pct >= 90:
            return "full"
        if crowd_pct >= 70:
            return "busy"
        if crowd_pct >= 45:
            return "moderate"
        if crowd_pct >= 20:
            return "low"

        return "quiet"

    def air_details(self, value):
        air = self.number(value)

        if air is None:
            return 0, "N/A", "#718096", 0, "#a0aec0"

        air = int(air)
        progress = min(air, 200) / 200

        if air <= 50:
            return air, "Good", "#27500A", progress, "#38a169"
        if air <= 100:
            return air, "Moderate", "#92400e", progress, "#d69e2e"

        return air, "Poor", "#791F1F", progress, "#e53e3e"

    def light_details(self, value):
        light = self.number(value)

        if light is None:
            return 0, "N/A", 0

        light = int(light)
        progress = min(light, 1000) / 1000

        if light < 30:
            return light, "Very dim", progress
        if light < 300:
            return light, "Dim lighting", progress

        return light, "Bright", progress
