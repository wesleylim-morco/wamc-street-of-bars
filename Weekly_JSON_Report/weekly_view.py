import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

class WeeklyReportView:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Weekly Report Viewer - Smart City Bar Monitoring")
        self.root.geometry("1200x750")
        self.model_callback, self.controller_callback = None, None
        self._setup_ui()
    
    def set_model_callback(self, callback): self.model_callback = callback
    def set_controller_callback(self, callback): self.controller_callback = callback
    
    def _setup_ui(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Generate New Report", command=lambda: self.controller_callback("generate") if self.controller_callback else None)
        file_menu.add_command(label="Load Report", command=lambda: self.controller_callback("load") if self.controller_callback else None)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        
        top_frame = ttk.Frame(self.root)
        top_frame.pack(side=tk.TOP, fill=tk.X, padx=10, pady=5)
        ttk.Label(top_frame, text="Report File:").pack(side=tk.LEFT, padx=5)
        self.file_label = ttk.Label(top_frame, text="None loaded", foreground="gray")
        self.file_label.pack(side=tk.LEFT, padx=5)
        ttk.Button(top_frame, text="Load Report", command=lambda: self.controller_callback("load") if self.controller_callback else None).pack(side=tk.LEFT, padx=5)
        ttk.Button(top_frame, text="Generate New", command=lambda: self.controller_callback("generate") if self.controller_callback else None).pack(side=tk.LEFT, padx=5)
        
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        self.tabs = {}
        for tab_name in ["Summary", "Sensor Analysis", "City Council", "Crowdedness", "Customer", "Insights"]:
            tab_frame = ttk.Frame(self.notebook)
            self.notebook.add(tab_frame, text=tab_name)
            self.tabs[tab_name] = tab_frame
    
    def _create_metric_card(self, parent, title, value, unit=""):
        frame = ttk.LabelFrame(parent, text=title)
        frame.pack(fill=tk.X, padx=5, pady=5)
        ttk.Label(frame, text=f"{value} {unit}".strip(), font=("Arial", 14, "bold")).pack(pady=10)
        return frame
    
    def _create_section(self, parent, title):
        section = ttk.LabelFrame(parent, text=title)
        section.pack(fill=tk.X, padx=5, pady=5)
        return section
    
    def display_report(self, report):
        if not report: 
            messagebox.showwarning("Empty Report", "No report data to display.")
            return
        
        self.file_label.config(text=report.get('report_metadata', {}).get('generated_at', 'Unknown'), foreground="black")
        
        for frame in self.tabs.values(): [w.destroy() for w in frame.winfo_children()]
        
        summary = report.get('executive_summary', {})
        summary_frame = ttk.Frame(self.tabs["Summary"])
        summary_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        for key, val in summary.items(): self._create_metric_card(summary_frame, key.replace('_', ' ').title(), val)
        
        sensor = report.get('sensor_analysis', {})
        sensor_frame = ttk.Frame(self.tabs["Sensor Analysis"])
        sensor_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self._create_metric_card(sensor_frame, "Total Logs", sensor.get('total_logs', 0))
        self._create_metric_card(sensor_frame, "Staff Notifications", sensor.get('staff_notifications', 0))
        lighting = sensor.get('lighting', {})
        self._create_metric_card(sensor_frame, "Lighting On", lighting.get('transitions_on', 0))
        self._create_metric_card(sensor_frame, "Lighting Off", lighting.get('transitions_off', 0))
        stats = sensor.get('sensor_statistics', {})
        for sensor_type, data in stats.items(): [self._create_metric_card(sensor_frame, f"{sensor_type.title()} - {k}", data.get(k, 0)) for k in ['min', 'max', 'avg']]
        
        cc = report.get('city_council_analysis', {})
        cc_frame = ttk.Frame(self.tabs["City Council"])
        cc_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self._create_metric_card(cc_frame, "Total Bars", cc.get('total_bars', 0))
        self._create_metric_card(cc_frame, "Compliance Rate", cc.get('compliance_rate', 0), "%")
        status = cc.get('status_distribution', {})
        for status_type, count in status.items(): self._create_metric_card(cc_frame, f"Status: {status_type.title()}", count)
        
        crowd = report.get('crowdedness_analysis', {})
        crowd_frame = ttk.Frame(self.tabs["Crowdedness"])
        crowd_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self._create_metric_card(crowd_frame, "Total Venues", crowd.get('total_venues', 0))
        self._create_metric_card(crowd_frame, "Total Capacity", crowd.get('total_capacity', 0))
        self._create_metric_card(crowd_frame, "Average Capacity", crowd.get('average_capacity', 0))
        
        customer = report.get('customer_analysis', {})
        customer_frame = ttk.Frame(self.tabs["Customer"])
        customer_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self._create_metric_card(customer_frame, "Total Bars", customer.get('total_bars', 0))
        self._create_metric_card(customer_frame, "Average AQI", customer.get('average_aqi', 0))
        aqi_range = customer.get('air_quality_range', {})
        self._create_metric_card(customer_frame, "AQI Min", aqi_range.get('min', 0))
        self._create_metric_card(customer_frame, "AQI Max", aqi_range.get('max', 0))
        
        insights_frame = ttk.Frame(self.tabs["Insights"])
        insights_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        for insight in report.get('insights', []): ttk.Label(insights_frame, text=insight, wraplength=500, justify=tk.LEFT).pack(anchor=tk.W, pady=5)
    
    def show_success(self, msg): messagebox.showinfo("Success", msg)
    def show_error(self, msg): messagebox.showerror("Error", msg)
