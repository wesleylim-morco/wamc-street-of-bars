import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox

class customerView:


    def __init__(self, window):
        self.window = window  
        self.window.title("Bars Dashboard")  
        self.window.geometry("1300x800")  
        self.window.configure(bg="#f0f4f8")  
        
        # Set up custom fonts
        self.setup_fonts()
        
        # Create all the GUI components
        self.create_header() 
        self.create_subtitle() 
        self.create_scrollable_content_area()

    def show_air_quality_notification(self, bar_name, air_value):
        """
        Show a pop-up warning when air quality crosses the threshold.
        Triggered by the controller when AQI >= 80.
        """
        messagebox.showwarning(
            "Air Quality Alert",
            f"Air quality at {bar_name} is {air_value} AQI.\n"
            "Conditions are poor, consider taking precautions."
        )
    
    def setup_fonts(self):
    
        font_families = ["Helvetica", "Segoe UI", "Arial", "sans-serif"]
        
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
    
    def create_header(self):
        #Create the blue header at the top
        self.header = tk.Frame(self.window, bg="#4da6ff", height=120)
        self.header.pack(fill="x", padx=40, pady=40)
        self.header.pack_propagate(False)  
        
        # "Discover" text
        discover = tk.Label(self.header, text="Discover", 
                           font=self.body_font, fg="white", bg="#4da6ff")
        discover.pack(anchor="w", padx=30, pady=(15, 0))
        
        # "Bars" text
        bars = tk.Label(self.header, text="Bars", 
                       font=self.title_font, fg="white", bg="#4da6ff")
        bars.pack(anchor="w", padx=30)
    
    def create_subtitle(self):
        #Create the subtitle text below header in a white box
        subtitle_frame = tk.Frame(self.window, bg="white", relief="solid", borderwidth=1)
        subtitle_frame.pack(fill="x", padx=40, pady=(0, 30))
        
        self.subtitle = tk.Label(subtitle_frame, 
                                text="Live traffic and air quality data to plan your perfect evening",
                                font=self.subtitle_font, fg="#5a6c7d", bg="white")
        self.subtitle.pack(pady=20, padx=30)
    
    def create_scrollable_content_area(self):
        #Create the main scrollable content area
        container = tk.Frame(self.window, bg="#f0f4f8")
        container.pack(fill="both", expand=True, padx=40, pady=(0, 40))
        
        # Canvas for scrolling
        self.canvas = tk.Canvas(container, bg="#f0f4f8", highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True)
        
        # Scrollbar
        scrollbar = tk.Scrollbar(container, orient="vertical", command=self.canvas.yview)
        scrollbar.pack(side="right", fill="y")
        
        # Configure canvas
        self.canvas.configure(yscrollcommand=scrollbar.set)
        
        # Frame inside canvas to hold content
        self.content = tk.Frame(self.canvas, bg="#f0f4f8")
        self.canvas_window = self.canvas.create_window((0, 0), window=self.content, anchor="nw")
        
        # Left side for bar cards
        self.left_side = tk.Frame(self.content, bg="#f0f4f8")
        self.left_side.pack(side="left", fill="both", expand=True)
        
        # Right side for info box
        self.create_info_box()
        
        # Update scroll region when content changes
        self.content.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        
        # Bind canvas width to content frame
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        
        # Enable mousewheel scrolling
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
    
    def _on_canvas_configure(self, event):
        # Make the content frame fill the canvas width
        self.canvas.itemconfig(self.canvas_window, width=event.width)
    
    def _on_mousewheel(self, event):
        # Scroll with mouse wheel
        self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    
    def create_info_box(self):
        # White info box
        info_box = tk.Frame(self.content, bg="white", width=320, 
                           relief="solid", borderwidth=1)
        info_box.pack(side="right", fill="y")
        info_box.pack_propagate(False) 
        
        # Title
        title = tk.Label(info_box, text="Understanding the Data", 
                        font=tkfont.Font(family=self.font_family, size=15, weight="bold"), 
                        fg="#2d3748", bg="white")
        title.pack(anchor="w", padx=20, pady=(25, 20))
        
        # Traffic Flow info
        self.create_info_item(info_box, "👥", "Traffic Flow", 
                             "Distance proxy from sensors indicates\ncrowd density")
        
        # Air Quality info
        self.create_info_item(info_box, "🌿", "Air Quality Index", 
                             "0-50 Good, 51-100 Moderate, 100+ Poor")
    
    def create_info_item(self, parent, icon, title, description):
        # Frame for this info item
        item = tk.Frame(parent, bg="white")
        item.pack(fill="x", padx=20, pady=(0, 20))
        
        # Icon
        icon_label = tk.Label(item, text=icon, font=tkfont.Font(family=self.font_family, size=16), bg="white")
        icon_label.pack(side="left", padx=(0, 10))
        
        # Text frame (for title and description)
        text_frame = tk.Frame(item, bg="white")
        text_frame.pack(side="left", fill="x", expand=True)
        
        # Title
        title_label = tk.Label(text_frame, text=title, 
                              font=self.body_font, fg="#2d3748", bg="white")
        title_label.pack(anchor="w")
        
        # Description
        desc_label = tk.Label(text_frame, text=description, 
                             font=self.small_font, fg="#a0aec0", bg="white", justify="left")
        desc_label.pack(anchor="w")
    
    def create_bar_card(self, bar_data, command):
    
        # Main card frame
        card = tk.Frame(self.left_side, bg="white", relief="solid", borderwidth=1)
        card.pack(fill="x", pady=(0, 20), padx=(0, 20))
        
        # Header: name and status
        header = tk.Frame(card, bg="white")
        header.pack(fill="x", padx=20, pady=(20, 5))
        
        # Bar name (left side)
        name = tk.Label(header, text=bar_data['name'], 
                       font=self.header_font, fg="#2d3748", bg="white")
        name.pack(side="left")
        
        # Status (right side)
        status = tk.Label(header, text=f"{bar_data['status_icon']} {bar_data['status']}", 
                         font=self.body_font, fg=bar_data['status_color'], bg="white")
        status.pack(side="right")
        
        # Address
        address = tk.Label(card, text=bar_data['address'], 
                          font=self.small_font, fg="#a0aec0", bg="white")
        address.pack(anchor="w", padx=20, pady=(0, 15))
        
        # Traffic Flow section
        self.create_metric_section(card, "👥 Traffic Flow", bar_data['traffic_avg'],
                                  bar_data['traffic_width'], "#4da6ff", 
                                  bar_data['traffic_desc'])
        
        # Air Quality section
        self.create_metric_section(card, "🌿 Air Quality", bar_data['air_quality'],
                                  bar_data['air_width'], "#10b981", 
                                  bar_data['air_desc'])
        
        # View Details button Blue background with white text
        btn = tk.Button(card, text="View Details", 
                       font=self.button_font, fg="white", bg="#4da6ff",
                       relief="flat", cursor="hand2", pady=12, 
                       activebackground="#3d96ef", activeforeground="white",
                       borderwidth=0, highlightthickness=0,
                       command=command)
        btn.pack(fill="x", padx=20, pady=(10, 20))
    
    def create_metric_section(self, parent, label, value, bar_width, bar_color, description):
      
        # Header with label and value
        header = tk.Frame(parent, bg="white")
        header.pack(fill="x", padx=20, pady=(10, 5))
        
        # Label on left
        label_widget = tk.Label(header, text=label, 
                               font=self.body_font, fg="#2d3748", bg="white")
        label_widget.pack(side="left")
        
        # Value on right
        value_widget = tk.Label(header, text=value, 
                               font=self.small_font, fg="#a0aec0", bg="white")
        value_widget.pack(side="right")
        
        # Progress bar background (gray)
        bar_bg = tk.Frame(parent, bg="#e2e8f0", height=8)
        bar_bg.pack(fill="x", padx=20, pady=(0, 5))
        bar_bg.pack_propagate(False)
        
        # Progress bar fill (colored)
        bar_fill = tk.Frame(bar_bg, bg=bar_color, width=bar_width)
        bar_fill.pack(side="left", fill="y")
        
        # Description text below bar
        if description:  
            desc = tk.Label(parent, text=description, 
                           font=self.small_font, fg="#a0aec0", bg="white")
            desc.pack(anchor="w", padx=20, pady=(0, 15))

    def open_details_window(self, bar_data):
        win = tk.Toplevel(self.window)
        win.title(f"{bar_data['name']} - Details")
        win.geometry("550x650")
        win.configure(bg="#f0f4f8")

        # Main container
        container = tk.Frame(win, bg="white", relief="solid", borderwidth=1)
        container.pack(fill="both", expand=True, padx=30, pady=30)

        # Header with bar name
        header = tk.Frame(container, bg="#4da6ff", height=100)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        tk.Label(header, text=bar_data['name'],
                font=tkfont.Font(family=self.font_family, size=24, weight="bold"), 
                bg="#4da6ff", fg="white").pack(pady=30)

        # Content area
        content = tk.Frame(container, bg="white")
        content.pack(fill="both", expand=True, padx=30, pady=30)

        # Location section
        self.create_detail_section(content, "📍 Location", bar_data['address'])

        # Status section
        status_text = f"{bar_data['status_icon']} {bar_data['status']}"
        self.create_detail_section(content, "Status", status_text, bar_data['status_color'])

        # Divider
        tk.Frame(content, bg="#e2e8f0", height=1).pack(fill="x", pady=20)

        # Traffic Flow section
        traffic_text = f"{bar_data['traffic_avg']}"
        if bar_data['traffic_desc']:
            traffic_text += f"\n{bar_data['traffic_desc']}"
        self.create_detail_section(content, "👥 Traffic Flow", traffic_text)

        # Traffic bar visualization
        traffic_bar_frame = tk.Frame(content, bg="white")
        traffic_bar_frame.pack(fill="x", pady=(5, 20))
        
        traffic_bg = tk.Frame(traffic_bar_frame, bg="#e2e8f0", height=12)
        traffic_bg.pack(fill="x")
        traffic_bg.pack_propagate(False)
        
        # Scale the width for the detail view (max 450 in original)
        scaled_traffic = int((bar_data['traffic_width'] / 450) * 100)
        traffic_fill = tk.Frame(traffic_bg, bg="#4da6ff")
        traffic_fill.place(relwidth=scaled_traffic/100, relheight=1)

        # Divider
        tk.Frame(content, bg="#e2e8f0", height=1).pack(fill="x", pady=20)

        # Air Quality section
        air_text = f"{bar_data['air_quality']}"
        if bar_data['air_desc']:
            air_text += f"\n{bar_data['air_desc']}"
        self.create_detail_section(content, "🌿 Air Quality", air_text)

        # Air quality bar visualization
        air_bar_frame = tk.Frame(content, bg="white")
        air_bar_frame.pack(fill="x", pady=(5, 20))
        
        air_bg = tk.Frame(air_bar_frame, bg="#e2e8f0", height=12)
        air_bg.pack(fill="x")
        air_bg.pack_propagate(False)
        
        # Scale the width for the detail view (max 450 in original)
        scaled_air = int((bar_data['air_width'] / 450) * 100)
        air_fill = tk.Frame(air_bg, bg="#10b981")
        air_fill.place(relwidth=scaled_air/100, relheight=1)

        # Close button
        btn_frame = tk.Frame(container, bg="white")
        btn_frame.pack(fill="x", padx=30, pady=(0, 30))
        
        tk.Button(btn_frame, text="Close", bg="#4da6ff", fg="white",
                font=tkfont.Font(family=self.font_family, size=13, weight="bold"), 
                relief="flat", cursor="hand2", pady=12, borderwidth=0, highlightthickness=0,
                activebackground="#3d96ef", activeforeground="white",
                command=win.destroy).pack(fill="x")
    
    def create_detail_section(self, parent, title, value, color="#2d3748"):
        section = tk.Frame(parent, bg="white")
        section.pack(fill="x", pady=(0, 15))
        
        # Title
        tk.Label(section, text=title, 
                font=("Segoe UI", 12, "bold"), fg="#718096", bg="white").pack(anchor="w")
        
        # Value
        tk.Label(section, text=value, 
                font=("Segoe UI", 13), fg=color, bg="white", justify="left").pack(anchor="w", pady=(5, 0))