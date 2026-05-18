import tkinter as tk
import customtkinter as ctk
from Views.BaseView import BaseView
from Views.RequestsView import RequestsView

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

OCCUPANCY_BADGE = {
    "empty":    ("Empty",    "#276749", "#c6f6d5"),
    "quiet":    ("Quiet",    "#276749", "#c6f6d5"),
    "moderate": ("Moderate", "#92400e", "#fef3c7"),
    "busy":     ("Busy",     "#c53030", "#fed7d7"),
    "packed":   ("Packed",   "#c53030", "#fed7d7"),
}

OCCUPANCY_COLOR = {
    "empty":    "#10b981",
    "quiet":    "#34d399",
    "moderate": "#fbbf24",
    "busy":     "#fb923c",
    "packed":   "#ef4444",
}

OCCUPANCY_PCT = {
    "empty":    10,
    "quiet":    30,
    "moderate": 55,
    "busy":     75,
    "packed":   95,
}


class CustomerView(BaseView):
    

    def _t(self, key: str, default: str = "") -> str:
        try:
            return self.controller.t("customer", key, default=default)
        except Exception:
            return default

    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Customer Loaded")

        self.sub_role_label.config(text=self._t("sub_role", default="Discover"))
        self.role_label.config(text=self._t("role", default="Bars"))
        self.subtitle_label.config(text=self._t("subtitle", default="Live traffic and air quality data to plan your perfect evening"))

        # customers have no messaging
        self.hide_inbox_button()

        self.clear_main()

        self.selected_district = "All"
        self.search_query = ""
        self.tab_buttons = {}

        # two columns — main content + sidebar
        self.content_area.grid_columnconfigure(0, weight=1)
        self.content_area.grid_columnconfigure(1, weight=0)
        self.main_container.grid(row=0, column=0, sticky="nsew")

        self.build_side_bar()
        self.build_scroll_area()
        self.reload_bars()

    def set_language(self, lang: str) -> None:
        try:
            self.update_language_buttons()
            self.welcome_text.config(text=self.controller.get_current_user())
            self.map_button.configure(
                text=self.controller.t("common", "crowdedness_map", default="Crowdedness Map")
            )
            self.logout_button.configure(
                text=self.controller.t("common", "logout", default="Logout")
            )
            self.sub_role_label.config(text=self._t("sub_role", default="Discover"))
            self.role_label.config(text=self._t("role", default="Bars"))
            self.subtitle_label.config(
                text=self._t(
                    "subtitle",
                    default="Live traffic and air quality data to plan your perfect evening"
                )
            )
            self._rebuild_customer_content()
        except Exception:
            pass

    def _rebuild_customer_content(self):
        search_text = ""
        if hasattr(self, "search_var"):
            search_text = self.search_var.get()

        self._unbind_scroll()

        if hasattr(self, "content_wrap") and self.content_wrap.winfo_exists():
            self.content_wrap.destroy()
        if hasattr(self, "info_box") and self.info_box.winfo_exists():
            self.info_box.destroy()

        self.tab_buttons = {}
        self.build_side_bar()
        self.build_scroll_area()

        if search_text:
            self.search_var.set(search_text)
        else:
            self.reload_bars()
        self._bind_scroll()



    # ─────────────────────────────────────────────
    # Scroll area (left)
    # ─────────────────────────────────────────────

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

    def build_filter_tabs(self):
        filter_frame = tk.Frame(self.content_wrap, bg="#f7fafc")
        filter_frame.pack(fill="x", pady=(0, 8))

        tk.Label(
            filter_frame,
            text=self._t("district_label", default="District:"),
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
            district_text = self._t("all_label", default="All") if district == "All" else district
            btn = ctk.CTkButton(
                tabs_frame,
                text=district_text,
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
        self.search_entry.configure(
            placeholder_text=self._t("search_placeholder", default="Search bars by name...")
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
                btn.configure(fg_color="#4da6ff", text_color="white", border_color="#4da6ff")
            else:
                btn.configure(fg_color="#f0f4f8", text_color="#718096", border_color="#cbd5e0")
        self.reload_bars()

    def _on_cards_configure(self, _event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self.canvas.itemconfig(self.cards_window, width=event.width)

    def _on_mousewheel(self, event):
        try:
            if self.canvas and self.canvas.winfo_exists():
                self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        except Exception:
            pass

    def _bind_scroll(self):
        if self.canvas and self.canvas.winfo_exists():
            self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _unbind_scroll(self):
        try:
            if self.canvas and self.canvas.winfo_exists():
                self.canvas.unbind_all("<MouseWheel>")
        except Exception:
            pass

    def on_show(self):
        super().on_show()
        self._bind_scroll()

    def on_hide(self):
        self._unbind_scroll()

    # ─────────────────────────────────────────────
    # Sidebar (right)
    # ─────────────────────────────────────────────

    def build_side_bar(self):
        self.info_box = tk.Frame(
            self.content_area,
            bg="white",
            width=300,
            relief="solid",
            borderwidth=1
        )
        self.info_box.grid(row=0, column=1, sticky="nsew", padx=(20, 0))
        self.info_box.grid_propagate(False)

        tk.Label(
            self.info_box,
            text=self._t("info_title", default="Understanding the Data"),
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(anchor="w", padx=20, pady=(25, 20))

        item_1 = tk.Frame(self.info_box, bg="white")
        item_1.pack(fill="x", padx=20, pady=(0, 20))
        tk.Label(item_1, text="👥", bg="white", font=("Helvetica", 16)).pack(side="left", padx=(0, 10))
        tf1 = tk.Frame(item_1, bg="white")
        tf1.pack(side="left")
        tk.Label(tf1, text=self._t("traffic_flow_title", default="Traffic Flow"), fg="#2d3748", bg="white",
                 font=("Helvetica", 11, "bold")).pack(anchor="w")
        tk.Label(tf1, text=self._t("traffic_flow_desc", default="Camera count vs capacity indicates\ncrowd density"),
                 fg="#a0aec0", bg="white", justify="left",
                 font=("Helvetica", 10)).pack(anchor="w")

        item_2 = tk.Frame(self.info_box, bg="white")
        item_2.pack(fill="x", padx=20, pady=(0, 20))
        tk.Label(item_2, text="🌿", bg="white", font=("Helvetica", 16)).pack(side="left", padx=(0, 10))
        tf2 = tk.Frame(item_2, bg="white")
        tf2.pack(side="left")
        tk.Label(tf2, text=self._t("air_quality_title", default="Air Quality Index"), fg="#2d3748", bg="white",
                 font=("Helvetica", 11, "bold")).pack(anchor="w")
        tk.Label(tf2, text=self._t("air_quality_desc", default="0-50 Good, 51-100 Moderate, 100+ Poor"),
                 fg="#a0aec0", bg="white", justify="left",
                 font=("Helvetica", 10)).pack(anchor="w")

        tk.Frame(self.info_box, bg="#e2e8f0", height=1).pack(fill="x", padx=20, pady=(10, 20))

        tk.Label(
            self.info_box,
            text=self._t("open_bar_title", default="Want to open your own bar?"),
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 12, "bold")
        ).pack(anchor="w", padx=20, pady=(0, 8))

        tk.Label(
            self.info_box,
            text=self._t("open_bar_desc", default="Submit a request for city council review."),
            fg="#718096",
            bg="white",
            justify="left",
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=20, pady=(0, 12))

        ctk.CTkButton(
            self.info_box,
            text=self._t("open_bar_button", default="Request to Open a Bar"),
            fg_color="#4da6ff",
            hover_color="#3d96ef",
            text_color="white",
            corner_radius=10,
            height=40,
            font=("Helvetica", 12, "bold"),
            command=self.open_bar_request_form
        ).pack(fill="x", padx=20, pady=(0, 20))

    # ─────────────────────────────────────────────
    # Bar card
    # ─────────────────────────────────────────────

    def build_bar_card(self, bar_data: dict, sensor: dict):
        occupancy    = (sensor.get("occupancy") or "empty").strip().lower()
        people_count = sensor.get("people_count", 0)
        capacity     = sensor.get("capacity", 1) or 1
        aqi_value    = sensor.get("aqi_value", 0)
        crowd_pct    = OCCUPANCY_PCT.get(occupancy, 0)

        badge_text, badge_fg, badge_bg = OCCUPANCY_BADGE.get(
            occupancy, ("🍃 Quiet", "#276749", "#c6f6d5")
        )

        badge_text, badge_fg, badge_bg = self._occupancy_badge(occupancy)

        card = ctk.CTkFrame(
            self.cards_container,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0"
        )
        card.pack(fill="x", pady=(0, 12))

        header = tk.Frame(card, bg="white")
        header.pack(fill="x", padx=20, pady=(16, 3))

        tk.Label(header, text=bar_data["name"], fg="#2d3748", bg="white",
                 font=("Helvetica", 13, "bold")).pack(side="left")

        tk.Label(header, text=badge_text, fg=badge_fg, bg=badge_bg,
                 font=("Helvetica", 10), padx=8, pady=3).pack(side="right")

        tk.Label(card,
                 text=f"{bar_data['address']} · {bar_data.get('district', '')}",
                 fg="#a0aec0", bg="white",
                 font=("Helvetica", 10)).pack(anchor="w", padx=20, pady=(0, 12))

        # Traffic Flow
        tf_header = tk.Frame(card, bg="white")
        tf_header.pack(fill="x", padx=20)
        tk.Label(tf_header, text="👥 Traffic Flow", fg="#2d3748", bg="white",
                 font=("Helvetica", 11, "bold")).pack(side="left")
        tk.Label(tf_header, text=f"{people_count}/{capacity} {self._t('people_label', default='people')}",
                 fg="#a0aec0", bg="white", font=("Helvetica", 10)).pack(side="right")
        tf_header.winfo_children()[0].config(
            text=self._t("traffic_flow_title", default="Traffic Flow")
        )

        tf_bar_bg = tk.Frame(card, bg="#e2e8f0", height=6)
        tf_bar_bg.pack(fill="x", padx=20, pady=(4, 2))
        tf_bar_bg.pack_propagate(False)
        tk.Frame(tf_bar_bg, bg=OCCUPANCY_COLOR.get(occupancy, "#4da6ff"), height=6).place(
            relwidth=crowd_pct / 100, relheight=1
        )

        crowd_desc = (
            self._t("crowd_desc_busy", default="Popular time")
            if crowd_pct >= 60
            else self._t("crowd_desc_quiet", default="Relaxed atmosphere")
        )
        tk.Label(card, text=crowd_desc, fg="#a0aec0", bg="white",
                 font=("Helvetica", 10)).pack(anchor="w", padx=20, pady=(0, 10))

        # Air Quality
        aq_header = tk.Frame(card, bg="white")
        aq_header.pack(fill="x", padx=20)

        try:
            aqi_int = int(aqi_value)
            if aqi_int <= 50:
                air_color = "#38a169"
                air_label = f"{self._t('air_quality_level_good', default='Good')} ({aqi_int} AQI)"
                air_desc  = self._t("air_desc_good", default="Fresh and pleasant")
            elif aqi_int <= 100:
                air_color = "#d69e2e"
                air_label = f"{self._t('air_quality_level_moderate', default='Moderate')} ({aqi_int} AQI)"
                air_desc  = self._t("air_desc_moderate", default="Acceptable air quality")
            else:
                air_color = "#e53e3e"
                air_label = f"{self._t('air_quality_level_poor', default='Poor')} ({aqi_int} AQI)"
                air_desc  = self._t("air_desc_poor", default="Poor air quality")
            air_pct = min(aqi_int, 200) / 200
        except (ValueError, TypeError):
            air_color = "#a0aec0"
            air_label = "N/A"
            air_desc  = ""
            air_pct   = 0

        tk.Label(aq_header, text="🌿 Air Quality", fg="#2d3748", bg="white",
                 font=("Helvetica", 11, "bold")).pack(side="left")
        tk.Label(aq_header, text=air_label, fg="#a0aec0", bg="white",
                 font=("Helvetica", 10)).pack(side="right")
        aq_header.winfo_children()[0].config(
            text=self._t("air_quality_title", default="Air Quality")
        )

        aq_bar_bg = tk.Frame(card, bg="#e2e8f0", height=6)
        aq_bar_bg.pack(fill="x", padx=20, pady=(4, 2))
        aq_bar_bg.pack_propagate(False)
        tk.Frame(aq_bar_bg, bg=air_color, height=6).place(relwidth=air_pct, relheight=1)

        tk.Label(card, text=air_desc, fg="#a0aec0", bg="white",
                 font=("Helvetica", 10)).pack(anchor="w", padx=20, pady=(0, 10))

        tk.Frame(card, bg="#e2e8f0", height=1).pack(fill="x", padx=20, pady=(0, 12))

        ctk.CTkButton(
            card,
            text=self._t("view_details", default="View Details"),
            fg_color="#4da6ff",
            hover_color="#3d96ef",
            text_color="white",
            corner_radius=8,
            height=38,
            font=("Helvetica", 12),
            command=lambda b=bar_data, s=sensor: self.open_detail_popup(b, s)
        ).pack(fill="x", padx=20, pady=(0, 16))

    # ─────────────────────────────────────────────
    # View Details popup
    # ─────────────────────────────────────────────

    def open_detail_popup(self, bar_data: dict, sensor: dict):
        popup = ctk.CTkToplevel(self.winfo_toplevel())
        popup.title(bar_data["name"])
        popup.geometry("520x460")
        popup.resizable(False, False)
        popup.configure(fg_color="white")
        popup.transient(self.winfo_toplevel())
        popup.grab_set()

        occupancy    = (sensor.get("occupancy") or "empty").strip().lower()
        people_count = sensor.get("people_count", 0)
        capacity     = sensor.get("capacity", 1) or 1
        aqi_value    = sensor.get("aqi_value", 0)
        lux_value    = sensor.get("lux_value", 1000)
        crowd_pct    = OCCUPANCY_PCT.get(occupancy, 0)

        badge_text, badge_fg, badge_bg = OCCUPANCY_BADGE.get(
            occupancy, ("🍃 Quiet", "#276749", "#c6f6d5")
        )

        # Header
        badge_text, badge_fg, badge_bg = self._occupancy_badge(occupancy)

        hdr = tk.Frame(popup, bg="white")
        hdr.pack(fill="x", padx=20, pady=(18, 0))

        tk.Label(hdr, text=bar_data["name"], fg="#2d3748", bg="white",
                 font=("Helvetica", 14, "bold")).pack(side="left")
        tk.Button(hdr, text="✕", fg="#718096", bg="white",
                  font=("Helvetica", 12), bd=0, cursor="hand2",
                  command=popup.destroy).pack(side="right")

        tk.Label(popup,
                 text=f"{bar_data.get('address', '')} · {bar_data.get('district', '')}",
                 fg="#a0aec0", bg="white",
                 font=("Helvetica", 10)).pack(anchor="w", padx=20, pady=(2, 10))

        # Status strip
        status_strip = tk.Frame(popup, bg="#f8fafc")
        status_strip.pack(fill="x", padx=20, pady=(0, 14))

        tk.Label(status_strip, text=badge_text,
                 fg=badge_fg, bg=badge_bg,
                 font=("Helvetica", 10), padx=8, pady=4).pack(side="left")
        tk.Label(status_strip,
                 text=f"  {capacity} guest capacity · {people_count} people now",
                 fg="#718096", bg="#f8fafc",
                 font=("Helvetica", 10)).pack(side="left", padx=(8, 0))
        status_strip.winfo_children()[1].config(
            text=self._t(
                "status_capacity_people",
                default="  {capacity} guest capacity · {people_count} people now"
            ).format(capacity=capacity, people_count=people_count)
        )

        # 3 sensor tiles
        tiles_frame = tk.Frame(popup, bg="#e2e8f0")
        tiles_frame.pack(fill="x", padx=20, pady=(0, 14))
        tiles_frame.columnconfigure(0, weight=1)
        tiles_frame.columnconfigure(1, weight=1)
        tiles_frame.columnconfigure(2, weight=1)

        occ_color = OCCUPANCY_COLOR.get(occupancy, "#4da6ff")

        self._sensor_tile(
            tiles_frame, col=0,
            icon="👥", label="Occupancy",
            value=f"{crowd_pct}%",
            detail=self._t(f"occupancy_{occupancy}", default=occupancy.title()),
            detail_color=badge_fg,
            bar_pct=crowd_pct / 100,
            bar_color=occ_color,
        )

        try:
            aqi_int = int(aqi_value)
            if aqi_int <= 50:
                aqi_detail, aqi_detail_color, aqi_bar_color = self._t("air_quality_level_good", default="Good"), "#27500A", "#38a169"
            elif aqi_int <= 100:
                aqi_detail, aqi_detail_color, aqi_bar_color = self._t("air_quality_level_moderate", default="Moderate"), "#92400e", "#d69e2e"
            else:
                aqi_detail, aqi_detail_color, aqi_bar_color = self._t("air_quality_level_poor", default="Poor"), "#791F1F", "#e53e3e"
            aqi_bar_pct = min(aqi_int, 200) / 200
        except (ValueError, TypeError):
            aqi_int, aqi_detail, aqi_detail_color = 0, "N/A", "#718096"
            aqi_bar_color, aqi_bar_pct = "#a0aec0", 0

        self._sensor_tile(
            tiles_frame, col=1,
            icon="🌿", label="Air quality",
            value=f"{aqi_int} AQI",
            detail=aqi_detail,
            detail_color=aqi_detail_color,
            bar_pct=aqi_bar_pct,
            bar_color=aqi_bar_color,
        )

        try:
            lux_int = int(lux_value)
            if lux_int < 30:
                lux_detail = self._t("light_level_very_dim", default="Very dim")
            elif lux_int < 300:
                lux_detail = self._t("light_level_dim", default="Dim lighting")
            else:
                lux_detail = self._t("light_level_bright", default="Bright")
            lux_bar_pct = min(lux_int, 1000) / 1000
        except (ValueError, TypeError):
            lux_int, lux_detail, lux_bar_pct = 0, "N/A", 0

        self._sensor_tile(
            tiles_frame, col=2,
            icon="💡", label="Ambient light",
            value=f"{lux_int} lx",
            detail=lux_detail,
            detail_color="#718096",
            bar_pct=lux_bar_pct,
            bar_color="#378ADD",
        )

        # Info rows
        info_rows = [
            ("District",  bar_data.get("district", "—")),
            ("Address",   bar_data.get("address",  "—")),
            (self._t("capacity_field", default="Capacity"),  f"{capacity} {self._t('guests_label', default='guests')}"),
        ]

        info_wrap = tk.Frame(popup, bg="white")
        info_wrap.pack(fill="x", padx=20)

        for i, (lbl, val) in enumerate(info_rows):
            field_keys = {
                "District": "district_field",
                "Address": "address_field",
            }
            if lbl in field_keys:
                lbl = self._t(field_keys[lbl], default=lbl)

            if i > 0:
                tk.Frame(info_wrap, bg="#e2e8f0", height=1).pack(fill="x")
            row = tk.Frame(info_wrap, bg="white")
            row.pack(fill="x", pady=5)
            tk.Label(row, text=lbl, fg="#a0aec0", bg="white",
                     font=("Helvetica", 10)).pack(side="left")
            tk.Label(row, text=val, fg="#2d3748", bg="white",
                     font=("Helvetica", 10, "bold")).pack(side="right")

        # Footer
        tk.Frame(popup, bg="#e2e8f0", height=1).pack(fill="x", padx=20, pady=(14, 0))

        footer = tk.Frame(popup, bg="white")
        footer.pack(fill="x", padx=20, pady=(8, 16))

        dot = tk.Canvas(footer, width=8, height=8, bg="white", highlightthickness=0)
        dot.pack(side="left", padx=(0, 6))
        dot.create_oval(1, 1, 7, 7, fill="#48bb78", outline="")

        tk.Label(footer, text=self._t("live_sensor_data", default="Live sensor data"), fg="#718096", bg="white",
                 font=("Helvetica", 10)).pack(side="left")
        tk.Label(footer, text=self._t("updated_just_now", default="Updated just now"), fg="#a0aec0", bg="white",
                 font=("Helvetica", 9)).pack(side="right")

    def _sensor_tile(self, parent, col: int,
                     icon: str, label: str,
                     value: str, detail: str, detail_color: str,
                     bar_pct: float, bar_color: str):
        tile_label_keys = {
            "Occupancy": "occupancy_label",
            "Air quality": "air_quality_tile_label",
            "Ambient light": "ambient_light_label",
        }
        label_key = tile_label_keys.get(label)
        if label_key:
            label = self._t(label_key, default=label)

        pad_left  = 0 if col == 0 else 1
        pad_right = 0 if col == 2 else 1

        tile = tk.Frame(parent, bg="white")
        tile.grid(row=0, column=col,
                  padx=(pad_left, pad_right), pady=1,
                  sticky="nsew", ipadx=10, ipady=10)

        tk.Label(tile, text=f"{icon}  {label}",
                 fg="#718096", bg="white",
                 font=("Helvetica", 10)).pack(anchor="w", padx=12, pady=(10, 2))

        tk.Label(tile, text=value,
                 fg="#2d3748", bg="white",
                 font=("Helvetica", 18, "bold")).pack(anchor="w", padx=12)

        tk.Label(tile, text=detail,
                 fg=detail_color, bg="white",
                 font=("Helvetica", 10)).pack(anchor="w", padx=12, pady=(0, 6))

        bar_bg = tk.Frame(tile, bg="#e2e8f0", height=5)
        bar_bg.pack(fill="x", padx=12, pady=(0, 10))
        bar_bg.pack_propagate(False)
        tk.Frame(bar_bg, bg=bar_color, height=5).place(
            relwidth=min(bar_pct, 1.0), relheight=1
        )

    # ─────────────────────────────────────────────
    # Data loading
    # ─────────────────────────────────────────────

    def _occupancy_badge(self, occupancy: str):
        label, fg, bg = OCCUPANCY_BADGE.get(occupancy, OCCUPANCY_BADGE["quiet"])
        translated_label = self._t(f"occupancy_{occupancy}", default=label)
        return translated_label, fg, bg

    def reload_bars(self):
        for w in self.cards_container.winfo_children():
            w.destroy()

        if self.selected_district == "All":
            bars = self.controller.load_bars_from_json()
        else:
            bars = self.controller.load_bars_by_district(self.selected_district)

        if self.search_query:
            bars = [b for b in bars if self.search_query in b.get("name", "").lower()]

        count = len(bars)
        self.count_label.config(
            text=self._t("showing_bars", default="Showing {count} bar(s)").format(count=count)
        )

        if not bars:
            tk.Label(
                self.cards_container,
                text=self._t("no_bars_found", default="No bars found matching your search."),
                fg="#718096",
                bg="#f7fafc",
                font=("Helvetica", 11)
            ).pack(anchor="w", pady=(20, 0))
            return

        # Fetch sensor data once per bar — reused in both card and popup
        for b in bars:
            sensor = self.controller.get_bar_with_sensor_data(b["id"])
            self.build_bar_card(b, sensor)

    # ─────────────────────────────────────────────
    # Bar request form
    # ─────────────────────────────────────────────

    def open_bar_request_form(self):
        self.request_window = RequestsView.customer_bar_request(
            self.winfo_toplevel(),
            self.controller,
        )
