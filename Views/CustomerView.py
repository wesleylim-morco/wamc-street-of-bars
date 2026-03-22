import tkinter as tk
from tkinter import messagebox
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

        self.update_sensor_panel(district)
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

        # Divider
        tk.Frame(self.info_box, bg="#e2e8f0", height=1).pack(fill="x", padx=20, pady=(10, 15))

        # Live sensor section
        tk.Label(
            self.info_box,
            text="Live Sensor Data",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 12, "bold")
        ).pack(anchor="w", padx=20, pady=(0, 12))

        crowd_frame = tk.Frame(self.info_box, bg="white")
        crowd_frame.pack(fill="x", padx=20, pady=(0, 10))
        tk.Label(crowd_frame, text="👥 Crowd Density:",
                 fg="#2d3748", bg="white",
                 font=("Helvetica", 10)).pack(anchor="w")
        self.crowd_value_label = tk.Label(
            crowd_frame, text="— select a district",
            fg="#a0aec0", bg="white",
            font=("Helvetica", 11, "bold")
        )
        self.crowd_value_label.pack(anchor="w")

        air_frame = tk.Frame(self.info_box, bg="white")
        air_frame.pack(fill="x", padx=20, pady=(0, 10))
        tk.Label(air_frame, text="🌿 Air Quality Index:",
                 fg="#2d3748", bg="white",
                 font=("Helvetica", 10)).pack(anchor="w")
        self.air_value_label = tk.Label(
            air_frame, text="— select a district",
            fg="#a0aec0", bg="white",
            font=("Helvetica", 11, "bold")
        )
        self.air_value_label.pack(anchor="w")

        # --------------------------
        #Request For creation of Bar
        request_btn =tk.Button(
            self.info_box,
            text = "Request New Bar",
            bg = "#4A90E2",
            fg = "white",
            font = ("Helvetica", 11, "bold"),
            relief = "flat",
            padx = 10,
            pady = 8,
            command = self.open_request_popup
        )
        request_btn.pack(pady=20, padx=20, fill="x")

    def open_request_popup(self):
        popup = tk.Toplevel(self)
        popup.title("Request New Bar")
        popup.geometry("420x430")
        popup.configure(bg="white")
        popup.resizable(False, False)

        tk.Label(
            popup,
            text="Request New Bar",
            bg="white",
            fg="#2d3748",
            font=("Helvetica", 16, "bold")
        ).pack(pady=(20, 20))

        tk.Label(
            popup,
            text="Bar Name",
            bg="white",
            fg="#2d3748",
            font=("Helvetica", 11, "bold")
        ).pack(anchor="w", padx=40)

        bar_name_entry = tk.Entry(
            popup,
            width=32,
            font=("Helvetica", 11),
            bg="white",
            fg="black",
            insertbackground="black"
        )
        bar_name_entry.pack(padx=40, pady=(5, 15), ipady=6)

        tk.Label(
            popup,
            text="District",
            bg="white",
            fg="#2d3748",
            font=("Helvetica", 11, "bold")
        ).pack(anchor="w", padx=40)

        district_var = tk.StringVar(value="District A")

        district_menu = tk.OptionMenu(
            popup,
            district_var,
            "District A",
            "District B",
            "District C"
        )
        district_menu.pack(padx=40, pady=(5, 15))

        tk.Label(
            popup,
            text="Description",
            bg="white",
            fg="#2d3748",
            font=("Helvetica", 11, "bold")
        ).pack(anchor="w", padx=40)

        description_text = tk.Text(
            popup,
            height=6,
            width=32,
            font=("Helvetica", 11),
            bg="white",
            fg="black",
            insertbackground="black"
        )
        description_text.pack(padx=40, pady=(5, 20))

        submit_btn = tk.Button(
            popup,
            text="Submit Request",
            bg="#4A90E2",
            fg="black",
            activebackground="#357ABD",
            activeforeground="black",
            font=("Helvetica", 11, "bold"),
            relief="solid",
            bd=1,
            padx=12,
            pady=8,
            command=lambda: self.submit_request(
                bar_name_entry.get(),
                district_var.get(),
                description_text.get("1.0", tk.END).strip(),
                popup
            )
        )
        submit_btn.pack(pady=15)

    def submit_request(self, bar_name, district, description, popup):
        bar_name = (bar_name or "").strip()
        district = (district or "").strip()
        description = (description or "").strip()

        if not bar_name:
            messagebox.showerror("Error", "Bar name is required.")
            return

        success = self.controller.model.create_bar_request(
            bar_name,
            district,
            description
        )

        if success:
            messagebox.showinfo("Success", "Bar request submitted successfully.")
            popup.destroy()
        else:
            messagebox.showerror("Error", "Could not submit bar request.")
        #---------------

    # -----------------------
    # Sensor panel update
    # -----------------------
    def update_sensor_panel(self, district: str):
        if district == "All":
            self.crowd_value_label.config(text="— select a district", fg="#a0aec0")
            self.air_value_label.config(text="— select a district", fg="#a0aec0")
            return

        sensor = self.controller.get_sensor_data_by_district(district)
        crowd = sensor.get("crowd_density", "N/A")
        air = sensor.get("air_quality", "N/A")

        try:
            crowd_int = int(crowd)
            crowd_color = "#38a169" if crowd_int < 50 else "#e53e3e"
            crowd_text = f"{crowd_int} — {'Low' if crowd_int < 50 else 'High'}"
        except (ValueError, TypeError):
            crowd_color = "#a0aec0"
            crowd_text = str(crowd)

        try:
            air_int = int(air)
            if air_int <= 50:
                air_color, air_text = "#38a169", f"{air_int} — Good"
            elif air_int <= 100:
                air_color, air_text = "#d69e2e", f"{air_int} — Moderate"
            else:
                air_color, air_text = "#e53e3e", f"{air_int} — Poor"
        except (ValueError, TypeError):
            air_color = "#a0aec0"
            air_text = str(air)

        self.crowd_value_label.config(text=crowd_text, fg=crowd_color)
        self.air_value_label.config(text=air_text, fg=air_color)

    # -----------------------
    # Bar card
    # -----------------------
    def build_bar_card(self, bar_data, command):
        # Outer card frame
        card = tk.Frame(
            self.cards_container,
            bg="white",
            relief="solid",
            borderwidth=1,
        )
        card.pack(fill="x", pady=(0, 12))

        header = tk.Frame(card, bg="white")
        header.pack(fill="x", padx=20, pady=(16, 5))

        tk.Label(
            header,
            text=bar_data["name"],
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(side="left")

        district = bar_data.get("district", "")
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
            text=bar_data["address"],
            fg="#a0aec0",
            bg="white",
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=20, pady=(0, 12))

        # CTkButton for rounded look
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