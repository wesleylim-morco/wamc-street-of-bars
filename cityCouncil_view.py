import tkinter as tk
from tkinter import ttk
from tkinter import messagebox

class DashboardView(tk.Frame):
    
    #main card 
    def __init__(self, parent):
        super().__init__(parent, bg='#f8f9fd')
        self.pack(fill=tk.BOTH, expand=True)
        
        # Colors
        self.bg_primary = '#5dade2'  # Blue color for header
        self.bg_light = '#34495e'
        self.card_bg = '#ecf0f1'
        self.blue = '#0d70d5'
        self.alert_red = '#e74c3c'
        self.warning_yellow = '#f39c12'
        self.normal_green = '#27ae60'
        
        self.create_widgets()

        # Sprint 3: dashboard state and controller callback placeholders
        self.alert_status_var = tk.BooleanVar(value=False)
        self._search_command = None
        self._alerts_command = None
        self._acknowledge_command = None
        self.acknowledge_command = None

        # --- NEW: UI Elements Setup ---
        self._setup_top_bar()
        self._setup_main_dashboard()
    
    #Create UI Commponents
    def create_widgets(self):
        # Header - Blue "Smart City City Council"
        header = tk.Frame(self, bg=self.bg_primary, height=100)
        header.pack(fill=tk.X, padx=20, pady=(20, 10))
        header.pack_propagate(False)
        
        header_left = tk.Frame(header, bg=self.bg_primary)
        header_left.pack(side=tk.LEFT, padx=20, pady=15)
        
        tk.Label(
            header_left,
            text="Smart City",
            font=('Arial', 10),
            bg=self.bg_primary,
            fg='white'
        ).pack(anchor=tk.W)
        
        tk.Label(
            header_left,
            text="City Council",
            font=('Arial', 18, 'bold'),
            bg=self.bg_primary,
            fg='white'
        ).pack(anchor=tk.W)
        
        # Main content area
        content = tk.Frame(self, bg='#f8f9fd')
        content.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Info text
        info_frame = tk.Frame(content, bg=self.card_bg)
        info_frame.pack(fill=tk.X, pady=(0, 20))

        tk.Label(
            info_frame,
            text="Monitor lighting levels, pedestrian proximity, and venue status across the district",
            font=('Arial', 11),
            bg=self.card_bg,
            fg='#34495e',
            pady=15
        ).pack()
        
        # Statistics cards with spacing matching bg
        stats_frame = tk.Frame(content, bg='#f8f9fd')
        stats_frame.pack(fill=tk.X, pady=(0, 20))
        
        self.stat_cards = {}
        stats = [
            ('Total Bars', 'total', '#95a5a6'),
            ('Alerts', 'alerts', self.alert_red),
            ('Warnings', 'warnings', self.warning_yellow),
            ('Normal', 'normal', self.normal_green)
        ]
        
        for i, (label, key, color) in enumerate(stats):
            card = self.create_stat_card(stats_frame, label, '0', color)
            card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10 if i < 3 else 0))
            self.stat_cards[key] = card
        
        # Bottom section
        bottom = tk.Frame(content, bg='#f8f9fd')
        bottom.pack(fill=tk.BOTH, expand=True)
        
        # Left: Bars list
        left_panel = tk.Frame(bottom, bg=self.card_bg)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        # Filter buttons
        filter_frame = tk.Frame(left_panel, bg=self.card_bg)
        filter_frame.pack(fill=tk.X, padx=15, pady=15)
        
        self.filter_buttons = {}
        filters = [('All Bars', 'all'), ('Alerts (1)', 'alert'), ('Warnings (3)', 'warning')]
        
        for label, key in filters:
            btn = tk.Button(
                filter_frame,
                text=label,
                font=('Arial', 9),
                relief=tk.FLAT,
                cursor='hand2'
            )
            btn.pack(side=tk.LEFT, padx=(0, 8))
            self.filter_buttons[key] = btn
        
        # Scrollable bars list
        self.bars_canvas = tk.Canvas(left_panel, bg=self.card_bg, highlightthickness=0)
        scrollbar = ttk.Scrollbar(left_panel, orient=tk.VERTICAL, command=self.bars_canvas.yview)
        self.bars_frame = tk.Frame(self.bars_canvas, bg=self.card_bg)
        
        self.bars_frame.bind(
            "<Configure>",
            lambda e: self.bars_canvas.configure(scrollregion=self.bars_canvas.bbox("all"))
        )
        
        self.bars_canvas.create_window((0, 0), window=self.bars_frame, anchor=tk.NW)
        self.bars_canvas.configure(yscrollcommand=scrollbar.set)
        
        self.bars_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=15, pady=(0, 15))
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Right: Thresholds
        right_panel = tk.Frame(bottom, bg=self.card_bg, width=300)
        right_panel.pack(side=tk.RIGHT, fill=tk.Y)
        right_panel.pack_propagate(False)
        
        tk.Label(
            right_panel,
            text="Signals & Thresholds",
            font=('Arial', 12, 'bold'),
            bg=self.card_bg,
            fg='#2c3e50'
        ).pack(pady=15, padx=15, anchor=tk.W)
        
        # LDR threshold
        self.create_threshold_item(
            right_panel,
            "💡 LDR (Light Level %)",
            "0–39 Low; 40–69 Medium; 70–100 High"
        )
        
        # Distance threshold
        self.create_threshold_item(
            right_panel,
            "📏 Distance (m)",
            "<2 Critical; <4 Moderate; >4 Safe"
        )
        
        # Status indicators
        status_frame = tk.Frame(right_panel, bg=self.card_bg)
        status_frame.pack(fill=tk.X, padx=15, pady=10)
        
        tk.Label(
            status_frame,
            text="🚦 Status",
            font=('Arial', 10, 'bold'),
            bg=self.card_bg,
            fg='#2c3e50'
        ).pack(anchor=tk.W, pady=(0, 8))
        
        statuses = [
            ('● Normal', self.normal_green),
            ('● Warning', self.warning_yellow),
            ('● Alert', self.alert_red)
        ]
        
        for text, color in statuses:
            tk.Label(
                status_frame,
                text=text,
                font=('Arial', 9),
                bg=self.card_bg,
                fg=color
            ).pack(anchor=tk.W, pady=2)
        
        # Refresh button
        self.refresh_btn = tk.Button(
            right_panel,
            text="🔄 Refresh Data",
            font=('Arial', 10, 'bold'),
            bg=self.blue,
            fg='white',
            relief=tk.FLAT,
            cursor='hand2',
            pady=10
        )
        self.refresh_btn.pack(fill=tk.X, padx=15, pady=15, side=tk.BOTTOM)

        self.weekly_report_button = tk.Button(
            header,
            text="📊 Weekly Report",
            font=('Arial', 11, 'bold'),
            bg="#27ae60",  # Green color
            fg="white",
            relief=tk.FLAT,
            padx=12,
            pady=8,
            cursor="hand2",
            activebackground="#229954",
            activeforeground="white"
        )
        self.weekly_report_button.pack(side=tk.RIGHT, padx=10, pady=25)
    
    #Statistics card
    def create_stat_card(self, parent, label, value, color):
        card = tk.Frame(parent, bg='white', relief=tk.FLAT)
        
        tk.Label(
            card,
            text=label,
            font=('Arial', 9),
            bg='white',
            fg='#7f8c8d'
        ).pack(pady=(15, 5))
        
        value_label = tk.Label(
            card,
            text=value,
            font=('Arial', 24, 'bold'),
            bg='white',
            fg=color
        )
        value_label.pack(pady=(0, 15))
        
        # Store reference to value label for updates
        card.value_label = value_label
        
        return card
    
    def create_threshold_item(self, parent, title, description):
        #Create a threshold information item
        frame = tk.Frame(parent, bg=self.card_bg)
        frame.pack(fill=tk.X, padx=15, pady=8)
        
        tk.Label(
            frame,
            text=title,
            font=('Arial', 10, 'bold'),
            bg=self.card_bg,
            fg='#2c3e50'
        ).pack(anchor=tk.W)
        
        tk.Label(
            frame,
            text=description,
            font=('Arial', 8),
            bg=self.card_bg,
            fg='#7f8c8d',
            wraplength=250,
            justify=tk.LEFT
        ).pack(anchor=tk.W, pady=(2, 0))
    
    def create_bar_card(self, parent, bar_data):
        #Create a bar venue card
        status_colors = {
            'alert': self.alert_red,
            'warning': self.warning_yellow,
            'normal': self.normal_green
        }
        
        status = bar_data.get('status', 'normal')
        
        card = tk.Frame(parent, bg='white', relief=tk.SOLID, borderwidth=1)
        card.pack(fill=tk.X, pady=5)
        
        # Header with name and status badge
        header = tk.Frame(card, bg='white')
        header.pack(fill=tk.X, padx=15, pady=(12, 8))
        
        tk.Label(
            header,
            text=bar_data.get('name', 'Unknown'),
            font=('Arial', 11, 'bold'),
            bg='white',
            fg='#2c3e50'
        ).pack(side=tk.LEFT)
        
        badge_bg = '#fff3cd' if status == 'warning' else ('#f8d7da' if status == 'alert' else '#d4edda')
        
        status_badge = tk.Label(
            header,
            text=f"⚠ {status.upper()}" if status != 'normal' else "✓ NORMAL",
            font=('Arial', 8, 'bold'),
            bg=badge_bg,
            fg=status_colors.get(status, self.normal_green),
            padx=8,
            pady=3
        )
        status_badge.pack(side=tk.RIGHT)
        
        # Address
        tk.Label(
            card,
            text=bar_data.get('address', 'No address'),
            font=('Arial', 9),
            bg='white',
            fg='#7f8c8d'
        ).pack(anchor=tk.W, padx=15, pady=(0, 10))
        
        # Light sensor
        light_level = bar_data.get('light_level', 0)
        sensor_frame = tk.Frame(card, bg='white')
        sensor_frame.pack(fill=tk.X, padx=15, pady=5)
        
        tk.Label(
            sensor_frame,
            text="💡 Light Sensor",
            font=('Arial', 9),
            bg='white',
            fg='#34495e'
        ).pack(side=tk.LEFT)
        
        tk.Label(
            sensor_frame,
            text=f"{light_level}%",
            font=('Arial', 9, 'bold'),
            bg='white',
            fg='#34495e'
        ).pack(side=tk.RIGHT)
        
        # Progress bar
        progress_frame = tk.Frame(card, bg='white')
        progress_frame.pack(fill=tk.X, padx=15, pady=(2, 8))
        
        progress_canvas = tk.Canvas(progress_frame, height=8, bg='#ecf0f1', highlightthickness=0)
        progress_canvas.pack(fill=tk.X)
        
        def draw_progress(event=None):
            canvas_width = progress_canvas.winfo_width()
            if canvas_width > 1:
                bar_width = (light_level / 100) * canvas_width
                progress_canvas.delete("all")
                progress_canvas.create_rectangle(0, 0, canvas_width, 8, fill='#ecf0f1', outline='')
                progress_canvas.create_rectangle(0, 0, bar_width, 8, fill=self.blue, outline='')
        
        progress_canvas.bind('<Configure>', draw_progress)
        self.after(100, draw_progress)
        
        level_category = "High" if light_level >= 70 else ("Medium" if light_level >= 40 else "Low")
        level_text = tk.Label(
            card,
            text=f"Level: {level_category} · Just now",
            font=('Arial', 8),
            bg='white',
            fg='#7f8c8d'
        )
        level_text.pack(anchor=tk.W, padx=15, pady=(0, 8))
        
        # Distance
        distance = bar_data.get('distance', 0)
        dist_frame = tk.Frame(card, bg='white')
        dist_frame.pack(fill=tk.X, padx=15, pady=5)
        
        tk.Label(
            dist_frame,
            text="📏 Distance",
            font=('Arial', 9),
            bg='white',
            fg='#34495e'
        ).pack(side=tk.LEFT)
        
        tk.Label(
            dist_frame,
            text=f"{distance} m",
            font=('Arial', 9, 'bold'),
            bg='white',
            fg='#34495e'
        ).pack(side=tk.RIGHT)
        
        # Distance bar
        dist_bar_frame = tk.Frame(card, bg='white')
        dist_bar_frame.pack(fill=tk.X, padx=15, pady=(2, 8))
        
        dist_canvas = tk.Canvas(dist_bar_frame, height=8, bg='#ecf0f1', highlightthickness=0)
        dist_canvas.pack(fill=tk.X)
        
        def draw_distance(event=None):
            canvas_width = dist_canvas.winfo_width()
            if canvas_width > 1:
                dist_width = min((distance / 5) * canvas_width, canvas_width)
                dist_canvas.delete("all")
                dist_canvas.create_rectangle(0, 0, canvas_width, 8, fill='#ecf0f1', outline='')
                dist_canvas.create_rectangle(0, 0, dist_width, 8, fill='#3498db', outline='')
        
        dist_canvas.bind('<Configure>', draw_distance)
        self.after(100, draw_distance)
        
        dist_category = "Critical" if distance < 2 else ("Moderate" if distance < 4 else "Safe")
        status_text = tk.Label(
            card,
            text=f"Status: {dist_category} · Just now",
            font=('Arial', 8),
            bg='white',
            fg='#7f8c8d'
        )
        status_text.pack(anchor=tk.W, padx=15, pady=(0, 12))
        
        return card
    
        #Update statistics cards
    def update_statistics(self, stats):
        self.stat_cards['total'].value_label.config(text=str(stats.get('total', 0)))
        self.stat_cards['alerts'].value_label.config(text=str(stats.get('alerts', 0)))
        self.stat_cards['warnings'].value_label.config(text=str(stats.get('warnings', 0)))
        self.stat_cards['normal'].value_label.config(text=str(stats.get('normal', 0)))
    
    #update bars list
    def update_bars_list(self, bars, error_message=None):
        """Update the bars list"""
        # Clear existing bars
        for widget in self.bars_frame.winfo_children():
            widget.destroy()
        
        if error_message:
            error_frame = tk.Frame(self.bars_frame, bg='#f8d7da', pady=20)
            error_frame.pack(fill=tk.X, pady=5)
            
            tk.Label(
                error_frame,
                text="⚠️ " + error_message,
                font=('Arial', 12),
                bg='#f8d7da',
                fg='#721c24',
                wraplength=500,
                justify=tk.CENTER
            ).pack(padx=20)
            return
        
        # Add new bars
        for bar in bars:
            self.create_bar_card(self.bars_frame, bar)

    #Sprint 3
    def _setup_top_bar(self):
        """Creates the search bar and alerts button at the top right."""
        top_frame = tk.Frame(self, bg='lightgray')
        top_frame.pack(fill='x', padx=10, pady=5)
        
        # Spacer on the left to push elements right
        tk.Label(top_frame, text="", bg='lightgray').pack(side='left', expand=True) 

        # 1. Search Icon/Input (Placeholder)
        search_frame = tk.Frame(top_frame, bg='lightgray')
        search_frame.pack(side='right', padx=10)
        
        # Search Icon (using a text placeholder for a real icon)
        tk.Label(search_frame, text="🔍", font=('Arial', 14)).pack(side='left')
        
        self.search_entry = tk.Entry(search_frame, width=20)
        self.search_entry.pack(side='left', padx=5)
        # Bind <Return> key (Enter) to trigger the search via the callback set by controller
        def _on_search(event=None):
            cmd = getattr(self, '_search_command', None)
            if callable(cmd):
                cmd(self.search_entry.get())
        self.search_entry.bind('<Return>', _on_search)

        # 2. Alerts Button
        self.alerts_button = tk.Button(
            top_frame,
            text="🚨 Alerts (0)",
            command=lambda: (self._alerts_command() if callable(getattr(self, '_alerts_command', None)) else None),
            bg='white',
            fg='black'
        )
        self.alerts_button.pack(side='right', padx=10)
        
    def _setup_main_dashboard(self):
        """Sets up the main area and status indicator."""
        # The main display area (where the bars data is shown)
        self.main_dashboard_frame = tk.Frame(self, bg='white', relief='sunken', bd=2)
        self.main_dashboard_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        # Example of a key indicator that changes color
        self.status_label = tk.Label(
            self.main_dashboard_frame, 
            text="SYSTEM STATUS: NORMAL", 
            font=('Arial', 16, 'bold'),
            bg='green',
            fg='white',
            pady=10
        )
        self.status_label.pack(fill='x', padx=20, pady=20)
        
        # ... (Your existing code to display bar data, e.g., a Listbox, Canvas, or Matplotlib charts) ...


    # --- NEW: Controller Binding Methods ---
    def set_search_command(self, command):
        """Binds the search entry to the controller method."""
        # Store the search callback; the entry's <Return> handler will call this
        self._search_command = command
        return None
        
    def set_alerts_command(self, command):
        """Binds the alerts button to the controller method."""
        self._alerts_command = command
        # Update button with provided command immediately
        try:
            self.alerts_button.config(command=command)
        except Exception:
            pass

    def set_popup_ack_command(self, command):
        """Saves the acknowledgment command for the pop-up."""
        self.acknowledge_command = command
        self._acknowledge_command = command
        
        
    # --- NEW: Alert Handling Methods ---
    def set_alert_status(self, is_alert_active):
        """
        Changes the color and text of the main dashboard status indicator.
        """
        self.alert_status_var.set(is_alert_active)
        if is_alert_active:
            # Change the main background or a key element color
            self.status_label.config(text="SYSTEM STATUS: ALERT! 🚨", bg='red')
            self.alerts_button.config(text="🚨 Alerts (NEW)", bg='yellow', fg='red')
        else:
            self.status_label.config(text="SYSTEM STATUS: NORMAL", bg='green')
            self.alerts_button.config(text="🚨 Alerts (0)", bg='white', fg='black')
        
    def display_central_popup_alert(self, alert_data):
        """
        Displays a central, modal pop-up window for immediate, critical alerts.
        """
        # Prevent multiple popups
        if hasattr(self, 'popup_window') and self.popup_window.winfo_exists():
            return 
            
        self.popup_window = tk.Toplevel(self)
        self.popup_window.title("CRITICAL ALERT")
        # Center the window on the screen
        self.popup_window.geometry(f"400x200+{self.winfo_x() + 100}+{self.winfo_y() + 100}")
        self.popup_window.grab_set() # Makes it modal
        
        # Display content
        tk.Label(self.popup_window, text="IMMEDIATE ATTENTION REQUIRED!", font=('Arial', 14, 'bold'), fg='red').pack(pady=10)
        tk.Label(self.popup_window, text=f"Location: {alert_data['location']}").pack()
        tk.Label(self.popup_window, text=f"Type: {alert_data['type']}").pack()
        tk.Label(self.popup_window, text=f"Value: {alert_data['value']}").pack()
        
        # Acknowledge button
        tk.Button(
            self.popup_window, 
            text="ACKNOWLEDGE & CLEAR ALERT", 
            command=lambda: self.acknowledge_command(alert_data['id']),
            bg='red', 
            fg='white', 
            font=('Arial', 10, 'bold')
        ).pack(pady=15)
        
    def hide_central_popup_alert(self):
        """Closes the central pop-up."""
        if hasattr(self, 'popup_window') and self.popup_window.winfo_exists():
            self.popup_window.grab_release()
            self.popup_window.destroy()

    def display_alerts_window(self, alerts):
        """Displays a simple list of all active alerts (for the Alerts Button)."""
        alert_list = "\n".join([
            f"- {a['location']}: {a['type']} ({a['value']})" 
            for a in alerts
        ])
        messagebox.showinfo(
            "Active Alerts", 
            f"Total Active Alerts: {len(alerts)}\n\n{alert_list}"
        )

    def display_no_alerts_message(self):
        """Displays a message when the user checks for alerts and none are active."""
        messagebox.showinfo("No Active Alerts", "All systems are currently within safe limits. No active alerts.")

    # ... (Your existing methods for updating the dashboard, e.g., update_dashboard_data) ...