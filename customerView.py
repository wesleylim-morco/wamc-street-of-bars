import tkinter as tk

class customerView:
    #This class creates and manages all the visual elements
    
    # Initialize the main window and layout
    def __init__(self, window):
        self.window = window  
        self.window.title("Bars Dashboard")  
        self.window.geometry("1300x800")  
        self.window.configure(bg="#f0f4f8")  
        
        # Create all the GUI components
        self.create_header() 
        self.create_subtitle() 
        self.create_content_area()  
    
    def create_header(self):
        #Create the blue header at the top
        self.header = tk.Frame(self.window, bg="#4da6ff", height=120)
        self.header.pack(fill="x", padx=40, pady=40)
        self.header.pack_propagate(False)  # Keep fixed height
        
        # "Discover" text
        discover = tk.Label(self.header, text="Discover", 
                           font=("Arial", 11), fg="white", bg="#4da6ff")
        discover.pack(anchor="w", padx=30, pady=(15, 0))
        
        # "Bars" text
        bars = tk.Label(self.header, text="Bars", 
                       font=("Arial", 28, "bold"), fg="white", bg="#4da6ff")
        bars.pack(anchor="w", padx=30)
    
    def create_subtitle(self):
        #Create the subtitle text below header
        self.subtitle = tk.Label(self.window, 
                                text="Live traffic and air quality data to plan your perfect evening",
                                font=("Arial", 12), fg="#5a6c7d", bg="#f0f4f8")
        self.subtitle.pack(pady=(0, 30))
    
    def create_content_area(self):
        #Create the main content area (left cards + right info box)
        self.content = tk.Frame(self.window, bg="#f0f4f8")
        self.content.pack(fill="both", expand=True, padx=40)
        
        # Left side for bar cards
        self.left_side = tk.Frame(self.content, bg="#f0f4f8")
        self.left_side.pack(side="left", fill="both", expand=True)
        
        # Right side for info box
        self.create_info_box()
    
    def create_info_box(self):
        # White info box
        info_box = tk.Frame(self.content, bg="white", width=320, 
                           relief="solid", borderwidth=1)
        info_box.pack(side="right", fill="y")
        info_box.pack_propagate(False)  # Keep fixed width
        
        # Title
        title = tk.Label(info_box, text="Understanding the Data", 
                        font=("Arial", 15, "bold"), fg="#2d3748", bg="white")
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
        icon_label = tk.Label(item, text=icon, font=("Arial", 16), bg="white")
        icon_label.pack(side="left", padx=(0, 10))
        
        # Text frame (for title and description)
        text_frame = tk.Frame(item, bg="white")
        text_frame.pack(side="left", fill="x", expand=True)
        
        # Title
        title_label = tk.Label(text_frame, text=title, 
                              font=("Arial", 11, "bold"), fg="#2d3748", bg="white")
        title_label.pack(anchor="w")
        
        # Description
        desc_label = tk.Label(text_frame, text=description, 
                             font=("Arial", 9), fg="#a0aec0", bg="white", justify="left")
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
                       font=("Arial", 16, "bold"), fg="#2d3748", bg="white")
        name.pack(side="left")
        
        # Status (right side)
        status = tk.Label(header, text=f"{bar_data['status_icon']} {bar_data['status']}", 
                         font=("Arial", 11), fg=bar_data['status_color'], bg="white")
        status.pack(side="right")
        
        # Address
        address = tk.Label(card, text=bar_data['address'], 
                          font=("Arial", 10), fg="#a0aec0", bg="white")
        address.pack(anchor="w", padx=20, pady=(0, 15))
        
        # Traffic Flow section
        self.create_metric_section(card, "👥 Traffic Flow", bar_data['traffic_avg'],
                                  bar_data['traffic_width'], "#4da6ff", 
                                  bar_data['traffic_desc'])
        
        # Air Quality section
        self.create_metric_section(card, "🌿 Air Quality", bar_data['air_quality'],
                                  bar_data['air_width'], "#10b981", 
                                  bar_data['air_desc'])
        
        # View Details button
        btn = tk.Button(card, text="View Details", 
                       font=("Arial", 12, "bold"), fg="white", bg="#4da6ff",
                       relief="flat", cursor="hand2", pady=12, command=command)
        btn.pack(fill="x", padx=20, pady=(10, 20))
    
    def create_metric_section(self, parent, label, value, bar_width, bar_color, description):
      
        # Header with label and value
        header = tk.Frame(parent, bg="white")
        header.pack(fill="x", padx=20, pady=(10, 5))
        
        # Label on left
        label_widget = tk.Label(header, text=label, 
                               font=("Arial", 11), fg="#2d3748", bg="white")
        label_widget.pack(side="left")
        
        # Value on right
        value_widget = tk.Label(header, text=value, 
                               font=("Arial", 10), fg="#a0aec0", bg="white")
        value_widget.pack(side="right")
        
        # Progress bar background (gray)
        bar_bg = tk.Frame(parent, bg="#e2e8f0", height=8)
        bar_bg.pack(fill="x", padx=20, pady=(0, 5))
        bar_bg.pack_propagate(False)
        
        # Progress bar fill (colored)
        bar_fill = tk.Frame(bar_bg, bg=bar_color, width=bar_width)
        bar_fill.pack(side="left", fill="y")
        
        # Description text below bar
        if description:  # Only show if there's a description
            desc = tk.Label(parent, text=description, 
                           font=("Arial", 10), fg="#a0aec0", bg="white")
            desc.pack(anchor="w", padx=20, pady=(0, 15))