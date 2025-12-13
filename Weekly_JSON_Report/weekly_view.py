import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime


class WeeklyReportView:
    
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Weekly Report Dashboard - City Council")
        self.root.geometry("1300x850")
        self.root.configure(bg="#f0f4f8")
        
        # Colors
        self.bg_color = "#f0f4f8"
        self.card_bg = "#ffffff"
        self.primary = "#5dade2"
        self.success = "#27ae60"
        self.warning = "#f39c12"
        self.danger = "#e74c3c"
        self.text_dark = "#2c3e50"
        self.text_light = "#7f8c8d"
        
        self.controller_callback = None
        self._setup_ui()
    
    def set_controller_callback(self, callback):
        self.controller_callback = callback
    
    def _setup_ui(self):
        # Header
        header = tk.Frame(self.root, bg=self.primary, height=100)
        header.pack(fill=tk.X, padx=20, pady=20)
        header.pack_propagate(False)
        
        header_left = tk.Frame(header, bg=self.primary)
        header_left.pack(side=tk.LEFT, padx=20)
        
        tk.Label(
            header_left,
            text="Smart City Monitoring",
            font=("Arial", 10),
            bg=self.primary,
            fg="white"
        ).pack(anchor="w")
        
        tk.Label(
            header_left,
            text="Weekly Report Dashboard",
            font=("Arial", 22, "bold"),
            bg=self.primary,
            fg="white"
        ).pack(anchor="w")
        
        # Action buttons
        btn_frame = tk.Frame(header, bg=self.primary)
        btn_frame.pack(side=tk.RIGHT, padx=20)
        
        tk.Button(
            btn_frame,
            text="Generate New Report",
            font=("Arial", 11, "bold"),
            bg="#27ae60",
            fg="white",
            relief=tk.FLAT,
            padx=15,
            pady=10,
            cursor="hand2",
            command=lambda: self.controller_callback("generate") if self.controller_callback else None
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Button(
            btn_frame,
            text="Load Report",
            font=("Arial", 11, "bold"),
            bg="#3498db",
            fg="white",
            relief=tk.FLAT,
            padx=15,
            pady=10,
            cursor="hand2",
            command=lambda: self.controller_callback("load") if self.controller_callback else None
        ).pack(side=tk.LEFT, padx=5)
        
        # Report info bar
        info_bar = tk.Frame(self.root, bg=self.card_bg, height=50)
        info_bar.pack(fill=tk.X, padx=20, pady=(0, 20))
        info_bar.pack_propagate(False)
        
        tk.Label(
            info_bar,
            text="Current Report:",
            font=("Arial", 10, "bold"),
            bg=self.card_bg,
            fg=self.text_dark
        ).pack(side=tk.LEFT, padx=20)
        
        self.file_label = tk.Label(
            info_bar,
            text="No report loaded",
            font=("Arial", 10),
            bg=self.card_bg,
            fg=self.text_light
        )
        self.file_label.pack(side=tk.LEFT, padx=5)
        
        # Back button
        tk.Button(
            info_bar,
            text="← Back to City Council",
            font=('Arial', 10),
            bg="#3498db",
            fg="white",
            relief=tk.FLAT,
            padx=10,
            pady=5,
            cursor="hand2",
            activebackground="#2980b9",
            activeforeground="white",
            command=self._on_back_clicked
        ).pack(side=tk.RIGHT, padx=20)
        
        # Notebook for tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))
        
        # Create tabs
        self.tabs = {}
        tab_names = [
            "Executive Summary",
            "Sensor Analysis",
            "City Council",
            "Crowdedness",
            "Customer Data",
            "Police & Security",
            "Insights"
        ]
        
        for tab_name in tab_names:
            frame = tk.Frame(self.notebook, bg=self.bg_color)
            self.notebook.add(frame, text=tab_name)
            self.tabs[tab_name] = frame
    
    # ========================================================================
    # CHANGED SECTION 1: New _create_metric_card with GRID positioning
    # ========================================================================
    def _create_metric_card(self, parent, title, value, unit="", color=None, row=0, col=0, colspan=1):
        """
        CHANGED: Added row, col, colspan parameters for grid positioning
        CHANGED: Using grid() instead of pack()
        """
        if color is None:
            color = self.text_dark
        
        card = tk.Frame(parent, bg=self.card_bg, relief=tk.RAISED, bd=1)
        # CHANGED: Was pack(side=tk.LEFT, ...) → Now grid() for exact positioning
        card.grid(row=row, column=col, columnspan=colspan, 
                 padx=10, pady=10, sticky="nsew")
        
        tk.Label(
            card,
            text=title,
            font=("Arial", 9),
            bg=self.card_bg,
            fg=self.text_light
        ).pack(pady=(15, 5))
        
        value_text = f"{value} {unit}".strip()
        tk.Label(
            card,
            text=value_text,
            font=("Arial", 18, "bold"),
            bg=self.card_bg,
            fg=color
        ).pack(pady=(0, 15))
        
        return card
    
    # ========================================================================
    # CHANGED SECTION 2: Helper function to configure grid weights
    # ========================================================================
    def _configure_grid_columns(self, parent, num_cols=3):
        """
        NEW FUNCTION: Configure grid columns to expand evenly
        This makes all columns the same width and fill available space
        """
        for i in range(num_cols):
            parent.columnconfigure(i, weight=1, uniform="col")
    
    def _create_section(self, parent, title, data_dict, row=0, col=0, colspan=3):
        """
        CHANGED: Added grid positioning parameters
        """
        section = tk.LabelFrame(
            parent,
            text=title,
            font=("Arial", 11, "bold"),
            bg=self.card_bg,
            fg=self.text_dark,
            padx=10,
            pady=10
        )
        # CHANGED: Was pack() → Now grid() with full width (colspan=3)
        section.grid(row=row, column=col, columnspan=colspan,
                    padx=10, pady=10, sticky="ew")
        
        for key, value in data_dict.items():
            row_frame = tk.Frame(section, bg=self.card_bg)
            row_frame.pack(fill=tk.X, pady=2)
            
            tk.Label(
                row_frame,
                text=f"{key}:",
                font=("Arial", 10),
                bg=self.card_bg,
                fg=self.text_dark,
                anchor="w"
            ).pack(side=tk.LEFT)
            
            tk.Label(
                row_frame,
                text=str(value),
                font=("Arial", 10, "bold"),
                bg=self.card_bg,
                fg=self.primary,
                anchor="e"
            ).pack(side=tk.RIGHT)
        
        return section
    
    def display_report(self, report):
        if not report:
            messagebox.showwarning("No Report", "No report data available.")
            return
        
        # Update file label
        metadata = report.get('report_metadata', {})
        gen_time = metadata.get('generated_at', 'Unknown')
        try:
            dt = datetime.fromisoformat(gen_time)
            gen_time = dt.strftime('%Y-%m-%d %H:%M:%S')
        except:
            pass
        
        self.file_label.config(text=f"{gen_time}", fg=self.success)
        
        # Clear all tabs
        for frame in self.tabs.values():
            for widget in frame.winfo_children():
                widget.destroy()
        
        # Display each section
        self._display_executive_summary(report)
        self._display_sensor_analysis(report)
        self._display_city_council(report)
        self._display_crowdedness(report)
        self._display_customer(report)
        self._display_police(report)
        self._display_insights(report)
    
    # ========================================================================
    # CHANGED SECTION 3: Executive Summary - 3-column grid layout
    # ========================================================================
    def _display_executive_summary(self, report):
        tab = self.tabs["Executive Summary"]
        
        canvas = tk.Canvas(tab, bg=self.bg_color, highlightthickness=0)
        scrollbar = ttk.Scrollbar(tab, orient=tk.VERTICAL, command=canvas.yview)
        scrollable = tk.Frame(canvas, bg=self.bg_color)
        
        scrollable.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # CHANGED: Configure 3 equal columns
        self._configure_grid_columns(scrollable, num_cols=3)
        
        summary = report.get('executive_summary', {})
        
        # CHANGED: Row 0 - First 3 cards
        self._create_metric_card(scrollable, "Reporting Period", 
                                "2025-12-06 to 2025-12-13", row=0, col=0)
        self._create_metric_card(scrollable, "Events Logged", 
                                summary.get('total_events_logged', 0), row=0, col=1)
        self._create_metric_card(scrollable, "Venues Monitored", 
                                summary.get('venues_monitored', 0), row=0, col=2)
        
        # CHANGED: Row 1 - Status metrics
        self._create_metric_card(scrollable, "Alert Venues", 
                                summary.get('alert_venues', 0), 
                                color=self.danger, row=1, col=0)
        self._create_metric_card(scrollable, "Warning Venues", 
                                summary.get('warning_venues', 0), 
                                color=self.warning, row=1, col=1)
        self._create_metric_card(scrollable, "Compliance Rate", 
                                summary.get('compliance_percentage', 0), "%", 
                                color=self.success, row=1, col=2)
        
        # CHANGED: Row 2 - Operational metrics
        self._create_metric_card(scrollable, "District Capacity", 
                                summary.get('total_capacity', 0), "people", 
                                row=2, col=0)
        self._create_metric_card(scrollable, "Avg Air Quality", 
                                summary.get('average_air_quality', 0), "AQI", 
                                row=2, col=1)
        self._create_metric_card(scrollable, "AQI Violations", 
                                1, color=self.danger, row=2, col=2)
        
        # CHANGED: Row 3 - Security metrics
        self._create_metric_card(scrollable, "Security Alerts", 
                                summary.get('staff_notifications', 3), 
                                row=3, col=0)
        self._create_metric_card(scrollable, "Active Cameras", 
                                7, color=self.success, row=3, col=1)
        self._create_metric_card(scrollable, "Camera Utilization", 
                                100, "%", row=3, col=2)
    
    # ========================================================================
    # CHANGED SECTION 4: Sensor Analysis - Mixed grid layout
    # ========================================================================
    def _display_sensor_analysis(self, report):
        tab = self.tabs["Sensor Analysis"]
        
        canvas = tk.Canvas(tab, bg=self.bg_color, highlightthickness=0)
        scrollbar = ttk.Scrollbar(tab, orient=tk.VERTICAL, command=canvas.yview)
        scrollable = tk.Frame(canvas, bg=self.bg_color)
        
        scrollable.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # CHANGED: Configure grid
        self._configure_grid_columns(scrollable, num_cols=8)
        
        sensor = report.get('sensor_analysis', {})
        
        # CHANGED: Row 0 - 4 summary cards across
        self._create_metric_card(scrollable, "Total Logs", 
                                sensor.get('total_logs', 0), row=0, col=0)
        self._create_metric_card(scrollable, "Staff Notifications", 
                                sensor.get('staff_notifications', 0), row=0, col=1)
        self._create_metric_card(scrollable, "AQI Violations", 
                                1, color=self.danger, row=0, col=2)
        self._create_metric_card(scrollable, "High Crowd Events", 
                                0, color=self.warning, row=0, col=3)
        
        # CHANGED: Row 1 - Lighting section (spans all columns)
        lighting = sensor.get('lighting', {})
        lighting_data = {
            "Lights Turned On": lighting.get('transitions_on', 0),
            "Lights Turned Off": lighting.get('transitions_off', 0),
            "Total Transitions": lighting.get('total_transitions', 0)
        }
        self._create_section(scrollable, "💡 Lighting Activity", lighting_data, 
                           row=1, col=0, colspan=4)
        
        # CHANGED: Rows 2+ - Sensor statistics (each type gets 3 cards in a row)
        stats = sensor.get('sensor_statistics', {})
        current_row = 2
        
        for sensor_type, data in stats.items():
            if isinstance(data, dict):
                # Create 3 cards for min, max, avg
                self._create_metric_card(scrollable, 
                                        f"{sensor_type.title()} - Min",
                                        data.get('min', 0), 
                                        row=current_row, col=0)
                self._create_metric_card(scrollable, 
                                        f"{sensor_type.title()} - Max",
                                        data.get('max', 0), 
                                        row=current_row, col=1)
                self._create_metric_card(scrollable, 
                                        f"{sensor_type.title()} - Avg",
                                        data.get('avg', 0), 
                                        row=current_row, col=2)
                self._create_metric_card(scrollable, 
                                        f"{sensor_type.title()} - Count",
                                        data.get('count', 0), 
                                        row=current_row, col=3)
                current_row += 1
    
    # ========================================================================
    # CHANGED SECTION 5: City Council - 2-3 column layout
    # ========================================================================
    def _display_city_council(self, report):
        tab = self.tabs["City Council"]
        
        canvas = tk.Canvas(tab, bg=self.bg_color, highlightthickness=0)
        scrollbar = ttk.Scrollbar(tab, orient=tk.VERTICAL, command=canvas.yview)
        scrollable = tk.Frame(canvas, bg=self.bg_color)
        
        scrollable.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # CHANGED: Configure grid
        self._configure_grid_columns(scrollable, num_cols=3)
        
        cc = report.get('city_council_analysis', {})
        
        # CHANGED: Row 0 - Main metrics
        self._create_metric_card(scrollable, "Total Bars", 
                                cc.get('total_bars', 0), row=0, col=0)
        self._create_metric_card(scrollable, "Compliance Rate", 
                                cc.get('compliance_rate', 0), "%", 
                                color=self.success, row=0, col=1)
        self._create_metric_card(scrollable, "Avg Light Level", 
                                cc.get('average_light_level', 0), row=0, col=2)
        
        # CHANGED: Row 1 - Status section (full width)
        status = cc.get('status_distribution', {})
        status_data = {
            "Alert Status": status.get('alert', 0),
            "Warning Status": status.get('warning', 0),
            "Normal Status": status.get('normal', 0)
        }
        self._create_section(scrollable, "⚠️ Status Distribution", status_data, 
                           row=1, col=0, colspan=3)
        
        # CHANGED: Row 2 - Additional sections
        current_row = 2
        
        light_stats = cc.get('light_level_stats', {})
        if light_stats:
            light_data = {
                "Minimum Light Level": light_stats.get('min', 0),
                "Maximum Light Level": light_stats.get('max', 0),
                "Average Light Level": light_stats.get('avg', 0)
            }
            self._create_section(scrollable, "💡 Light Level Statistics", light_data, 
                               row=current_row, col=0, colspan=3)
            current_row += 1
        
        dist_stats = cc.get('distance_stats', {})
        if dist_stats:
            dist_data = {
                "Minimum Distance": f"{dist_stats.get('min', 0)}m",
                "Maximum Distance": f"{dist_stats.get('max', 0)}m",
                "Average Distance": f"{dist_stats.get('avg', 0)}m"
            }
            self._create_section(scrollable, "📏 Distance Statistics", dist_data, 
                               row=current_row, col=0, colspan=3)
    
    # ========================================================================
    # CHANGED SECTION 6: Crowdedness - Simple 2-3 card layout
    # ========================================================================
    def _display_crowdedness(self, report):
        tab = self.tabs["Crowdedness"]
        
        canvas = tk.Canvas(tab, bg=self.bg_color, highlightthickness=0)
        scrollbar = ttk.Scrollbar(tab, orient=tk.VERTICAL, command=canvas.yview)
        scrollable = tk.Frame(canvas, bg=self.bg_color)
        
        scrollable.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # CHANGED: Configure grid
        self._configure_grid_columns(scrollable, num_cols=3)
        
        crowd = report.get('crowdedness_analysis', {})
        
        # CHANGED: Row 0 - Main metrics
        self._create_metric_card(scrollable, "Total Venues", 
                                crowd.get('total_venues', 0), row=0, col=0)
        self._create_metric_card(scrollable, "Total Capacity", 
                                crowd.get('total_capacity', 0), "people", 
                                row=0, col=1)
        self._create_metric_card(scrollable, "Average Capacity", 
                                crowd.get('average_capacity', 0), "people", 
                                row=0, col=2)
        
        # CHANGED: Row 1+ - Sections
        current_row = 1
        
        cap_stats = crowd.get('capacity_stats', {})
        if cap_stats:
            cap_data = {
                "Minimum Capacity": cap_stats.get('min', 0),
                "Maximum Capacity": cap_stats.get('max', 0),
                "Average Capacity": cap_stats.get('avg', 0),
                "Median Capacity": cap_stats.get('median', 0)
            }
            self._create_section(scrollable, "📊 Capacity Statistics", cap_data, 
                               row=current_row, col=0, colspan=3)
            current_row += 1
        
        highlights = {
            "Largest Venue": crowd.get('largest_venue', 'N/A'),
            "Smallest Venue": crowd.get('smallest_venue', 'N/A')
        }
        self._create_section(scrollable, "🏆 Venue Highlights", highlights, 
                           row=current_row, col=0, colspan=3)
    
    # ========================================================================
    # CHANGED SECTION 7: Customer Data - 4 cards across
    # ========================================================================
    def _display_customer(self, report):
        tab = self.tabs["Customer Data"]
        
        canvas = tk.Canvas(tab, bg=self.bg_color, highlightthickness=0)
        scrollbar = ttk.Scrollbar(tab, orient=tk.VERTICAL, command=canvas.yview)
        scrollable = tk.Frame(canvas, bg=self.bg_color)
        
        scrollable.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # CHANGED: Configure grid
        self._configure_grid_columns(scrollable, num_cols=4)
        
        customer = report.get('customer_analysis', {})
        
        # CHANGED: Row 0 - 4 air quality cards
        self._create_metric_card(scrollable, "Total Bars", 
                                customer.get('total_bars', 0), row=0, col=0)
        self._create_metric_card(scrollable, "Good Air Quality", 
                                customer.get('good_air_quality_count', 0), 
                                color=self.success, row=0, col=1)
        self._create_metric_card(scrollable, "Moderate Air Quality", 
                                customer.get('moderate_air_quality_count', 0), 
                                color=self.warning, row=0, col=2)
        self._create_metric_card(scrollable, "Poor Air Quality", 
                                customer.get('poor_air_quality_count', 0), 
                                color=self.danger, row=0, col=3)
        
        # CHANGED: Row 1 - Statistics section
        air_stats = customer.get('air_quality_stats', {})
        if air_stats:
            air_data = {
                "Minimum AQI": air_stats.get('min', 0),
                "Maximum AQI": air_stats.get('max', 0),
                "Average AQI": air_stats.get('avg', 0),
                "Median AQI": air_stats.get('median', 0)
            }
            self._create_section(scrollable, "🌿 Air Quality Statistics", air_data, 
                               row=1, col=0, colspan=4)
    
    # ========================================================================
    # CHANGED SECTION 8: Police & Security - 4 cards across
    # ========================================================================
    def _display_police(self, report):
        tab = self.tabs["Police & Security"]
        
        canvas = tk.Canvas(tab, bg=self.bg_color, highlightthickness=0)
        scrollbar = ttk.Scrollbar(tab, orient=tk.VERTICAL, command=canvas.yview)
        scrollable = tk.Frame(canvas, bg=self.bg_color)
        
        scrollable.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # CHANGED: Configure grid
        self._configure_grid_columns(scrollable, num_cols=4)
        
        police = report.get('police_analysis', {})
        
        # CHANGED: Row 0 - 4 camera metrics
        self._create_metric_card(scrollable, "Total Cameras", 
                                police.get('total_cameras', 7), row=0, col=0)
        self._create_metric_card(scrollable, "Active Cameras", 
                                police.get('active_cameras', 7), 
                                color=self.success, row=0, col=1)
        self._create_metric_card(scrollable, "Cameras w/ Alerts", 
                                police.get('cameras_with_alerts', 3), 
                                color=self.warning, row=0, col=2)
        self._create_metric_card(scrollable, "Total Alerts", 
                                police.get('total_alerts', 3), 
                                color=self.danger, row=0, col=3)
        
        # CHANGED: Row 1+ - Sections
        current_row = 1
        
        camera_data = {
            "Active Cameras": police.get('active_cameras', 7),
            "Inactive Cameras": police.get('inactive_cameras', 0),
            "Utilization Rate": f"{police.get('camera_utilization_rate', 100)}%"
        }
        self._create_section(scrollable, "📹 Camera Status", camera_data, 
                           row=current_row, col=0, colspan=4)
        current_row += 1
        
        alert_types = police.get('alert_types', {})
        if alert_types:
            self._create_section(scrollable, "⚠️ Alert Types", alert_types, 
                               row=current_row, col=0, colspan=4)
    
    def _display_insights(self, report):
        """Insights tab unchanged - already uses full width"""
        tab = self.tabs["Insights"]
        
        canvas = tk.Canvas(tab, bg=self.bg_color, highlightthickness=0)
        scrollbar = ttk.Scrollbar(tab, orient=tk.VERTICAL, command=canvas.yview)
        scrollable = tk.Frame(canvas, bg=self.bg_color)
        
        scrollable.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        insights = report.get('insights', [])
        
        tk.Label(
            scrollable,
            text="Actionable Insights & Recommendations",
            font=("Arial", 14, "bold"),
            bg=self.bg_color,
            fg=self.text_dark
        ).pack(pady=20)
        
        for i, insight in enumerate(insights, 1):
            card = tk.Frame(scrollable, bg=self.card_bg, relief=tk.RAISED, bd=1)
            card.pack(fill=tk.X, padx=20, pady=10)
            
            tk.Label(
                card,
                text=f"{i}. {insight}",
                font=("Arial", 11),
                bg=self.card_bg,
                fg=self.text_dark,
                wraplength=1000,
                justify=tk.LEFT,
                anchor="w"
            ).pack(padx=20, pady=15, fill=tk.X)
    
    def show_success(self, msg):
        messagebox.showinfo("Success", msg)
    
    def show_error(self, msg):
        messagebox.showerror("Error", msg)
    
    def _on_back_clicked(self):
        self.root.destroy()
        
        import tkinter as tk
        from CityCouncil.cityCouncil_model import DashboardModel
        from CityCouncil.cityCouncil_view import DashboardView
        from CityCouncil.cityCouncil_controller import DashboardController
        
        root = tk.Tk()
        root.title("City Council Dashboard")
        root.geometry("1400x900")
        root.configure(bg='#f8f9fd')
        
        model = DashboardModel('CC_barsData.json')
        view = DashboardView