import tkinter as tk
from tkinter import Scrollbar
from Views.BaseView import BaseView

class CustomerView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Customer Loaded")

        self.lang_section = "customer"
        self.bar_buttons = {}

        self.sub_role_label.config(
            text=self.controller.t("customer", "sub_role", "Discover")
        )
        self.role_label.config(
            text=self.controller.t("customer", "role", "Bars")
        )
        self.subtitle_label.config(
            text=self.controller.t(
                "customer",
                "subtitle",
                "Live traffic and air quality data to plan your perfect evening",
            )
        )

        self.clear_main()

        # Layout
        self.build_side_bar()
        self.build_scroll_area()

        # Data
        self.reload_bars()

    # -----------------------
    # UI building blocks
    # -----------------------
    def build_scroll_area(self):
        # Left content container (cards)
        self.content_wrap = tk.Frame(self.main_container, bg="#f7fafc")
        self.content_wrap.pack(side="left", fill="both", expand=True, padx=(0, 20))

        self.canvas = tk.Canvas(self.content_wrap, bg="#f7fafc", highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True)

        self.scroll_bar = Scrollbar(self.content_wrap, orient="vertical", command=self.canvas.yview)
        self.scroll_bar.pack(side="right", fill="y")

        self.canvas.configure(yscrollcommand=self.scroll_bar.set)

        # Inner frame (where cards go)
        self.cards_container = tk.Frame(self.canvas, bg="#f7fafc")
        self.cards_window = self.canvas.create_window((0, 0), window=self.cards_container, anchor="nw")

        # Keep scroll region updated
        self.cards_container.bind("<Configure>", self._on_cards_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)

        # Mouse wheel scrolling
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _on_cards_configure(self, _event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        # Make the inner frame match canvas width
        self.canvas.itemconfig(self.cards_window, width=event.width)

    def _on_mousewheel(self, event):
        # Windows: event.delta is typically 120/-120
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def build_side_bar(self):
        info_box = tk.Frame(
            self.main_container,
            bg="white",
            width=320,
            relief="solid",
            borderwidth=1
        )
        info_box.pack(side="right", fill="y")

        self.sidebar_title_label = tk.Label(
            info_box,
            text=self.controller.t(
                "customer",
                "info_title",
                "Understanding the Data",
            ),
            fg="#2d3748",
            bg="white"
        )
        self.sidebar_title_label.pack(anchor="w", padx=20, pady=(25, 20))

        item_1 = tk.Frame(info_box, bg="white")
        item_1.pack(fill="x", padx=20, pady=(0, 20))

        icon_label_1 = tk.Label(item_1, text="👥", bg="white")
        icon_label_1.pack(side="left", padx=(0, 10))

        text_frame_1 = tk.Frame(item_1, bg="white")
        text_frame_1.pack(side="left", fill="x", expand=True)

        self.sidebar_traffic_title = tk.Label(
            text_frame_1,
            text=self.controller.t("customer", "traffic_flow_title", "Traffic Flow"),
            fg="#2d3748",
            bg="white",
        )
        self.sidebar_traffic_title.pack(anchor="w")

        self.sidebar_traffic_desc = tk.Label(
            text_frame_1,
            text=self.controller.t(
                "customer",
                "traffic_flow_desc",
                "Distance proxy from sensors indicates \ncrowd density",
            ),
            fg="#a0aec0",
            bg="white",
            justify="left",
        )
        self.sidebar_traffic_desc.pack(anchor="w")

        item_2 = tk.Frame(info_box, bg="white")
        item_2.pack(fill="x", padx=20, pady=(0, 20))

        icon_label_2 = tk.Label(item_2, text="🌿", bg="white")
        icon_label_2.pack(side="left", padx=(0, 10))

        text_frame_2 = tk.Frame(item_2, bg="white")
        text_frame_2.pack(side="left", fill="x", expand=True)

        self.sidebar_air_title = tk.Label(
            text_frame_2,
            text=self.controller.t("customer", "air_quality_title", "Air Quality Index"),
            fg="#2d3748",
            bg="white",
        )
        self.sidebar_air_title.pack(anchor="w")

        self.sidebar_air_desc = tk.Label(
            text_frame_2,
            text=self.controller.t(
                "customer",
                "air_quality_desc",
                "0-50 Good, 51-100, Moderate, 100+ Poor",
            ),
            fg="#a0aec0",
            bg="white",
            justify="left",
        )
        self.sidebar_air_desc.pack(anchor="w")

    # -----------------------
    # Cards
    # -----------------------
    def build_bar_card(self, bar_data, command):
        card = tk.Frame(
            self.cards_container,
            bg="white",
            relief="solid",
            borderwidth=1,
        )
        card.pack(fill="x", pady=(0, 20), padx=(0, 0))

        header = tk.Frame(card, bg="white")
        header.pack(fill="x", padx=20, pady=(20, 5))

        name = tk.Label(
            header,
            text=bar_data["name"],
            fg="#2d3748",
            bg="white"
        )
        name.pack(side="left")

        # status = tk.Label(
        #     header,
        #     text=f"{bar_data['status_icon']} {bar_data['status']}",
        #     fg=bar_data["status_color"],
        #     bg="white"
        # )
        # status.pack(side="right")

        address = tk.Label(
            card,
            text=bar_data["address"],
            fg="#a0aec0",
            bg="white",
        )
        address.pack(anchor="w", padx=20, pady=(0, 15))

        btn = tk.Button(
            card,
            text=self.controller.t("customer", "view_details", "View Details"),
            fg="white",
            bg="#4da6ff",
            relief="flat",
            cursor="hand2",
            pady=12,
            activebackground="#3d96ef",
            activeforeground="white",
            borderwidth=0,
            highlightthickness=0,
            command=command,
        )
        btn.pack(fill="x", padx=20, pady=(10, 20))
        
        bar_id = bar_data.get("id")
        if bar_id:
            self.bar_buttons[bar_id] = btn

    # -----------------------
    # Data loading
    # -----------------------
    def reload_bars(self):
        # Clear current cards
        for w in self.cards_container.winfo_children():
            w.destroy()

        bars = self.controller.load_bars_from_json() or []

        if not bars:
            empty = tk.Label(
                self.cards_container,
                text=self.controller.t(
                    "customer",
                    "no_bars",
                    "No bars available. Check your bars.json file.",
                ),
                fg="#2d3748",
                bg="#f7fafc",
                justify="left"
            )
            empty.pack(anchor="w", pady=(10, 0))
            return

        for b in bars:
            self.build_bar_card(
                b,
                command=lambda bar=b: self.open_detailed_window(bar)
            )

    def update_bar_card_texts(self):
        for btn in self.bar_buttons.values():
            if btn.winfo_exists():
                btn.config(
                    text=self.controller.t("customer", "view_details", "View Details")
                )

    def open_detailed_window(self, bar):
        print(f"Open details for: {bar.get('name')} ({bar.get('id')})")

    def reload_view(self):
        # Re-apply translations when language changes
        self.sub_role_label.config(
            text=self.controller.t("customer", "sub_role", "Discover")
        )
        self.role_label.config(
            text=self.controller.t("customer", "role", "Bars")
        )
        self.subtitle_label.config(
            text=self.controller.t(
                "customer",
                "subtitle",
                "Live traffic and air quality data to plan your perfect evening",
            )
        )

        # Update sidebar labels as well
        if hasattr(self, "sidebar_title_label"):
            self.sidebar_title_label.config(
                text=self.controller.t(
                    "customer",
                    "info_title",
                    "Understanding the Data",
                )
            )
        if hasattr(self, "sidebar_traffic_title"):
            self.sidebar_traffic_title.config(
                text=self.controller.t("customer", "traffic_flow_title", "Traffic Flow")
            )
        if hasattr(self, "sidebar_traffic_desc"):
            self.sidebar_traffic_desc.config(
                text=self.controller.t(
                    "customer",
                    "traffic_flow_desc",
                    "Distance proxy from sensors indicates \ncrowd density",
                )
            )
        if hasattr(self, "sidebar_air_title"):
            self.sidebar_air_title.config(
                text=self.controller.t("customer", "air_quality_title", "Air Quality Index")
            )
        if hasattr(self, "sidebar_air_desc"):
            self.sidebar_air_desc.config(
                text=self.controller.t(
                    "customer",
                    "air_quality_desc",
                    "0-50 Good, 51-100, Moderate, 100+ Poor",
                )
            )

        self.update_bar_card_texts()

    def on_show(self):
        super().on_show()

