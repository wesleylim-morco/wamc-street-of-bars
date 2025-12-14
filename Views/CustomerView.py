import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox

class CustomerView(tk.Frame):
    def __init__(self, master: tk.Misc, controller):
        super().__init__(master, bg="white")

        self.controller = controller

        self.setup_fonts()

        self.create_header()
        self.create_subtitle()
        self.create_scrollable_content_area()

    def show_air_quality_notification(self, bar_name, air_value):
        messagebox.showwarning(
            "Air Quality Alert",
            f"Air Quality at {bar_name} is {air_value} AQI.\n"
            "Conditions are poor, consider taking precautions."
        )

    def setup_fonts(self):
        font_families = ["helvetica", "Segoe UI", "Arial", "sans-serif"]

        available_fonts = tkfont.families()
        self.font_family = "Arial"  # Default fallback
        
        for font_name in font_families:
            if font_name in available_fonts:
                self.font_family = font_name
                break
        
        # Create font objects
        self.title_font = tkfont.Font(family=self.font_family, size=28, weight="bold")
        self.subtitle_font = tkfont.Font(family=self.font_family, size=13)
        self.header_font = tkfont.Font(family=self.font_family, size=16, weight="bold")
        self.body_font = tkfont.Font(family=self.font_family, size=11)
        self.small_font = tkfont.Font(family=self.font_family, size=10)
        self.button_font = tkfont.Font(family=self.font_family, size=12, weight="bold")

    def create_header(self) -> None:
        # Blue header at top
        header = tk.Frame(self, bg="#4da6ff", height=120)
        header.pack(fill="x", padx=40, pady=40)

        
        self.welcome_label = tk.Label(
            header,
            text="Hello Dear Guest",      
            font=self.body_font,
            fg="white",
            bg="#4da6ff"
        )
        self.welcome_label.pack(anchor="w", padx=30, pady=(10, 0))

        # "Discover" text
        discover = tk.Label(
            header, 
            text="Discover",
            font=self.body_font, 
            fg="white",
            bg="#4da6ff",
        )
        discover.pack(anchor="w", padx=30, pady=(15, 0))

        # "Bars" label
        bars = tk.Label(
            header,
            text="Bars",
            font=self.title_font, 
            fg="white", 
            bg="#4da6ff",
        )
        bars.pack(anchor="w", padx=30)

        # Map button (same as before)
        self.map_button = tk.Button(
            header,
            text="Crowdness Map",
            fg="white",
            bg="#1e88e5",
            cursor="hand2",
            relief="flat",
            pady=8,
            padx=15,
            borderwidth=0,
            highlightthickness=0,
            activebackground="#1669c1",
            activeforeground="white",
            command=(self.controller.open_map if hasattr(self.controller, 'open_map') else None),
        )
        self.map_button.pack(anchor="e", padx=30, pady=(0, 10))


    def create_subtitle(self) -> None:
        subtitle_frame = tk.Frame(
            self,
            bg="white",
            relief="solid",
            borderwidth=1
            )
        subtitle_frame.pack(fill="x", padx=40, pady=(0, 30))

        subtitle = tk.Label(
            subtitle_frame,
            text="Live traffic and air quality data to plan your perfect evening",
            font=self.subtitle_font,
            fg="#5a6c7d",
            bg="white"
        )
        subtitle.pack(pady=2, padx=30)
        
    def create_scrollable_content_area(self) -> None:
        container = tk.Frame(
            self,
            bg = "#f0f4f8",
        )
        container.pack(fill="both", expand=True, padx=40, pady=(0, 40))

        self.canvas = tk.Canvas(
            container,
            bg="#f0f4f8",
            highlightthickness=0,
        )
        self.canvas.pack(side="left", fill="both", expand=True)

        scrollbar = tk.Scrollbar(
            container,
            orient="vertical",
            command=self.canvas.yview,
        )
        scrollbar.pack(side="right", fill="y")

        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.content = tk.Frame(
            self.canvas,
            bg="#f0f4f8",
        )
        self.canvas_window = self.canvas.create_window((0, 0), window=self.content, anchor="nw")

        self.left_side = tk.Frame(
            self.content,
            bg="#f0f4f8",
        )
        self.left_side.pack(side="left", fill="both", expand=True)

        self.create_info_box()

        self.content.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
    
    def _on_canvas_configure(self, event) -> None:
        self.canvas.itemconfig(self.canvas_window, width=event.width)
    
    def _on_mousewheel(self, event) -> None:
        """Adaptive mouse-wheel scrolling.

        The scroll amount adapts to how many bar cards are present and the
        current canvas "page" size so that when there are many bars a single
        wheel-tick scrolls farther, and when there are few bars it scrolls less.
        """
        try:
            bbox = self.canvas.bbox("all")
            if not bbox:
                return

            scrollable_height = max(1, bbox[3] - bbox[1])
            view_height = max(1, self.canvas.winfo_height())

            # Nothing to do when content fits in view
            if scrollable_height <= view_height:
                return

            # Normalize wheel units: Windows typically reports multiples of 120
            units = int(abs(event.delta) / 120) if abs(event.delta) >= 120 else 1

            # More bars -> larger sensitivity (cap to avoid too-fast scrolling)
            num_bars = max(1, len(self.left_side.winfo_children()))
            sensitivity = min(8, max(1, num_bars // 2))

            # Base fraction: how much of the total content the viewport occupies
            base_fraction = view_height / scrollable_height

            # Final fraction to scroll per wheel event
            fraction = base_fraction * units * sensitivity
            fraction = max(0.01, min(1.0, fraction))

            # Preserve expected direction (+delta => scroll up like before)
            direction = -1 if event.delta > 0 else 1

            current_top = self.canvas.yview()[0]
            new_top = max(0.0, min(1.0, current_top + (direction * fraction)))
            self.canvas.yview_moveto(new_top)
        except Exception:
            # Fall back to previous behavior if anything unexpected happens
            try:
                self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")
            except Exception:
                pass

    def create_info_box(self) -> None:
        info_box = tk.Frame(
            self.content,
            bg="white",
            width=320,
            relief="solid",
            borderwidth=1
        )
        info_box.pack(side="right", fill="y")
        
        title = tk.Label(
            info_box,
            text="Understanding the Data",
            font=tkfont.Font(family=self.font_family, size=15, weight="bold"),
            fg="#2d3748",
            bg="white"
        )
        title.pack(anchor="w", padx=20, pady=(25, 20))

        self.create_info_item(
            info_box,
            "👥",
            "Traffic Flow",
            "Distance proxy from sensors indicates \ncrowd density"
            )
        
        self.create_info_item(
            info_box,
            "🌿",
            "Air Quality Index",
            "0-50 Good, 51-100, Moderate, 100+ Poor"
            )

    def create_info_item(self, parent, icon, title, description) -> None:
        item = tk.Frame(
            parent,
            bg="white",
            )
        item.pack(fill="x", padx=20, pady=(0, 20))

        icon_label = tk.Label(
            item,
            text=icon,
            font=tkfont.Font(family=self.font_family, size=16),
            bg="white"
            )
        icon_label.pack(side="left", padx=(0, 10))

        text_frame = tk.Frame(
            item,
            bg="white",
        )
        text_frame.pack(side="left", fill="x", expand=True)

        title_label = tk.Label(
            text_frame,
            text=title,
            font=self.body_font,
            fg="#2d3748",
            bg="white",
        )
        title_label.pack(anchor="w")

        desc_label = tk.Label(
            text_frame,
            text=description,
            font=self.small_font,
            fg="#a0aec0",
            bg="white",
            justify="left",
        )
        desc_label.pack(anchor="w")

    def create_bar_card(self, bar_data, command) -> None:
        card = tk.Frame(
            self.left_side, 
            bg="white",
            relief="solid",
            borderwidth=1,
            )
        card.pack(fill="x", pady=(0, 20), padx=(0, 20))

        header = tk.Frame(
            card,
            bg="white",
        )
        header.pack(fill="x", padx=20, pady=(20, 5))

        name= tk.Label(
            header,
            text=bar_data['name'],
            font=self.header_font,
            fg="#2d3748",
            bg="white"
            )
        name.pack(side="left")

        status = tk.Label(
            header,
            text=f"{bar_data['status_icon']} {bar_data['status']}",
            font=self.body_font,
            fg=bar_data['status_color'],
            bg="white"
            )
        status.pack(side="right")

        address = tk.Label(card, 
                           text=bar_data['address'], 
                          font=self.small_font, 
                          fg="#a0aec0", 
                          bg="white",
                          )
        address.pack(anchor="w", padx=20, pady=(0, 15))

        self.create_metric_section(card, 
                                   "👥 Traffic Flow", 
                                   bar_data['traffic_avg'],
                                  bar_data['traffic_width'], 
                                  "#4da6ff", 
                                  bar_data['traffic_desc'],
                                  )

        self.create_metric_section(card, "🌿 Air Quality", 
                                   bar_data['air_quality'],
                                  bar_data['air_width'], 
                                  "#10b981", 
                                  bar_data['air_desc'],
                                  )

        btn = tk.Button(card, 
                        text="View Details", 
                       font=self.button_font, 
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

    def refresh(self) -> None:
        """Render bar cards from the controller's model.

        This method is called by the controller when the view is shown so
        that the latest bar data is displayed.
        """
        user = getattr(self.controller.model, "current_user", None)
        if user is not None:
            text = f"Hello Dear {user.role.title()} {user.name}"
        else:
            text = "Hello Dear Guest"
        self.welcome_label.config(text=text)

        # clear existing cards
        for w in list(self.left_side.winfo_children()):
            w.destroy()

        # always reset scroll to the top when refreshing
        self.canvas.yview_moveto(0)

        # fetch bars from model
        try:
            bars = self.controller.model.get_all_bars()
        except Exception:
            bars = []

        if not bars:
            empty_label = tk.Label(
                self.left_side,
                text="No bars available",
                font=self.body_font,
                bg="#f0f4f8",
            )
            empty_label.pack(pady=20)

            # update scrollregion to match new (small) content
            self.content.update_idletasks()
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))
            return

        # create all bar cards
        for bar in bars:
            self.create_bar_card(
                bar,
                command=lambda b=bar: self.open_details_window(b)
            )

        # force geometry update, then update scrollregion
        self.content.update_idletasks()
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))


    def open_details_window(self, bar_data) -> None:
        """Simple details popup for a bar (placeholder for a richer details view)."""
        if not bar_data:
            return
        info = (
            f"Name: {bar_data.get('name','N/A')}\n"
            f"Address: {bar_data.get('address','N/A')}\n"
            f"Status: {bar_data.get('status','N/A')}\n"
            f"Traffic: {bar_data.get('traffic_avg','N/A')}\n"
            f"Air Quality: {bar_data.get('air_quality','N/A')}"
        )
        messagebox.showinfo("Bar details", info)

    def create_metric_section(self, parent, label, value, bar_width, bar_color, description) -> None:
        header = tk.Frame(parent, 
                          bg="white",
                          )
        header.pack(fill="x", padx=20, pady=(10, 5))
        
        label_widget = tk.Label(header, 
                                text=label, 
                               font=self.body_font, 
                               fg="#2d3748", 
                               bg="white",
                               )
        label_widget.pack(side="left")
        
        value_widget = tk.Label(header, 
                                text=value, 
                               font=self.small_font, 
                               fg="#a0aec0", 
                               bg="white",
                               )
        value_widget.pack(side="right")
        
        bar_bg = tk.Frame(parent, 
                          bg="#e2e8f0", 
                          height=8,
                          )
        bar_bg.pack(fill="x", padx=20, pady=(0, 5))
        bar_bg.pack_propagate(False)
        
        bar_fill = tk.Frame(bar_bg, 
                            bg=bar_color, 
                            width=bar_width,
                            )
        bar_fill.pack(side="left", fill="y")
        
        if description:  
            desc = tk.Label(parent, 
                            text=description, 
                           font=self.small_font, 
                           fg="#a0aec0", 
                           bg="white",
                           )
            desc.pack(anchor="w", padx=20, pady=(0, 15))

