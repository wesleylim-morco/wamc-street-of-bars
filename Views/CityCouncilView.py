import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from typing import Dict

class CityCouncilView(tk.Frame):
    def __init__(self, master: tk.Misc, controller):
        super().__init__(master, bg="white")

        self.controller = controller

        self.bg_primary = '#5dade2'
        self.card_bg = '#ecf0f1'
        self.blue = '#0d70d5'
        
        self.alert_red = '#e74c3c'
        self.warning_yellow = '#f39c12'
        self.normal_green = '#27ae60'

        self.stat_cards = {}
        self.filter_buttons = {}
        self.threshold_labels = {}
        self._alerts_command = None
        
        self._create_widgets()
    
    def refresh(self):
        """Load and display CC_barsData.json when view is shown."""
        user = getattr(self.controller.model, "current_user", None)
        if user is not None:
            self.welcome_label.config(
                text=f"Hello Dear {user.role.title()} {user.name}"
            )
        else:
            self.welcome_label.config(text="Hello Dear Guest")
        try:
            bars = self.controller.model.load_city_bars()
            stats = {
                'total': len(bars),
                'alerts': sum(1 for b in bars if b.get('status') == 'alert'),
                'warnings': sum(1 for b in bars if b.get('status') == 'warning')
            }
            self.update_bars_list(bars)
            self.update_statistics(stats)
        except Exception as e:
            self.update_bars_list([], error_message=f"Failed to load CC_barsData.json: {str(e)}")
    
    def _create_widgets(self):
        """Create all dashboard widgets, styled like the second version"""
        
        # Header (styled like second batch)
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

        # Welcome label 
        self.welcome_label = tk.Label(
            header_left,
            text="Hello Dear Guest",
            font=('Arial', 11, 'bold'),
            bg=self.bg_primary,
            fg='#eaf2f8'
        )
        self.welcome_label.pack(anchor=tk.W, pady=(6, 0))


        self.map_button = tk.Button(
            header,
            text="Crowdedness Map",
            font=('Arial', 11, 'bold'),
            bg="#1e88e5",
            fg="white",
            relief=tk.FLAT,
            padx=12,
            pady=8,
            cursor="hand2",
            activebackground="#1669c1",
            activeforeground="white",
            command=(self.controller.open_map if hasattr(self.controller, 'open_map') else None),
        )
        self.map_button.pack(side=tk.RIGHT, padx=25, pady=25)

        # Main content area
        content = tk.Frame(self, bg='#f8f9fd')
        content.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        # Info text (pure styling / UX, no functional change)
        info_frame = tk.Frame(content, bg=self.card_bg)
        info_frame.pack(fill=tk.X, pady=(0, 20))
        
        tk.Label(
            info_frame,
            text="Monitor occupancy, noise, lighting levels, and distancing across all registered venues.",
            font=('Arial', 11),
            bg=self.card_bg,
            fg='#34495e',
            pady=15
        ).pack()

        # Statistics cards row (styled like second batch)
        stats_frame = tk.Frame(content, bg='#f8f9fd')
        stats_frame.pack(fill=tk.X, pady=(0, 20))
        
        stats = [
            ('Total Bars', 'total'),
            ('Alerts', 'alerts'),
            ('Warnings', 'warnings')
        ]
        
        for i, (label, key) in enumerate(stats):
            card = self.create_stat_card(stats_frame, label)
            card.pack(
                side=tk.LEFT,
                fill=tk.BOTH,
                expand=True,
                padx=(0, 10 if i < len(stats) - 1 else 0)
            )
            self.stat_cards[key] = card
        
        # Bottom section: left (bars) + right (thresholds)
        bottom = tk.Frame(content, bg='#f8f9fd')
        bottom.pack(fill=tk.BOTH, expand=True)
        
        # Left panel: bars list + filters
        left_panel = tk.Frame(bottom, bg=self.card_bg)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        # Filter buttons row (styled)
        filter_frame = tk.Frame(left_panel, bg=self.card_bg)
        filter_frame.pack(fill=tk.X, padx=15, pady=15)
        
        filters = [
            ('All Bars', 'all'),
            ('Alerts (0)', 'alert'),
            ('Warnings (0)', 'warning'),
        ]
        
        for label, key in filters:
            btn = tk.Button(
                filter_frame,
                text=label,
                font=('Arial', 9),
                relief=tk.FLAT,
                cursor='hand2',
                bg=self.card_bg,
                fg='#34495e',
                activebackground=self.card_bg
            )
            btn.pack(side=tk.LEFT, padx=(0, 8))
            self.filter_buttons[key] = btn
        
        # Scrollable bars list (styled container)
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
        
        # Right panel: thresholds / legends (but keep original functionality)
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
        
        thresholds_frame = tk.Frame(right_panel, bg=self.card_bg)
        thresholds_frame.pack(fill='both', expand=True, padx=5, pady=(0, 5))
        
        # Occupancy legend
        occ_frame = tk.Frame(thresholds_frame, bg=self.card_bg)
        occ_frame.pack(fill='x', pady=5)
        tk.Label(
            occ_frame,
            text="👥 Occupancy",
            bg=self.card_bg,
            fg='#2c3e50',
            font=('Arial', 10, 'bold')
        ).pack(anchor='w')
        self.create_threshold_item(occ_frame, "Low", "0–40%", "#d4edda")
        self.create_threshold_item(occ_frame, "Medium", "40–70%", "#fff3cd")
        self.create_threshold_item(occ_frame, "High", ">70%", "#f8d7da")
        
        # Noise legend
        noise_frame = tk.Frame(thresholds_frame, bg=self.card_bg)
        noise_frame.pack(fill='x', pady=5)
        tk.Label(
            noise_frame,
            text="🔊 Noise Level",
            bg=self.card_bg,
            fg='#2c3e50',
            font=('Arial', 10, 'bold')
        ).pack(anchor='w')
        self.create_threshold_item(noise_frame, "Low", "<40 dB", "#d4edda")
        self.create_threshold_item(noise_frame, "Medium", "40–70 dB", "#fff3cd")
        self.create_threshold_item(noise_frame, "High", ">70 dB", "#f8d7da")
        
        # Light level legend
        light_frame = tk.Frame(thresholds_frame, bg=self.card_bg)
        light_frame.pack(fill='x', pady=5)
        tk.Label(
            light_frame,
            text="💡 Light Level",
            bg=self.card_bg,
            fg='#2c3e50',
            font=('Arial', 10, 'bold')
        ).pack(anchor='w')
        self.create_threshold_item(light_frame, "Low", "<40", "#d4edda")
        self.create_threshold_item(light_frame, "Medium", "40–70", "#fff3cd")
        self.create_threshold_item(light_frame, "High", ">70", "#f8d7da")
        
        # Distance legend
        dist_frame = tk.Frame(thresholds_frame, bg=self.card_bg)
        dist_frame.pack(fill='x', pady=5)
        tk.Label(
            dist_frame,
            text="📏 Distance",
            bg=self.card_bg,
            fg='#2c3e50',
            font=('Arial', 10, 'bold')
        ).pack(anchor='w')
        self.create_threshold_item(dist_frame, "Critical", "<2m", "#f8d7da")
        self.create_threshold_item(dist_frame, "Moderate", "2–4m", "#fff3cd")
        self.create_threshold_item(dist_frame, "Safe", ">4m", "#d4edda")
        
        # Refresh button moved to right panel (styled)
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
    
    def create_stat_card(self, parent, title):
        """Create a statistic card (styled like second batch)"""
        card = tk.Frame(parent, bg='white', relief=tk.FLAT)
        
        tk.Label(
            card,
            text=title,
            font=('Arial', 9),
            bg='white',
            fg='#7f8c8d'
        ).pack(pady=(15, 5))
        
        color_map = {
            'Total Bars': '#95a5a6',
            'Alerts': self.alert_red,
            'Warnings': self.warning_yellow
        }
        value_color = color_map.get(title, self.blue)
        
        value_label = tk.Label(
            card,
            text="0",
            font=('Arial', 24, 'bold'),
            bg='white',
            fg=value_color
        )
        value_label.pack(pady=(0, 15))
        
        card.value_label = value_label
        return card
    
    def create_threshold_item(self, parent, label, value, color):
        """Create a legend item (styled)"""
        frame = tk.Frame(parent, bg=self.card_bg)
        frame.pack(fill='x', pady=2)
        
        color_box = tk.Label(frame, bg=color, width=2, height=1)
        color_box.pack(side=tk.LEFT, padx=(0, 5))
        
        tk.Label(
            frame,
            text=f"{label}: {value}",
            bg=self.card_bg,
            fg='#34495e',
            font=('Arial', 9)
        ).pack(side=tk.LEFT)
    
    def create_bar_card(self, parent, bar_data):
        """Create a visual card for a single bar (styled like second batch, same data)"""
        status_colors = {
            "alert": self.alert_red,
            "warning": self.warning_yellow,
            "normal": self.normal_green
        }

        status = str(bar_data.get("status", "normal") or "normal").lower()
        # Prefer an explicit color defined in JSON, if provided
        supplied_status_color = bar_data.get("status_color") or bar_data.get("statusColor")

        # badge background / foreground selection
        if supplied_status_color:
            badge_bg = supplied_status_color
            badge_fg = "white"
        else:
            badge_bg = (
                "#fff3cd" if status == "warning"
                else "#f8d7da" if status == "alert"
                else "#d4edda"
            )
            badge_fg = status_colors.get(status, self.normal_green)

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
        
        status_text = f"⚠ {status.upper()}" if status != "normal" else "✓ NORMAL"
        status_badge = tk.Label(
            header,
            text=status_text,
            font=("Arial", 8, "bold"),
            bg=badge_bg,
            fg=badge_fg,
            padx=8,
            pady=3
        )
        status_badge.pack(side=tk.RIGHT)
        
        # Optional address or description if present
        if 'address' in bar_data:
            tk.Label(
                card,
                text=bar_data.get('address', 'No address'),
                font=('Arial', 9),
                bg='white',
                fg='#7f8c8d'
            ).pack(anchor=tk.W, padx=15, pady=(0, 10))
        
        # Occupancy
        occupancy = bar_data.get('occupancy', 0) * 100
        occ_frame = tk.Frame(card, bg='white')
        occ_frame.pack(fill=tk.X, padx=15, pady=5)
        
        tk.Label(
            occ_frame,
            text="👥 Occupancy",
            font=('Arial', 9),
            bg='white',
            fg='#34495e'
        ).pack(side=tk.LEFT)
        
        tk.Label(
            occ_frame,
            text=f"{occupancy:.0f}%",
            font=('Arial', 9, 'bold'),
            bg='white',
            fg='#34495e'
        ).pack(side=tk.RIGHT)
        
        # Occupancy progress bar
        occ_bar_frame = tk.Frame(card, bg='white')
        occ_bar_frame.pack(fill=tk.X, padx=15, pady=(2, 8))
        
        occ_canvas = tk.Canvas(occ_bar_frame, height=8, bg='#ecf0f1', highlightthickness=0)
        occ_canvas.pack(fill=tk.X)
        
        # Occupancy / progress bar color based on crowd_levels mapping (bars_all.json)
        occ_pct = (bar_data.get("occupancy", 0) * 100) if bar_data.get("occupancy", 0) <= 1 else bar_data.get("occupancy", 0)
        crowd_map = getattr(self.controller.model, "crowd_levels", {}) or {}
        category = self.controller.model.get_crowd_levels(occ_pct)
        occupancy_color = crowd_map.get(category, {}).get("color", self.blue)

        # use occupancy_color when drawing occupancy canvas
        def draw_occ(event=None):
            canvas_width = occ_canvas.winfo_width()
            if canvas_width > 1:
                bar_width = (occ_pct / 100) * canvas_width
                occ_canvas.delete("all")
                occ_canvas.create_rectangle(0, 0, canvas_width, 8, fill="#ecf0f1", outline="")
                occ_canvas.create_rectangle(0, 0, bar_width, 8, fill=occupancy_color, outline="")

        occ_canvas.bind('<Configure>', draw_occ)
        self.after(100, draw_occ)
        
        # Noise level
        noise_frame = tk.Frame(card, bg='white')
        noise_frame.pack(fill=tk.X, padx=15, pady=5)
        
        tk.Label(
            noise_frame,
            text="🔊 Noise Level",
            font=('Arial', 9),
            bg='white',
            fg='#34495e'
        ).pack(side=tk.LEFT)
        
        tk.Label(
            noise_frame,
            text=f"{bar_data.get('noise_level', 0)} dB",
            font=('Arial', 9, 'bold'),
            bg='white',
            fg='#34495e'
        ).pack(side=tk.RIGHT)
        
        # Light level
        light_level = bar_data.get('light_level', 0)
        light_frame = tk.Frame(card, bg='white')
        light_frame.pack(fill=tk.X, padx=15, pady=5)
        
        tk.Label(
            light_frame,
            text="💡 Light Level",
            font=('Arial', 9),
            bg='white',
            fg='#34495e'
        ).pack(side=tk.LEFT)
        
        tk.Label(
            light_frame,
            text=str(light_level),
            font=('Arial', 9, 'bold'),
            bg='white',
            fg='#34495e'
        ).pack(side=tk.RIGHT)
        
        # Distance
        distance = bar_data.get('distance', 0.0)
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
            text=f"{distance:.1f} m",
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
    
    def update_bars_list(self, bars, error_message=None):
        """Update the list of bar cards"""
        # Clear current cards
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
        
        if not bars:
            tk.Label(
                self.bars_frame,
                text="No bars data available.",
                bg=self.card_bg,
                fg='#34495e',
                font=('Arial', 10)
            ).pack(anchor='w', padx=15, pady=5)
            return
        
        for bar in bars:
            self.create_bar_card(self.bars_frame, bar)
    
    def update_statistics(self, stats: Dict):
        """Update statistics card values"""
        self.stat_cards['total'].value_label.config(text=str(stats.get('total', 0)))
        self.stat_cards['alerts'].value_label.config(text=str(stats.get('alerts', 0)))
        self.stat_cards['warnings'].value_label.config(text=str(stats.get('warnings', 0)))

    # ===== Extra UI from the richer version (search + alerts), restyled =====

    def _setup_main_dashboard(self):
        """Legacy hook kept for compatibility; main content is built in _create_widgets."""
        pass

    def _setup_top_bar(self):
        """Creates the search bar and alerts button at the top right (restyled)."""
        top_frame = tk.Frame(self, bg=self.card_bg)
        top_frame.pack(fill='x', padx=20, pady=(0, 5))
        
        # Spacer on the left to push elements right
        tk.Label(top_frame, text="", bg=self.card_bg).pack(side='left', expand=True) 
        
        # Search
        search_frame = tk.Frame(top_frame, bg=self.card_bg)
        search_frame.pack(side='right', padx=10)
        
        tk.Label(search_frame, text="🔍", font=('Arial', 14), bg=self.card_bg).pack(side='left')
        
        self.search_entry = tk.Entry(search_frame, width=22, relief=tk.FLAT)
        self.search_entry.pack(side='left', padx=5, ipady=2)
        
        def _on_search(event=None):
            cmd = getattr(self, '_search_command', None)
            if callable(cmd):
                cmd(self.search_entry.get())
        self.search_entry.bind('<Return>', _on_search)
        
        # Alerts Button
        self.alerts_button = tk.Button(
            top_frame,
            text="🚨 Alerts (0)",
            bg='white',
            fg='#2c3e50',
            relief=tk.FLAT,
            padx=10,
            pady=5,
            cursor='hand2'
        )
        self.alerts_button.pack(side='right', padx=10)
    
    def set_search_command(self, command):
        """Binds the search entry to the controller method."""
        self._search_command = command
    
    def set_alerts_command(self, command):
        """Binds the alerts button to show all alerts."""
        self._alerts_command = command
        
        if hasattr(self, 'alerts_button'):
            self.alerts_button.config(
                command=lambda: (self._alerts_command() if callable(self._alerts_command) else None)
            )
    
    def set_alert_status(self, has_alerts: bool):
        """Updates the alerts button appearance based on whether alerts are active."""
        if hasattr(self, 'alerts_button'):
            if has_alerts:
                self.alerts_button.config(text="🚨 Alerts (NEW)", bg='#fff3cd', fg='#c0392b')
            else:
                self.alerts_button.config(text="🚨 Alerts (0)", bg='white', fg='#2c3e50')
    
    def display_central_popup_alert(self, alert_data):
        """Displays a central, modal pop-up window for immediate, critical alerts."""
        self.popup_window = tk.Toplevel(self)
        self.popup_window.title("CRITICAL ALERT")
        self.popup_window.geometry("320x220")
        self.popup_window.configure(bg='white')
        self.popup_window.grab_set()
    
        tk.Label(
            self.popup_window,
            text="Critical Alert!",
            font=('Arial', 14, 'bold'),
            bg='white',
            fg='#c0392b'
        ).pack(pady=10)
        
        tk.Label(
            self.popup_window,
            text=f"Location: {alert_data['location']}",
            bg='white',
            fg='#2c3e50'
        ).pack(pady=2)
        tk.Label(
            self.popup_window,
            text=f"Type: {alert_data['type']}",
            bg='white',
            fg='#2c3e50'
        ).pack(pady=2)
        tk.Label(
            self.popup_window,
            text=f"Value: {alert_data['value']}",
            bg='white',
            fg='#2c3e50'
        ).pack(pady=5)
    
        self.acknowledge_command = getattr(self, 'acknowledge_command', lambda _id: None)
    
        tk.Button(
            self.popup_window,
            text="ACKNOWLEDGE & CLEAR ALERT",
            command=lambda: self.acknowledge_command(alert_data['id']),
            bg=self.alert_red,
            fg='white',
            relief=tk.FLAT,
            padx=10,
            pady=6,
            cursor='hand2'
        ).pack(pady=12)
    
    def hide_central_popup_alert(self):
        """Closes the central alert pop-up if it exists."""
        if hasattr(self, 'popup_window') and self.popup_window.winfo_exists():
            self.popup_window.destroy()
    
    def display_alerts_window(self, alerts):
        """Displays a simple list of all active alerts (for the Alerts Button)."""
        alert_text = "\n".join(
            [f"{a['location']} - {a['type']} - {a['value']}" for a in alerts]
        )
        messagebox.showinfo("Active Alerts", alert_text or "No active alerts.")
    
    def display_no_alerts_message(self):
        """Shows a simple messagebox indicating there are no active alerts."""
        messagebox.showinfo("Alerts", "There are currently no active alerts.")
    
    def set_popup_ack_command(self, ack_command):
        """
        Used by the controller so the popup can call back into the controller
        when the user acknowledges an alert.
        """
        self.acknowledge_command = ack_command