import tkinter as tk

from tkinter import ttkfrom view.authViews import BaseView

from typing import Dict, List

class DashboardView(BaseView):

class DashboardView(tk.Frame):    def __init__(self, root, logout_callback):

    """View: Handles the user interface"""        super().__init__(root)

            self.logout_callback = logout_callback

    def __init__(self, parent):

        super().__init__(parent)    def setup(self, username, stats, venues):

        self.parent = parent        self.clear_screen()

                

        # Colors        # Sidebar

        self.blue = '#3498db'        self._create_sidebar(username)

        self.red = '#e74c3c'        

        self.yellow = '#f1c40f'        # Main content

        self.green = '#2ecc71'        self._create_main_content(stats, venues)

            

        # Configure grid    def _create_sidebar(self, username):

        self.grid(row=0, column=0, sticky="nsew")        sidebar = tk.Frame(self.root, bg="#2c3e50", width=250)

        parent.grid_rowconfigure(0, weight=1)        sidebar.pack(side=tk.LEFT, fill=tk.Y, padx=15, pady=15)

        parent.grid_columnconfigure(0, weight=1)        sidebar.pack_propagate(False)

                

        # Create widgets        # Sidebar title

        self.create_header()        tk.Label(sidebar, text="City Council\nDashboard", font=("Arial", 16, "bold"),

        self.create_stats()                fg="white", bg="#2c3e50").pack(pady=20)

        self.create_filters()        

        self.create_bars_list()        # User info box

            user_box = tk.Frame(sidebar, bg="#34495e")

    def create_header(self):        user_box.pack(fill=tk.X, padx=10, pady=20)

        """Create header section"""        tk.Label(user_box, text=f"👤 {username}", font=("Arial", 10),

        header = tk.Frame(self, bg='#34495e', height=60)                fg="white", bg="#34495e").pack(pady=10)

        header.pack(fill=tk.X, pady=(0, 20))        

                # Logout button

        title = tk.Label(        tk.Button(sidebar, text="Logout", bg="#e74c3c", fg="white",

            header,                 font=("Arial", 10, "bold"), command=self.logout_callback).pack(

            text="City Council Dashboard",                 side=tk.BOTTOM, pady=15, padx=15, fill=tk.X)

            font=('Arial', 24, 'bold'),    

            bg='#34495e',    def _create_main_content(self, stats, venues):

            fg='white'        main = tk.Frame(self.root, bg="#ecf0f1")

        )        main.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=15, pady=15)

        title.pack(side=tk.LEFT, padx=20, pady=10)        

                # Header

        self.refresh_btn = tk.Button(        header = tk.Frame(main, bg="#89b4d8", height=60)

            header,        header.pack(fill=tk.X)

            text="🔄 Refresh Data",        header.pack_propagate(False)

            font=('Arial', 12),        tk.Label(header, text="City Council", font=("Arial", 16, "bold"),

            bg=self.blue,                fg="white", bg="#89b4d8").pack(expand=True)

            fg='white',        

            bd=0,        # Content

            padx=15,        content = tk.Frame(main, bg="white")

            pady=5        content.pack(fill=tk.BOTH, expand=True, pady=15)

        )        

        self.refresh_btn.pack(side=tk.RIGHT, padx=20, pady=10)        tk.Label(content, text="Monitor lighting and pedestrian proximity",

                    font=("Arial", 10), fg="#7f8c8d", bg="white").pack(pady=15)

    def create_stats(self):        

        """Create statistics section"""        # Statistics

        stats_frame = tk.Frame(self, bg='#2b3e50')        self._create_stats_section(content, stats)

        stats_frame.pack(fill=tk.X, padx=20, pady=(0, 20))        

                # Venue list

        self.stats_labels = {}        list_frame = tk.Frame(content, bg="white")

                list_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=10)

        # Create stat boxes        

        stats = [        for venue in venues:

            ('total', '📊 Total Venues'),            self._create_venue_card(list_frame, venue)

            ('normal', '✓ Normal'),    

            ('warnings', '⚠ Warnings'),    def _create_stats_section(self, parent, stats):

            ('alerts', '🚨 Alerts'),        stats_frame = tk.Frame(parent, bg="white")

            ('last_update', '🕒 Last Update')        stats_frame.pack(fill=tk.X, padx=30, pady=10)

        ]        

                self._create_stat_card(stats_frame, "Total", str(stats["total"]), "#2c3e50")

        for i, (key, label) in enumerate(stats):        self._create_stat_card(stats_frame, "Alerts", str(stats["alerts"]), "#e74c3c")

            box = tk.Frame(stats_frame, bg='white', padx=15, pady=10)        self._create_stat_card(stats_frame, "Warnings", str(stats["warnings"]), "#f39c12")

            box.grid(row=0, column=i, padx=5, sticky="nsew")    

                def _create_stat_card(self, parent, label, value, color):

            tk.Label(        card = tk.Frame(parent, bg="#f8f9fa")

                box,        card.pack(side=tk.LEFT, expand=True, fill=tk.BOTH, padx=5)

                text=label,        

                font=('Arial', 12),        tk.Label(card, text=label, font=("Arial", 9),

                bg='white'                fg="#7f8c8d", bg="#f8f9fa").pack(pady=(10, 5))

            ).pack()        

                    tk.Label(card, text=value, font=("Arial", 24, "bold"),

            value_label = tk.Label(                fg=color, bg="#f8f9fa").pack(pady=(0, 10))

                box,    

                text="0",    def _create_venue_card(self, parent, venue):

                font=('Arial', 16, 'bold'),        card = tk.Frame(parent, bg="#f8f9fa", relief=tk.SOLID, bd=1)

                bg='white'        card.pack(fill=tk.X, pady=5)

            )        

            value_label.pack()        # Header

                    header = tk.Frame(card, bg="#f8f9fa")

            self.stats_labels[key] = value_label        header.pack(fill=tk.X, padx=15, pady=10)

            stats_frame.grid_columnconfigure(i, weight=1)        

            tk.Label(header, text=venue["name"], font=("Arial", 11, "bold"),

    def create_filters(self):                bg="#f8f9fa").pack(side=tk.LEFT)

        """Create filter buttons"""        

        filters_frame = tk.Frame(self, bg='#2b3e50')        status_color = {"WARNING": "#fef3cd", "ALERT": "#f8d7da"}

        filters_frame.pack(fill=tk.X, padx=20, pady=(0, 20))        status_text_color = {"WARNING": "#856404", "ALERT": "#721c24"}

                

        self.filter_buttons = {}        tk.Label(header, text=f"⚠️ {venue['status']}", font=("Arial", 8),

        filters = [                bg=status_color.get(venue["status"], "#d4edda"),

            ('all', 'All Venues'),                fg=status_text_color.get(venue["status"], "#155724"),

            ('alert', 'Alerts (0)'),                padx=8, pady=2).pack(side=tk.RIGHT)

            ('warning', 'Warnings (0)')        

        ]        # Address

                tk.Label(card, text=venue["address"], font=("Arial", 9),

        for i, (key, text) in enumerate(filters):                fg="#7f8c8d", bg="#f8f9fa").pack(anchor=tk.W, padx=15)

            btn = tk.Button(        

                filters_frame,        # Light info

                text=text,        self._create_sensor_info(card, "💡 Light", f"{venue['light']}%", 

                font=('Arial', 12),                               venue['light']/100, "#89b4d8")

                bg='#e8e8e8' if key != 'all' else self.blue,        

                fg='#34495e' if key != 'all' else 'white',        # Distance info

                bd=0,        bar_color = "#e74c3c" if venue["status"] == "ALERT" else "#f39c12"

                padx=15,        self._create_sensor_info(card, "📏 Distance", f"{venue['distance']} m",

                pady=5                               min(venue['distance']/10, 1), bar_color)

            )    

            btn.grid(row=0, column=i, padx=5)    def _create_sensor_info(self, parent, label, value, progress_value, color):

            self.filter_buttons[key] = btn        frame = tk.Frame(parent, bg="#f8f9fa")

            frame.pack(fill=tk.X, padx=15, pady=10)

    def create_bars_list(self):        tk.Label(frame, text=label, bg="#f8f9fa").pack(side=tk.LEFT)

        """Create scrollable list of bars"""        tk.Label(frame, text=value, font=("Arial", 9, "bold"),

        # Create canvas for scrolling                bg="#f8f9fa").pack(side=tk.RIGHT)

        canvas = tk.Canvas(self, bg='#2b3e50', highlightthickness=0)        

        scrollbar = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)        progress = tk.Frame(parent, bg="#e0e0e0", height=6)

                progress.pack(fill=tk.X, padx=15)

        # Create frame for content        tk.Frame(progress, bg=color, height=6).place(

        self.bars_frame = tk.Frame(canvas, bg='#2b3e50')            relwidth=progress_value, relheight=1)
        self.bars_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        # Add frame to canvas
        canvas.create_window((0, 0), window=self.bars_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Pack everything
        canvas.pack(side="left", fill="both", expand=True, padx=20)
        scrollbar.pack(side="right", fill="y")
    
    def update_statistics(self, stats: Dict):
        """Update statistics display"""
        for key, value in stats.items():
            if key in self.stats_labels:
                self.stats_labels[key].config(text=str(value))
    
    def update_bars_list(self, bars: List[Dict]):
        """Update the bars list"""
        # Clear existing bars
        for widget in self.bars_frame.winfo_children():
            widget.destroy()
        
        # Add new bars
        for i, bar in enumerate(bars):
            self.create_bar_widget(i, bar)
    
    def create_bar_widget(self, index: int, bar: Dict):
        """Create a single bar widget"""
        frame = tk.Frame(
            self.bars_frame,
            bg='white',
            padx=15,
            pady=10
        )
        frame.pack(fill=tk.X, pady=5)
        
        # Status indicator
        status_color = {
            'normal': self.green,
            'warning': self.yellow,
            'alert': self.red
        }.get(bar['status'], self.blue)
        
        status = tk.Frame(frame, bg=status_color, width=5)
        status.pack(side=tk.LEFT, fill=tk.Y)
        
        # Content
        content = tk.Frame(frame, bg='white', padx=10)
        content.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Title row
        title_row = tk.Frame(content, bg='white')
        title_row.pack(fill=tk.X)
        
        tk.Label(
            title_row,
            text=bar['name'],
            font=('Arial', 14, 'bold'),
            bg='white'
        ).pack(side=tk.LEFT)
        
        tk.Label(
            title_row,
            text=f"Value: {bar['value']}",
            font=('Arial', 12),
            bg='white',
            fg='#666'
        ).pack(side=tk.RIGHT)
        
        # Info row
        info_row = tk.Frame(content, bg='white')
        info_row.pack(fill=tk.X, pady=(5, 0))
        
        tk.Label(
            info_row,
            text=f"Last Update: {bar['last_update']}",
            font=('Arial', 10),
            bg='white',
            fg='#999'
        ).pack(side=tk.LEFT)
        
        status_text = bar['status'].title()
        tk.Label(
            info_row,
            text=f"Status: {status_text}",
            font=('Arial', 10, 'bold'),
            bg='white',
            fg=status_color
        ).pack(side=tk.RIGHT)