# Potentially remove and change to a full new View
    def open_details_window(self, bar_data):
        win = tk.Toplevel(self)
        win.title(f"{bar_data['name']} - Details")
        win.geometry("550x650")
        win.configure(bg="#f0f4f8")

        container = tk.Frame(win, bg="white", relief="solid", borderwidth=1)
        container.pack(fill="both", expand=True, padx=30, pady=30)

        header = tk.Frame(container, bg="#4da6ff", height=100)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text=bar_data['name'],
                font=tkfont.Font(family=self.font_family, size=24, weight="bold"), 
                bg="#4da6ff", fg="white").pack(pady=30)

        content = tk.Frame(container, bg="white")
        content.pack(fill="both", expand=True, padx=30, pady=30)

        self.create_detail_section(content, "📍 Location", bar_data['address'])

        status_text = f"{bar_data['status_icon']} {bar_data['status']}"
        self.create_detail_section(content, "Status", status_text, bar_data['status_color'])

        tk.Frame(content, bg="#e2e8f0", height=1).pack(fill="x", pady=20)

        traffic_text = f"{bar_data['traffic_avg']}"
        if bar_data['traffic_desc']:
            traffic_text += f"\n{bar_data['traffic_desc']}"
        self.create_detail_section(content, "👥 Traffic Flow", traffic_text)

        traffic_bar_frame = tk.Frame(content, bg="white")
        traffic_bar_frame.pack(fill="x", pady=(5, 20))
        
        traffic_bg = tk.Frame(traffic_bar_frame, bg="#e2e8f0", height=12)
        traffic_bg.pack(fill="x")
        traffic_bg.pack_propagate(False)
        
        scaled_traffic = int((bar_data['traffic_width'] / 450) * 100)
        traffic_fill = tk.Frame(traffic_bg, bg="#4da6ff")
        traffic_fill.place(relwidth=scaled_traffic/100, relheight=1)

        tk.Frame(content, bg="#e2e8f0", height=1).pack(fill="x", pady=20)

        air_text = f"{bar_data['air_quality']}"
        if bar_data['air_desc']:
            air_text += f"\n{bar_data['air_desc']}"
        self.create_detail_section(content, "🌿 Air Quality", air_text)

        air_bar_frame = tk.Frame(content, bg="white")
        air_bar_frame.pack(fill="x", pady=(5, 20))
        
        air_bg = tk.Frame(air_bar_frame, bg="#e2e8f0", height=12)
        air_bg.pack(fill="x")
        air_bg.pack_propagate(False)
        
        scaled_air = int((bar_data['air_width'] / 450) * 100)
        air_fill = tk.Frame(air_bg, bg="#10b981")
        air_fill.place(relwidth=scaled_air/100, relheight=1)

        btn_frame = tk.Frame(container, bg="white")
        btn_frame.pack(fill="x", padx=30, pady=(0, 30))
        
        tk.Button(btn_frame, text="Close", bg="#4da6ff", fg="white",
                font=tkfont.Font(family=self.font_family, size=13, weight="bold"), 
                relief="flat", cursor="hand2", pady=12, borderwidth=0, highlightthickness=0,
                activebackground="#3d96ef", activeforeground="white",
                command=win.destroy).pack(fill="x")

    def create_detail_section(self, parent, title, value, color="#2d3748") -> None:
        section = tk.Frame(parent,
                           bg="white",
                           )
        section.pack(fill="x", pady=(0, 15))

        tk.Label(section,
                 text=title,
                 font=("Segoe UI", 12, "bold"),
                 fg="#718096",
                 bg="white",
                 ).pack(anchor="w")

        tk.Label(section, 
                 text=value, 
                 font=("Segoe UI", 13), 
                 fg=color, 
                 bg="white", 
                 justify="left").pack(anchor="w", pady=(5, 0))