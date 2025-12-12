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

        top_frame = ttk.Frame(self.root)
        top_frame.pack(side=tk.TOP, fill=tk.X, padx=10, pady=5)

        # Add Back button on the left
        self.back_button = tk.Button(
            top_frame,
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
        )
        self.back_button.pack(side=tk.LEFT, padx=5)
        ttk.Label(top_frame, text="Report File:").pack(side=tk.LEFT, padx=5)
    
    def _create_metric_card(self, parent, title, value, unit="", color=None):
        if color is None:
            color = self.text_dark
        
        card = tk.Frame(parent, bg=self.card_bg, relief=tk.RAISED, bd=1)
        card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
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
    
    def _create_section(self, parent, title, data_dict): #create data section with title
        section = tk.LabelFrame(
            parent,
            text=title,
            font=("Arial", 11, "bold"),
            bg=self.card_bg,
            fg=self.text_dark,
            padx=10,
            pady=10
        )
        section.pack(fill=tk.X, padx=10, pady=10)
        
        for key, value in data_dict.items():
            row = tk.Frame(section, bg=self.card_bg)
            row.pack(fill=tk.X, pady=2)
            
            tk.Label(
                row,
                text=f"{key}:",
                font=("Arial", 10),
                bg=self.card_bg,
                fg=self.text_dark,
                anchor="w"
            ).pack(side=tk.LEFT)
            
            tk.Label(
                row,
                text=str(value),
                font=("Arial", 10, "bold"),
                bg=self.card_bg,
                fg=self.primary,
                anchor="e"
            ).pack(side=tk.RIGHT)
        
        return section
    
    def display_report(self, report): #complete report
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
        
        summary = report.get('executive_summary', {})
        
        # Key metrics row
        metrics_frame = tk.Frame(scrollable, bg=self.bg_color)
        metrics_frame.pack(fill=tk.X, pady=10)
        
        self._create_metric_card(metrics_frame, "Reporting Period", summary.get('reporting_period', 'N/A'))
        self._create_metric_card(metrics_frame, "Events Logged", summary.get('total_events_logged', 0))
        self._create_metric_card(metrics_frame, "Venues Monitored", summary.get('venues_monitored', 0))
        
        # Status metrics
        status_frame = tk.Frame(scrollable, bg=self.bg_color)
        status_frame.pack(fill=tk.X, pady=10)
        
        self._create_metric_card(status_frame, "Alert Venues", summary.get('alert_venues', 0), color=self.danger)
        self._create_metric_card(status_frame, "Warning Venues", summary.get('warning_venues', 0), color=self.warning)
        self._create_metric_card(status_frame, "Compliance Rate", summary.get('compliance_rate', 0), "%", color=self.success)
        
        # Operational metrics
        ops_frame = tk.Frame(scrollable, bg=self.bg_color)
        ops_frame.pack(fill=tk.X, pady=10)
        
        self._create_metric_card(ops_frame, "District Capacity", summary.get('total_district_capacity', 0), "people")
        self._create_metric_card(ops_frame, "Avg Air Quality", summary.get('average_air_quality', 0), "AQI")
        self._create_metric_card(ops_frame, "AQI Violations", summary.get('air_quality_violations', 0), color=self.danger)
        
        # Security metrics
        sec_frame = tk.Frame(scrollable, bg=self.bg_color)
        sec_frame.pack(fill=tk.X, pady=10)
        
        self._create_metric_card(sec_frame, "Security Alerts", summary.get('security_alerts', 0))
        self._create_metric_card(sec_frame, "Active Cameras", summary.get('active_cameras', 0))
        self._create_metric_card(sec_frame, "Camera Utilization", summary.get('camera_utilization', 0), "%")
        
        # Additional metrics
        add_frame = tk.Frame(scrollable, bg=self.bg_color)
        add_frame.pack(fill=tk.X, pady=10)
        
        self._create_metric_card(add_frame, "Staff Notifications", summary.get('staff_notifications', 0))
        self._create_metric_card(add_frame, "Lighting Transitions", summary.get('lighting_transitions', 0))
    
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
        
        sensor = report.get('sensor_analysis', {})
        
        # Summary metrics
        metrics_frame = tk.Frame(scrollable, bg=self.bg_color)
        metrics_frame.pack(fill=tk.X, pady=10)
        
        self._create_metric_card(metrics_frame, "Total Logs", sensor.get('total_logs', 0))
        self._create_metric_card(metrics_frame, "Staff Notifications", sensor.get('staff_notifications', 0))
        self._create_metric_card(metrics_frame, "AQI Violations", sensor.get('air_quality_violations', 0), color=self.danger)
        self._create_metric_card(metrics_frame, "High Crowd Events", sensor.get('high_crowd_events', 0), color=self.warning)
        
        # Lighting data
        lighting = sensor.get('lighting', {})
        lighting_data = {
            "Lights Turned On": lighting.get('transitions_on', 0),
            "Lights Turned Off": lighting.get('transitions_off', 0),
            "Total Transitions": lighting.get('total_transitions', 0)
        }
        self._create_section(scrollable, "💡 Lighting Activity", lighting_data)
        
        # Sensor statistics
        stats = sensor.get('sensor_statistics', {})
        
        for sensor_type, data in stats.items():
            if isinstance(data, dict):
                sensor_data = {
                    "Minimum": data.get('min', 0),
                    "Maximum": data.get('max', 0),
                    "Average": data.get('avg', 0),
                    "Median": data.get('median', 0),
                    "Readings Count": data.get('count', 0)
                }
                self._create_section(scrollable, f"📊 {sensor_type.replace('_', ' ').title()} Statistics", sensor_data)
    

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
        
        cc = report.get('city_council_analysis', {})
        
        # Metrics
        metrics_frame = tk.Frame(scrollable, bg=self.bg_color)
        metrics_frame.pack(fill=tk.X, pady=10)
        
        self._create_metric_card(metrics_frame, "Total Bars", cc.get('total_bars', 0))
        self._create_metric_card(metrics_frame, "Compliance Rate", cc.get('compliance_rate', 0), "%", color=self.success)
        
        # Status distribution
        status = cc.get('status_distribution', {})
        status_data = {
            "Alert Status": status.get('alert', 0),
            "Warning Status": status.get('warning', 0),
            "Normal Status": status.get('normal', 0)
        }
        self._create_section(scrollable, "⚠️ Status Distribution", status_data)
        
        # Light level stats
        light_stats = cc.get('light_level_stats', {})
        if light_stats:
            light_data = {
                "Minimum Light Level": light_stats.get('min', 0),
                "Maximum Light Level": light_stats.get('max', 0),
                "Average Light Level": light_stats.get('avg', 0)
            }
            self._create_section(scrollable, "Light Level Statistics", light_data)
        
        # Distance stats
        dist_stats = cc.get('distance_stats', {})
        if dist_stats:
            dist_data = {
                "Minimum Distance": f"{dist_stats.get('min', 0)}m",
                "Maximum Distance": f"{dist_stats.get('max', 0)}m",
                "Average Distance": f"{dist_stats.get('avg', 0)}m"
            }
            self._create_section(scrollable, "Distance Statistics", dist_data)
        
        # Alert venues
        alert_venues = cc.get('alert_venues', [])
        if alert_venues:
            section = tk.LabelFrame(scrollable, text="Alert Venues", font=("Arial", 11, "bold"), bg=self.card_bg, fg=self.danger, padx=10, pady=10)
            section.pack(fill=tk.X, padx=10, pady=10)
            
            for venue in alert_venues:
                tk.Label(section, text=f"• {venue}", font=("Arial", 10), bg=self.card_bg, fg=self.text_dark, anchor="w").pack(fill=tk.X, pady=2)
    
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
        
        crowd = report.get('crowdedness_analysis', {})
        
        # Metrics
        metrics_frame = tk.Frame(scrollable, bg=self.bg_color)
        metrics_frame.pack(fill=tk.X, pady=10)
        
        self._create_metric_card(metrics_frame, "Total Venues", crowd.get('total_venues', 0))
        self._create_metric_card(metrics_frame, "Total Capacity", crowd.get('total_capacity', 0), "people")
        
        # Capacity stats
        cap_stats = crowd.get('capacity_stats', {})
        if cap_stats:
            cap_data = {
                "Minimum Capacity": cap_stats.get('min', 0),
                "Maximum Capacity": cap_stats.get('max', 0),
                "Average Capacity": cap_stats.get('avg', 0),
                "Median Capacity": cap_stats.get('median', 0)
            }
            self._create_section(scrollable, "Capacity Statistics", cap_data)
        
        # Venue highlights
        highlights = {
            "Largest Venue": crowd.get('largest_venue', 'N/A'),
            "Smallest Venue": crowd.get('smallest_venue', 'N/A')
        }
        self._create_section(scrollable, "Venue Highlights", highlights)
    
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
        
        customer = report.get('customer_analysis', {})
        
        # Metrics
        metrics_frame = tk.Frame(scrollable, bg=self.bg_color)
        metrics_frame.pack(fill=tk.X, pady=10)
        
        self._create_metric_card(metrics_frame, "Total Bars", customer.get('total_bars', 0))
        self._create_metric_card(metrics_frame, "Good Air Quality", customer.get('good_air_quality_count', 0), color=self.success)
        self._create_metric_card(metrics_frame, "Moderate Air Quality", customer.get('moderate_air_quality_count', 0), color=self.warning)
        self._create_metric_card(metrics_frame, "Poor Air Quality", customer.get('poor_air_quality_count', 0), color=self.danger)
        
        # Air quality stats
        air_stats = customer.get('air_quality_stats', {})
        if air_stats:
            air_data = {
                "Minimum AQI": air_stats.get('min', 0),
                "Maximum AQI": air_stats.get('max', 0),
                "Average AQI": air_stats.get('avg', 0),
                "Median AQI": air_stats.get('median', 0)
            }
            self._create_section(scrollable, "🌿 Air Quality Statistics", air_data)
    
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
        
        police = report.get('police_analysis', {})
        
        # Metrics
        metrics_frame = tk.Frame(scrollable, bg=self.bg_color)
        metrics_frame.pack(fill=tk.X, pady=10)
        
        self._create_metric_card(metrics_frame, "Total Cameras", police.get('total_cameras', 0))
        self._create_metric_card(metrics_frame, "Active Cameras", police.get('active_cameras', 0), color=self.success)
        self._create_metric_card(metrics_frame, "Cameras w/ Alerts", police.get('cameras_with_alerts', 0), color=self.warning)
        self._create_metric_card(metrics_frame, "Total Alerts", police.get('total_alerts', 0), color=self.danger)
        
        # Camera status
        camera_data = {
            "Active Cameras": police.get('active_cameras', 0),
            "Inactive Cameras": police.get('inactive_cameras', 0),
            "Utilization Rate": f"{police.get('camera_utilization_rate', 0)}%"
        }
        self._create_section(scrollable, "Camera Status", camera_data)
        
        # Alert types
        alert_types = police.get('alert_types', {})
        if alert_types:
            self._create_section(scrollable, "Alert Types", alert_types)
        
        # Alerts by location
        loc_alerts = police.get('alerts_by_location', {})
        if loc_alerts:
            self._create_section(scrollable, "Alerts by Location", loc_alerts)
        
        # Most alerts location
        most_alert = police.get('most_alerts_location', 'N/A')
        if most_alert != 'N/A':
            section = tk.LabelFrame(scrollable, text="Highest Alert Location", font=("Arial", 11, "bold"), bg=self.card_bg, fg=self.danger, padx=10, pady=10)
            section.pack(fill=tk.X, padx=10, pady=10)
            tk.Label(section, text=most_alert, font=("Arial", 12, "bold"), bg=self.card_bg, fg=self.danger).pack(pady=5)
    
    def _display_insights(self, report):
    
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
    
    # Handle back button click to return to City Council dashboard.
    def _on_back_clicked(self):
        try:
            # Close the weekly report window
            self.root.destroy()
            
            # Open City Council dashboard
            import tkinter as tk
            from CityCouncil.cityCouncil_model import DashboardModel
            from CityCouncil.cityCouncil_view import DashboardView
            from CityCouncil.cityCouncil_controller import DashboardController
            
            root = tk.Tk()
            root.title("City Council Dashboard")
            root.geometry("1400x900")
            root.configure(bg='#f8f9fd')
            
            model = DashboardModel('CC_barsData.json')
            view = DashboardView(root)
            controller = DashboardController(model, view)
            
            root.mainloop()
            
        except Exception as e:
            print(f"Error navigating back to City Council: {e}")