import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from typing import Dict, List

class CityCouncilView(tk.Frame):
    def __init__(self, master: tk.Misc, controller):
        super().__init__(master, bg="white")

        self.controller = controller

        self.bg_primary = '#5dade2'
        self.card_bg = '#ecf0f1'
        self.blue = '#0d70d5'
        
        # Consistent status colors
        self.alert_red = '#e74c3c'
        self.warning_yellow = '#f39c12'
        self.normal_green = '#27ae60'

        self.stat_cards = {}
        self.filter_buttons = {}
        self.current_filter = 'all'
        self.all_bars_data = []
        
        self._create_widgets()
    
    def refresh(self):
        """Load and display CC_barsData.json when view is shown."""
        # Update welcome label with user info
        user = getattr(self.controller.model, "current_user", None)
        if user is not None:
            self.welcome_label.config(text=f"Hello Dear {user.role.title()} {user.name}")
        else:
            self.welcome_label.config(text="Hello Dear Guest")

        try:
            bars = self.controller.model.load_city_bars()
            self.all_bars_data = bars

            stats = {
                'total': len(bars),
                'alerts': sum(1 for b in bars if str(b.get('status', '')).lower() == 'alert'),
                'warnings': sum(1 for b in bars if str(b.get('status', '')).lower() == 'warning')
            }

            self.update_statistics(stats)
            self.apply_filter(self.current_filter)

        except Exception as e:
            self.update_bars_list([], error_message=f"Failed to load bars_all.json: {str(e)}")

    def _create_widgets(self):
        
        # Header
        header = tk.Frame(self, bg=self.bg_primary, height=100)
        header.pack(fill=tk.X, padx=0, pady=0)
        header.pack_propagate(False)
        
        header_left = tk.Frame(header, bg=self.bg_primary)
        header_left.pack(side=tk.LEFT, padx=30, pady=10)
        
        # Welcome label at the very top
        self.welcome_label = tk.Label(
            header_left,
            text="Hello Dear Guest",
            font=('Arial', 11, 'bold'),
            bg=self.bg_primary,
            fg='#eaf2f8'
        )
        self.welcome_label.pack(anchor=tk.W, pady=(0, 5))
        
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

        # Header buttons container
        header_buttons = tk.Frame(header, bg=self.bg_primary)
        header_buttons.pack(side=tk.RIGHT, padx=30, pady=15)
        
        # 3-Day Report button
        self.three_day_report_button = tk.Button(
            header_buttons,
            text="📊 3-Day Report",
            font=('Arial', 11, 'bold'),
            bg="#2ecc71",
            fg="white",
            relief=tk.FLAT,
            padx=15,
            pady=10,
            cursor="hand2",
            activebackground="#27ae60",
            activeforeground="white",
            command=self._on_three_day_report_clicked,
        )
        self.three_day_report_button.pack(side=tk.LEFT, padx=(0, 10))

        # Weekly Report button
        self.weekly_report_button = tk.Button(
            header_buttons,
            text="📊 Weekly Report",
            font=('Arial', 11, 'bold'),
            bg="#2ecc71",
            fg="white",
            relief=tk.FLAT,
            padx=15,
            pady=10,
            cursor="hand2",
            activebackground="#27ae60",
            activeforeground="white",
            command=self._on_weekly_report_clicked,
        )
        self.weekly_report_button.pack(side=tk.LEFT, padx=(0, 10))

        # Crowdedness Map button
        self.map_button = tk.Button(
            header_buttons,
            text="🗺️ Crowdedness Map",
            font=('Arial', 11, 'bold'),
            bg="#1e88e5",
            fg="white",
            relief=tk.FLAT,
            padx=15,
            pady=10,
            cursor="hand2",
            activebackground="#1669c1",
            activeforeground="white",
            command=(self.controller.open_map if hasattr(self.controller, 'open_map') else None),
        )
        self.map_button.pack(side=tk.LEFT)

        # Main content area with proper scrolling
        content_container = tk.Frame(self, bg='#f8f9fd')
        content_container.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)

        # Canvas for scrolling
        self.main_canvas = tk.Canvas(content_container, bg='#f8f9fd', highlightthickness=0)
        self.main_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Scrollbar
        main_scrollbar = ttk.Scrollbar(content_container, orient=tk.VERTICAL, command=self.main_canvas.yview)
        main_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.main_canvas.configure(yscrollcommand=main_scrollbar.set)

        # Content frame inside canvas
        content = tk.Frame(self.main_canvas, bg='#f8f9fd')
        self.canvas_window = self.main_canvas.create_window((0, 0), window=content, anchor="nw")

        # Bind configure events for proper scrolling
        content.bind("<Configure>", lambda e: self.main_canvas.configure(scrollregion=self.main_canvas.bbox("all")))
        self.main_canvas.bind("<Configure>", self._on_canvas_configure)

        # Enable mousewheel scrolling
        def _on_mousewheel_main(event):
            try:
                self.main_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
            except Exception:
                pass
        
        self.main_canvas.bind("<Enter>", lambda e: self.main_canvas.bind_all("<MouseWheel>", _on_mousewheel_main))
        self.main_canvas.bind("<Leave>", lambda e: self.main_canvas.unbind_all("<MouseWheel>"))

        # Info text
        info_frame = tk.Frame(content, bg=self.card_bg)
        info_frame.pack(fill=tk.X, pady=(20, 20), padx=30)
        
        tk.Label(
            info_frame,
            text="Monitor occupancy and lighting levels across all registered venues.",
            font=('Arial', 11),
            bg=self.card_bg,
            fg='#34495e',
            pady=15
        ).pack()

        # Statistics cards row
        stats_frame = tk.Frame(content, bg='#f8f9fd')
        stats_frame.pack(fill=tk.X, pady=(0, 20), padx=30)
        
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
                padx=(0, 15 if i < len(stats) - 1 else 0)
            )
            self.stat_cards[key] = card
        
        # Main content area - two columns with fixed right panel
        main_content = tk.Frame(content, bg='#f8f9fd')
        main_content.pack(fill=tk.BOTH, expand=True, padx=30, pady=(0, 30))
        
        # Left panel: bars list + filters (wider now)
        left_panel = tk.Frame(main_content, bg=self.card_bg)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 15))
        
        # Filter buttons row with active state
        filter_frame = tk.Frame(left_panel, bg=self.card_bg)
        filter_frame.pack(fill=tk.X, padx=20, pady=20)
        
        filters = [
            ('All Bars', 'all'),
            ('Alerts', 'alert'),
            ('Warnings', 'warning'),
        ]
        
        for label, key in filters:
            btn = tk.Button(
                filter_frame,
                text=label,
                font=('Arial', 10, 'bold'),
                relief=tk.FLAT,
                cursor='hand2',
                bg='#d1d5db',
                fg='#374151',
                activebackground='#9ca3af',
                padx=15,
                pady=8,
                command=lambda k=key: self.apply_filter(k)
            )
            btn.pack(side=tk.LEFT, padx=(0, 10))
            self.filter_buttons[key] = btn
        
        # Set initial active button
        self.filter_buttons['all'].config(bg=self.blue, fg='white')
        
        # Grid container for bars (2 columns for better space usage)
        self.bars_frame = tk.Frame(left_panel, bg=self.card_bg)
        self.bars_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))
        
        # Right panel: thresholds / legends - ALWAYS VISIBLE
        right_panel = tk.Frame(main_content, bg=self.card_bg, width=340)
        right_panel.pack(side=tk.RIGHT, fill=tk.Y)
        right_panel.pack_propagate(False)
        
        tk.Label(
            right_panel,
            text="Signals & Thresholds",
            font=('Arial', 13, 'bold'),
            bg=self.card_bg,
            fg='#2c3e50'
        ).pack(pady=20, padx=20, anchor=tk.W)
        
        thresholds_frame = tk.Frame(right_panel, bg=self.card_bg)
        thresholds_frame.pack(fill='both', expand=True, padx=20, pady=(0, 10))
        
        # Occupancy legend
        occ_frame = tk.Frame(thresholds_frame, bg=self.card_bg)
        occ_frame.pack(fill='x', pady=(0, 15))
        tk.Label(
            occ_frame,
            text="👥 Occupancy",
            bg=self.card_bg,
            fg='#2c3e50',
            font=('Arial', 11, 'bold')
        ).pack(anchor='w', pady=(0, 8))
        self.create_threshold_item(occ_frame, "Empty", "0–20%", "#10b981")
        self.create_threshold_item(occ_frame, "Quiet", "20–40%", "#34d399")
        self.create_threshold_item(occ_frame, "Moderate", "40–60%", "#fbbf24")
        self.create_threshold_item(occ_frame, "Busy", "60–80%", "#fb923c")
        self.create_threshold_item(occ_frame, "Packed", "80–100%", "#ef4444")
        
        # Light level legend
        light_frame = tk.Frame(thresholds_frame, bg=self.card_bg)
        light_frame.pack(fill='x', pady=(15, 10))
        tk.Label(
            light_frame,
            text="💡 Light Level",
            bg=self.card_bg,
            fg='#2c3e50',
            font=('Arial', 11, 'bold')
        ).pack(anchor='w', pady=(0, 8))
        self.create_threshold_item(light_frame, "Low", "<40", "#f8d7da")
        self.create_threshold_item(light_frame, "Medium", "40–70", "#fff3cd")
        self.create_threshold_item(light_frame, "High", ">70", "#d4edda")
        
        # Spacer to push refresh button to bottom
        spacer = tk.Frame(right_panel, bg=self.card_bg)
        spacer.pack(fill=tk.BOTH, expand=True)
        
        # Refresh button at bottom of right panel
        self.refresh_btn = tk.Button(
            right_panel,
            text="🔄 Refresh Data",
            font=('Arial', 11, 'bold'),
            bg=self.blue,
            fg='white',
            relief=tk.FLAT,
            cursor='hand2',
            pady=12,
            command=self.refresh
        )
        self.refresh_btn.pack(fill=tk.X, padx=20, pady=20, side=tk.BOTTOM)

    def apply_filter(self, filter_type: str):
        self.current_filter = filter_type
        
        # Update button states
        for key, btn in self.filter_buttons.items():
            if key == filter_type:
                btn.config(bg=self.blue, fg='white')
            else:
                btn.config(bg='#d1d5db', fg='#374151')
        
        # Filter bars based on selection
        if filter_type == 'all':
            filtered_bars = self.all_bars_data
        elif filter_type == 'alert':
            filtered_bars = [b for b in self.all_bars_data if b.get('status', '').lower() == 'alert']
        elif filter_type == 'warning':
            filtered_bars = [b for b in self.all_bars_data if b.get('status', '').lower() == 'warning']
        else:
            filtered_bars = self.all_bars_data
        
        # Update button labels with counts
        alert_count = sum(1 for b in self.all_bars_data if b.get('status', '').lower() == 'alert')
        warning_count = sum(1 for b in self.all_bars_data if b.get('status', '').lower() == 'warning')
        
        self.filter_buttons['all'].config(text='All Bars')
        self.filter_buttons['alert'].config(text=f'Alerts ({alert_count})')
        self.filter_buttons['warning'].config(text=f'Warnings ({warning_count})')
        
        # Update display
        self.update_bars_list(filtered_bars)
        
        # Force scroll region update
        self.update_idletasks()
        self.main_canvas.configure(scrollregion=self.main_canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self.main_canvas.itemconfig(self.canvas_window, width=event.width)
        # Force update scroll region
        self.main_canvas.configure(scrollregion=self.main_canvas.bbox("all"))

    def _on_mousewheel(self, event):
        # This method is no longer used
        pass

    def _on_weekly_report_clicked(self):
        if hasattr(self.controller, 'show_weekly_report'):
            self.controller.show_weekly_report()
        else:
            messagebox.showinfo(
                "Weekly Report",
                "Weekly report dashboard will be implemented here.\n\n"
                "This will show comprehensive analytics from the past week."
            )
    
    def _on_three_day_report_clicked(self):
        if hasattr(self.controller, 'show_three_day_report'):
            self.controller.show_three_day_report()
    
    def create_stat_card(self, parent, title):
        card = tk.Frame(parent, bg='white', relief=tk.FLAT, bd=1, highlightbackground='#e5e7eb', highlightthickness=1)
        
        tk.Label(
            card,
            text=title,
            font=('Arial', 10),
            bg='white',
            fg='#7f8c8d'
        ).pack(pady=(20, 5))
        
        color_map = {
            'Total Bars': '#95a5a6',
            'Alerts': self.alert_red,
            'Warnings': self.warning_yellow
        }
        value_color = color_map.get(title, self.blue)
        
        value_label = tk.Label(
            card,
            text="0",
            font=('Arial', 28, 'bold'),
            bg='white',
            fg=value_color
        )
        value_label.pack(pady=(0, 20))
        
        card.value_label = value_label
        return card
    
    def create_threshold_item(self, parent, label, value, color):
        frame = tk.Frame(parent, bg=self.card_bg)
        frame.pack(fill='x', pady=3)
        
        color_box = tk.Label(frame, bg=color, width=3, height=1)
        color_box.pack(side=tk.LEFT, padx=(0, 8))
        
        tk.Label(
            frame,
            text=f"{label}: {value}",
            bg=self.card_bg,
            fg='#34495e',
            font=('Arial', 10)
        ).pack(side=tk.LEFT)
    
    def create_bar_card(self, parent, bar_data, row: int, col: int):
        # Normalize status to lowercase
        status = str(bar_data.get("status", "normal") or "normal").lower()
        
        # Determine badge colors based on status
        if status == "alert":
            badge_bg = "#f8d7da"
            badge_fg = self.alert_red
            status_text = "⚠ ALERT"
        elif status == "warning":
            badge_bg = "#fff3cd"
            badge_fg = self.warning_yellow
            status_text = "⚠ WARNING"
        else:
            badge_bg = "#d4edda"
            badge_fg = self.normal_green
            status_text = "✓ NORMAL"

        card = tk.Frame(parent, bg='white', relief=tk.SOLID, borderwidth=1)
        card.grid(row=row, column=col, sticky='nsew', padx=8, pady=8)
        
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
        
        # Address
        if 'address' in bar_data and bar_data['address']:
            tk.Label(
                card,
                text=bar_data.get('address', 'No address'),
                font=('Arial', 9),
                bg='white',
                fg='#7f8c8d'
            ).pack(anchor=tk.W, padx=15, pady=(0, 10))
        
        # Occupancy
        occupancy = bar_data.get('occupancy', 0)
        occ_pct = (occupancy * 100) if occupancy <= 1 else occupancy
        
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
            text=f"{occ_pct:.0f}%",
            font=('Arial', 9, 'bold'),
            bg='white',
            fg='#34495e'
        ).pack(side=tk.RIGHT)
        
        # Occupancy progress bar
        occ_bar_frame = tk.Frame(card, bg='white')
        occ_bar_frame.pack(fill=tk.X, padx=15, pady=(2, 8))
        
        occ_canvas = tk.Canvas(occ_bar_frame, height=10, bg='#ecf0f1', highlightthickness=0)
        occ_canvas.pack(fill=tk.X)
        
        # Get color from crowdedness map levels
        crowd_map = getattr(self.controller.model, "crowd_levels", {}) or {}
        category = self.controller.model.get_crowd_levels(occ_pct) if hasattr(self.controller.model, 'get_crowd_levels') else 'moderate'
        occupancy_color = crowd_map.get(category, {}).get("color", self.blue)

        def draw_occ(event=None):
            canvas_width = occ_canvas.winfo_width()
            if canvas_width > 1:
                bar_width = (occ_pct / 100) * canvas_width
                occ_canvas.delete("all")
                occ_canvas.create_rectangle(0, 0, canvas_width, 10, fill="#ecf0f1", outline="")
                occ_canvas.create_rectangle(0, 0, bar_width, 10, fill=occupancy_color, outline="")

        occ_canvas.bind('<Configure>', draw_occ)
        self.after(100, draw_occ)
        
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
        
        # Status text
        status_text_label = tk.Label(
            card,
            text=f"Status: {status.capitalize()} • Just now",
            font=('Arial', 8),
            bg='white',
            fg='#7f8c8d'
        )
        status_text_label.pack(anchor=tk.W, padx=15, pady=(8, 12))
    
    def update_bars_list(self, bars: List[Dict], error_message=None):
        # Clear current cards
        for widget in self.bars_frame.winfo_children():
            widget.destroy()
        
        if error_message:
            error_frame = tk.Frame(self.bars_frame, bg='#f8d7da', pady=20)
            error_frame.grid(row=0, column=0, columnspan=2, sticky='ew', padx=5, pady=5)
            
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
                text=f"No bars found for current filter.",
                bg=self.card_bg,
                fg='#34495e',
                font=('Arial', 11)
            ).grid(row=0, column=0, columnspan=2, pady=40)
            return
        
        # Configure grid columns to expand equally
        self.bars_frame.columnconfigure(0, weight=1)
        self.bars_frame.columnconfigure(1, weight=1)
        
        # Create cards in 2-column grid
        for idx, bar in enumerate(bars):
            row = idx // 2
            col = idx % 2
            self.create_bar_card(self.bars_frame, bar, row, col)
        
        # Force geometry update
        self.bars_frame.update_idletasks()
        self.main_canvas.configure(scrollregion=self.main_canvas.bbox("all"))
    
    def update_statistics(self, stats: Dict):
        self.stat_cards['total'].value_label.config(text=str(stats.get('total', 0)))
        self.stat_cards['alerts'].value_label.config(text=str(stats.get('alerts', 0)))
        self.stat_cards['warnings'].value_label.config(text=str(stats.get('warnings', 0)))