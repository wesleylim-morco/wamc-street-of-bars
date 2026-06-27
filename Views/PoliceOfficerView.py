import tkinter as tk

import customtkinter as ctk

from Views.BaseView import BaseView


class PoliceOfficerView(BaseView):
    """Visual shell for the police camera dashboard.

    Camera connections and capture actions are intentionally deferred. The view
    currently uses the existing bar inventory to show where each camera stream
    will appear once that functionality is added.
    """

    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Police Officer Loaded")

        self.sub_role_label.config(text="Smart City")
        self.role_label.config(text="Police Surveillance")
        self.subtitle_label.config(
            text="Live camera inventory and quick actions for Street of Bars"
        )

        self._bars: list[dict] = []
        self._scroll_canvas: tk.Canvas | None = None
        self._scroll_content: tk.Frame | None = None

        self._load_bars()
        self._build_dashboard()

    def on_show(self):
        super().on_show()
        self._load_bars()
        self.clear_main()
        self._build_dashboard()

    def _load_bars(self) -> None:
        """Load the bar inventory without introducing camera-specific data."""
        try:
            self._bars = self.controller.load_bars_from_json()
        except Exception as error:
            print(f"Could not load bars for police dashboard: {error}")
            self._bars = []

    def _build_dashboard(self) -> None:
        self._build_scroll_area()
        self._build_camera_summary()
        self._build_camera_panel()

        if self._scroll_content is not None:
            self._bind_mousewheel_tree(self._scroll_content)

    def _build_scroll_area(self) -> None:
        scroll_wrap = tk.Frame(self.main_container, bg="#f0f4f8")
        scroll_wrap.pack(fill="both", expand=True)

        self._scroll_canvas = tk.Canvas(
            scroll_wrap,
            bg="#f0f4f8",
            highlightthickness=0,
        )
        self._scroll_canvas.pack(side="left", fill="both", expand=True)

        scrollbar = ctk.CTkScrollbar(
            scroll_wrap,
            orientation="vertical",
            command=self._scroll_canvas.yview,
        )
        scrollbar.pack(side="right", fill="y", padx=(8, 0))

        self._scroll_canvas.configure(yscrollcommand=scrollbar.set)

        self._scroll_content = tk.Frame(self._scroll_canvas, bg="#f0f4f8")
        canvas_window = self._scroll_canvas.create_window(
            (0, 0),
            window=self._scroll_content,
            anchor="nw",
        )

        self._scroll_content.bind(
            "<Configure>",
            lambda _event: self._scroll_canvas.configure(
                scrollregion=self._scroll_canvas.bbox("all")
            ),
        )
        self._scroll_canvas.bind(
            "<Configure>",
            lambda event: self._scroll_canvas.itemconfigure(
                canvas_window,
                width=event.width,
            ),
        )

    def _build_camera_summary(self) -> None:
        if self._scroll_content is None:
            return

        summary = ctk.CTkFrame(
            self._scroll_content,
            fg_color="white",
            corner_radius=12,
            border_width=1,
            border_color="#e2e8f0",
        )
        summary.pack(fill="x", pady=(0, 14))

        inner = tk.Frame(summary, bg="white")
        inner.pack(fill="x", padx=18, pady=14)

        tk.Label(
            inner,
            text="Total Cameras",
            fg="#718096",
            bg="white",
            font=("Helvetica", 11),
        ).pack(anchor="w")

        tk.Label(
            inner,
            text=str(len(self._bars)),
            fg="#378ADD",
            bg="white",
            font=("Helvetica", 24, "bold"),
        ).pack(anchor="w", pady=(2, 0))

    def _build_camera_panel(self) -> None:
        if self._scroll_content is None:
            return

        panel = ctk.CTkFrame(
            self._scroll_content,
            fg_color="white",
            corner_radius=12,
            border_width=1,
            border_color="#e2e8f0",
        )
        panel.pack(fill="both", expand=True)

        header = tk.Frame(panel, bg="white")
        header.pack(fill="x", padx=18, pady=(16, 12))

        title_wrap = tk.Frame(header, bg="white")
        title_wrap.pack(side="left", fill="x", expand=True)

        tk.Label(
            title_wrap,
            text="Camera Streams",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 14, "bold"),
        ).pack(anchor="w")

        tk.Label(
            title_wrap,
            text="Camera connections will be added in a later step.",
            fg="#a0aec0",
            bg="white",
            font=("Helvetica", 10),
        ).pack(anchor="w", pady=(2, 0))

        selector_wrap = tk.Frame(header, bg="white")
        selector_wrap.pack(side="right", padx=(12, 0))

        tk.Label(
            selector_wrap,
            text="Filter by bar",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 10),
        ).pack(side="left", padx=(0, 8))

        bar_names = ["All Bars"] + sorted(
            bar.get("name", "") for bar in self._bars if bar.get("name")
        )
        bar_selector = ctk.CTkOptionMenu(
            selector_wrap,
            values=bar_names,
            state="disabled",
            fg_color="white",
            button_color="#e2e8f0",
            button_hover_color="#cbd5e0",
            text_color="#4a5568",
            dropdown_fg_color="white",
            dropdown_text_color="#2d3748",
            dropdown_hover_color="#f0f4f8",
            corner_radius=8,
            width=180,
        )
        bar_selector.set("All Bars")
        bar_selector.pack(side="left")

        tk.Frame(panel, bg="#e2e8f0", height=1).pack(
            fill="x",
            padx=18,
            pady=(0, 8),
        )

        camera_list = tk.Frame(panel, bg="white")
        camera_list.pack(fill="both", expand=True, padx=18, pady=(0, 6))

        if not self._bars:
            tk.Label(
                camera_list,
                text="No bars available for camera monitoring.",
                fg="#a0aec0",
                bg="white",
                font=("Helvetica", 11),
            ).pack(pady=30)
            return

        for bar in self._bars:
            self._build_camera_card(camera_list, bar)

    def _build_camera_card(self, parent: tk.Widget, bar: dict) -> None:
        card = ctk.CTkFrame(
            parent,
            fg_color="#f8fafc",
            corner_radius=10,
            border_width=1,
            border_color="#e2e8f0",
        )
        card.pack(fill="x", pady=(0, 12))

        preview = tk.Frame(card, bg="#1a1a2e", height=145)
        preview.pack(fill="x", padx=12, pady=(12, 0))
        preview.pack_propagate(False)

        preview_text = tk.Frame(preview, bg="#1a1a2e")
        preview_text.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(
            preview_text,
            text="CAMERA PREVIEW",
            fg="white",
            bg="#1a1a2e",
            font=("Helvetica", 11, "bold"),
        ).pack()

        tk.Label(
            preview_text,
            text="Stream not connected",
            fg="#a0aec0",
            bg="#1a1a2e",
            font=("Helvetica", 10),
        ).pack(pady=(4, 0))

        body = tk.Frame(card, bg="#f8fafc")
        body.pack(fill="x", padx=14, pady=12)

        details = tk.Frame(body, bg="#f8fafc")
        details.pack(fill="x", expand=True)

        name = bar.get("name") or "Unnamed Bar"
        district = bar.get("district") or "Unknown District"
        address = bar.get("address") or "Address unavailable"

        tk.Label(
            details,
            text=f"{name}  •  {district}",
            fg="#2d3748",
            bg="#f8fafc",
            font=("Helvetica", 12, "bold"),
            anchor="w",
            justify="left",
            wraplength=650,
        ).pack(anchor="w", fill="x")

        tk.Label(
            details,
            text=address,
            fg="#718096",
            bg="#f8fafc",
            font=("Helvetica", 10),
            anchor="w",
            justify="left",
            wraplength=650,
        ).pack(anchor="w", fill="x", pady=(3, 0))

        status_row = tk.Frame(details, bg="#f8fafc")
        status_row.pack(anchor="w", pady=(6, 0))

        tk.Label(
            status_row,
            text="Status:",
            fg="#718096",
            bg="#f8fafc",
            font=("Helvetica", 10),
        ).pack(side="left")

        tk.Label(
            status_row,
            text="Inactive",
            fg="#e53e3e",
            bg="#f8fafc",
            font=("Helvetica", 10, "bold"),
        ).pack(side="left", padx=(4, 0))

        actions = tk.Frame(body, bg="#f8fafc")
        actions.pack(anchor="e", pady=(10, 0))

        ctk.CTkButton(
            actions,
            text="View Camera",
            state="disabled",
            fg_color="#378ADD",
            hover_color="#2b6cb0",
            text_color="white",
            corner_radius=8,
            height=32,
            width=120,
            font=("Helvetica", 11),
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            actions,
            text="Take Picture",
            state="disabled",
            fg_color="#a0aec0",
            hover_color="#a0aec0",
            text_color="white",
            corner_radius=8,
            height=32,
            width=120,
            font=("Helvetica", 11),
        ).pack(side="left")

    def _bind_mousewheel_tree(self, widget: tk.Widget) -> None:
        """Make wheel scrolling work over cards without global event bindings."""
        widget.bind("<MouseWheel>", self._on_mousewheel)
        widget.bind("<Button-4>", lambda _event: self._scroll_units(-1))
        widget.bind("<Button-5>", lambda _event: self._scroll_units(1))

        for child in widget.winfo_children():
            self._bind_mousewheel_tree(child)

    def _on_mousewheel(self, event) -> None:
        if event.delta:
            if abs(event.delta) < 120:
                self._scroll_units(-1 if event.delta > 0 else 1)
            else:
                self._scroll_units(int(-event.delta / 120))

    def _scroll_units(self, units: int) -> None:
        if self._scroll_canvas is not None and units:
            self._scroll_canvas.yview_scroll(units, "units")
