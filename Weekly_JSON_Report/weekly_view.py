"""
Weekly Report View - UI Layer
Handles all display and user interaction
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Dict, Any, Callable
from pathlib import Path


class WeeklyReportView(tk.Frame):
    """View: Handles UI rendering and user interaction"""
    
    def __init__(self, parent):
        super().__init__(parent, bg="#f0f4f8")
        self.pack(fill=tk.BOTH, expand=True)
        
        self.colors = {
            'primary': '#4da6ff',
            'success': '#10b981',
            'warning': '#fbbf24',
            'danger': '#ef4444',
            'card_bg': '#ffffff',
            'text_dark': '#2c3e50',
            'text_light': '#7f8c8d'
        }
        
        # Callbacks
        self.load_report_callback = None
        self.refresh_callback = None
        self.generate_callback = None
        
        self.create_widgets()
    
    def create_widgets(self):
        """Create the main UI components."""
        self.create_header()
        self.create_main_content()
    
    def create_header(self):
        """Create the header section."""
        header = tk.Frame(self, bg=self.colors['primary'], height=100)
        header.pack(fill=tk.X, padx=20, pady=(20, 0))
        header.pack_propagate(False)
        
        title_frame = tk.Frame(header, bg=self.colors['primary'])
        title_frame.pack(side=tk.LEFT, padx=20, pady=15)
        
        tk.Label(
            title_frame,
            text="Weekly Analytics",
            font=('Arial', 12),
            bg=self.colors['primary'],
            fg='white'
        ).pack(anchor='w')
        
        tk.Label(
            title_frame,
            text="Street of Bars Report",
            font=('Arial', 24, 'bold'),
            bg=self.colors['primary'],
            fg='white'
        ).pack(anchor='w')
        
        buttons_frame = tk.Frame(header, bg=self.colors['primary'])
        buttons_frame.pack(side=tk.RIGHT, padx=20)
        
        self.load_btn = tk.Button(
            buttons_frame,
            text="📂 Load Report",
            font=('Arial', 11, 'bold'),
            bg='white',
            fg=self.colors['text_dark'],
            relief=tk.FLAT,
            padx=15,
            pady=8,
            cursor='hand2',
            command=self._on_load_clicked
        )
        self.load_btn.pack(side=tk.LEFT, padx=5)
        
        self.refresh_btn = tk.Button(
            buttons_frame,
            text="🔄 Refresh",
            font=('Arial', 11, 'bold'),
            bg='white',
            fg=self.colors['text_dark'],
            relief=tk.FLAT,
            padx=15,
            pady=8,
            cursor='hand2',
            command=self._on_refresh_clicked
        )
        self.refresh_btn.pack(side=tk.LEFT, padx=5)
        
        self.generate_btn = tk.Button(
            buttons_frame,
            text="📊 Generate New",
            font=('Arial', 11, 'bold'),
            bg=self.colors['success'],
            fg='white',
            relief=tk.FLAT,
            padx=15,
            pady=8,
            cursor='hand2',
            command=self._on_generate_clicked
        )
        self.generate_btn.pack(side=tk.LEFT, padx=5)
    
    def create_main_content(self):
        """Create the main content area."""
        main_container = tk.Frame(self, bg="#f0f4f8")
        main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Left panel - Summary
        left_panel = tk.Frame(main_container, bg=self.colors['card_bg'], width=350)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, padx=(0, 10))
        left_panel.pack_propagate(False)
        
        self._create_summary_panel(left_panel)
        
        # Right panel - Details
        right_panel = tk.Frame(main_container, bg=self.colors['card_bg'])
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        self._create_details_panel(right_panel)
    
    def _create_summary_panel(self, parent):
        """Create the summary panel."""
        tk.Label(
            parent,
            text="Executive Summary",
            font=('Arial', 16, 'bold'),
            bg=self.colors['card_bg'],
            fg=self.colors['text_dark']
        ).pack(anchor='w', padx=20, pady=(20, 15))
        
        self.metadata_frame = tk.Frame(parent, bg=self.colors['card_bg'])
        self.metadata_frame.pack(fill=tk.X, padx=20, pady=(0, 15))
        
        self.summary_container = tk.Frame(parent, bg=self.colors['card_bg'])
        self.summary_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))
        
        tk.Label(
            parent,
            text="Key Insights",
            font=('Arial', 14, 'bold'),
            bg=self.colors['card_bg'],
            fg=self.colors['text_dark']
        ).pack(anchor='w', padx=20, pady=(10, 10))
        
        insights_container = tk.Frame(parent, bg=self.colors['card_bg'])
        insights_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))
        
        insights_canvas = tk.Canvas(
            insights_container,
            bg=self.colors['card_bg'],
            highlightthickness=0,
            height=200
        )
        scrollbar = ttk.Scrollbar(insights_container, orient=tk.VERTICAL, command=insights_canvas.yview)
        
        self.insights_frame = tk.Frame(insights_canvas, bg=self.colors['card_bg'])
        
        insights_canvas.create_window((0, 0), window=self.insights_frame, anchor='nw')
        insights_canvas.configure(yscrollcommand=scrollbar.set)
        
        insights_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.insights_frame.bind(
            '<Configure>',
            lambda e: insights_canvas.configure(scrollregion=insights_canvas.bbox('all'))
        )
    
    def _create_details_panel(self, parent):
        """Create the details panel with tabs."""
        self.notebook = ttk.Notebook(parent)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        style = ttk.Style()
        style.configure('TNotebook.Tab', padding=[20, 10], font=('Arial', 10, 'bold'))
        
        self.sensor_tab = tk.Frame(self.notebook, bg='white')
        self.council_tab = tk.Frame(self.notebook, bg='white')
        self.crowd_tab = tk.Frame(self.notebook, bg='white')
        self.customer_tab = tk.Frame(self.notebook, bg='white')
        
        self.notebook.add(self.sensor_tab, text='📡 Sensor Data')
        self.notebook.add(self.council_tab, text='🏛️ City Council')
        self.notebook.add(self.crowd_tab, text='👥 Crowdedness')
        self.notebook.add(self.customer_tab, text='🍺 Customer View')
        
        self._create_scrollable_tab(self.sensor_tab, 'sensor')
        self._create_scrollable_tab(self.council_tab, 'council')
        self._create_scrollable_tab(self.crowd_tab, 'crowd')
        self._create_scrollable_tab(self.customer_tab, 'customer')
    
    def _create_scrollable_tab(self, parent, tab_name):
        """Create a scrollable frame for tab content."""
        canvas = tk.Canvas(parent, bg='white', highlightthickness=0)
        scrollbar = ttk.Scrollbar(parent, orient=tk.VERTICAL, command=canvas.yview)
        
        frame = tk.Frame(canvas, bg='white')
        frame.bind(
            '<Configure>',
            lambda e: canvas.configure(scrollregion=canvas.bbox('all'))
        )
        
        canvas.create_window((0, 0), window=frame, anchor='nw')
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        setattr(self, f'{tab_name}_content', frame)
    
    def create_metric_card(self, parent, title, value, subtitle="", color=None):
        """Create a metric card."""
        if color is None:
            color = self.colors['primary']
        
        card = tk.Frame(parent, bg='#f8f9fa', relief=tk.FLAT, bd=1)
        card.pack(fill=tk.X, pady=5)
        
        tk.Label(
            card,
            text=title,
            font=('Arial', 9),
            bg='#f8f9fa',
            fg=self.colors['text_light']
        ).pack(anchor='w', padx=15, pady=(10, 2))
        
        tk.Label(
            card,
            text=str(value),
            font=('Arial', 20, 'bold'),
            bg='#f8f9fa',
            fg=color
        ).pack(anchor='w', padx=15, pady=(0, 2))
        
        if subtitle:
            tk.Label(
                card,
                text=subtitle,
                font=('Arial', 8),
                bg='#f8f9fa',
                fg=self.colors['text_light']
            ).pack(anchor='w', padx=15, pady=(0, 10))
    
    def create_insight_item(self, parent, text):
        """Create an insight item."""
        card = tk.Frame(parent, bg='#f0f9ff', relief=tk.FLAT, bd=1)
        card.pack(fill=tk.X, pady=3)
        
        tk.Label(
            card,
            text=text,
            font=('Arial', 9),
            bg='#f0f9ff',
            fg=self.colors['text_dark'],
            wraplength=280,
            justify=tk.LEFT
        ).pack(anchor='w', padx=12, pady=8)
    
    def display_report(self, report: Dict):
        """Display the loaded report."""
        # Clear existing content
        for widget in self.metadata_frame.winfo_children():
            widget.destroy()
        for widget in self.summary_container.winfo_children():
            widget.destroy()
        for widget in self.insights_frame.winfo_children():
            widget.destroy()
        
        # Display metadata
        metadata = report.get('report_metadata', {})
        generated = metadata.get('generated_at', '')
        try:
            dt_obj = __import__('datetime').datetime.fromisoformat(generated)
            date_str = dt_obj.strftime('%B %d, %Y at %I:%M %p')
        except:
            date_str = generated
        
        tk.Label(
            self.metadata_frame,
            text=f"Generated: {date_str}",
            font=('Arial', 9),
            bg=self.colors['card_bg'],
            fg=self.colors['text_light']
        ).pack(anchor='w')
        
        # Display executive summary
        summary = report.get('executive_summary', {})
        
        self.create_metric_card(
            self.summary_container,
            "Total Events Logged",
            summary.get('total_events_logged', 0),
            "This week"
        )
        
        self.create_metric_card(
            self.summary_container,
            "Venues Monitored",
            summary.get('venues_monitored', 0),
            "Active locations"
        )
        
        alert_count = summary.get('alert_venues', 0)
        self.create_metric_card(
            self.summary_container,
            "Alert Status Venues",
            alert_count,
            "Requires attention",
            color=self.colors['danger'] if alert_count > 0 else self.colors['success']
        )
        
        self.create_metric_card(
            self.summary_container,
            "Compliance Rate",
            f"{summary.get('compliance_percentage', 0)}%",
            "City standards"
        )
        
        self.create_metric_card(
            self.summary_container,
            "Staff Notifications",
            summary.get('staff_notifications', 0),
            "This week"
        )
        
        # Display insights
        insights = report.get('insights', [])
        for insight in insights:
            self.create_insight_item(self.insights_frame, insight)
        
        # Update detail tabs
        self.update_sensor_tab(report.get('sensor_analysis', {}))
        self.update_council_tab(report.get('city_council_analysis', {}))
        self.update_crowd_tab(report.get('crowdedness_analysis', {}))
        self.update_customer_tab(report.get('customer_analysis', {}))
    
    def update_sensor_tab(self, data: Dict):
        """Update sensor data tab."""
        frame = self.sensor_content
        for widget in frame.winfo_children():
            widget.destroy()
        
        tk.Label(
            frame,
            text="Sensor Statistics",
            font=('Arial', 16, 'bold'),
            bg='white',
            fg=self.colors['text_dark']
        ).pack(anchor='w', padx=20, pady=(20, 15))
        
        stats = data.get('sensor_statistics', {})
        
        for sensor_name, sensor_data in stats.items():
            self._create_sensor_section(frame, sensor_name.replace('_', ' ').title(), sensor_data)
    
    def _create_sensor_section(self, parent, title, data: Dict):
        """Create a section for sensor data."""
        section = tk.Frame(parent, bg='#f8f9fa', relief=tk.FLAT, bd=1)
        section.pack(fill=tk.X, padx=20, pady=5)
        
        tk.Label(
            section,
            text=title,
            font=('Arial', 12, 'bold'),
            bg='#f8f9fa',
            fg=self.colors['text_dark']
        ).pack(anchor='w', padx=15, pady=(12, 5))
        
        info_frame = tk.Frame(section, bg='#f8f9fa')
        info_frame.pack(fill=tk.X, padx=15, pady=(0, 12))
        
        tk.Label(
            info_frame,
            text=f"Min: {data.get('min', 0)}  |  Max: {data.get('max', 0)}  |  Avg: {data.get('avg', 0)}  |  Readings: {data.get('count', 0)}",
            font=('Arial', 9),
            bg='#f8f9fa',
            fg=self.colors['text_light']
        ).pack(anchor='w')
    
    def update_council_tab(self, data: Dict):
        """Update city council tab."""
        frame = self.council_content
        for widget in frame.winfo_children():
            widget.destroy()
        
        tk.Label(
            frame,
            text="City Council Overview",
            font=('Arial', 16, 'bold'),
            bg='white',
            fg=self.colors['text_dark']
        ).pack(anchor='w', padx=20, pady=(20, 15))
        
        status = data.get('status_distribution', {})
        status_frame = tk.Frame(frame, bg='#f8f9fa', relief=tk.FLAT)
        status_frame.pack(fill=tk.X, padx=20, pady=5)
        
        tk.Label(
            status_frame,
            text=f"🚨 Alerts: {status.get('alert', 0)}  |  ⚠️ Warnings: {status.get('warning', 0)}  |  ✅ Normal: {status.get('normal', 0)}",
            font=('Arial', 11),
            bg='#f8f9fa',
            fg=self.colors['text_dark']
        ).pack(padx=15, pady=12)
        
        bars = data.get('bars', [])
        if bars:
            for bar in bars:
                self._create_bar_item(frame, bar)
    
    def _create_bar_item(self, parent, bar: Dict):
        """Create a bar item display."""
        status_colors = {
            'alert': self.colors['danger'],
            'warning': self.colors['warning'],
            'normal': self.colors['success']
        }
        
        item = tk.Frame(parent, bg='#f8f9fa', relief=tk.FLAT, bd=1)
        item.pack(fill=tk.X, padx=20, pady=3)
        
        header = tk.Frame(item, bg='#f8f9fa')
        header.pack(fill=tk.X, padx=15, pady=(10, 5))
        
        tk.Label(
            header,
            text=bar.get('name', 'Unknown'),
            font=('Arial', 11, 'bold'),
            bg='#f8f9fa',
            fg=self.colors['text_dark']
        ).pack(side=tk.LEFT)
        
        status = bar.get('status', 'normal')
        tk.Label(
            header,
            text=status.upper(),
            font=('Arial', 8, 'bold'),
            bg=status_colors.get(status, self.colors['text_light']),
            fg='white',
            padx=8,
            pady=2
        ).pack(side=tk.RIGHT)
        
        details = f"📍 {bar.get('address', 'N/A')} | 💡 Light: {bar.get('light_level', 0)} | 📏 Distance: {bar.get('distance', 0)}m"
        tk.Label(
            item,
            text=details,
            font=('Arial', 8),
            bg='#f8f9fa',
            fg=self.colors['text_light']
        ).pack(anchor='w', padx=15, pady=(0, 10))
    
    def update_crowd_tab(self, data: Dict):
        """Update crowdedness tab."""
        frame = self.crowd_content
        for widget in frame.winfo_children():
            widget.destroy()
        
        tk.Label(
            frame,
            text="Crowdedness Analysis",
            font=('Arial', 16, 'bold'),
            bg='white',
            fg=self.colors['text_dark']
        ).pack(anchor='w', padx=20, pady=(20, 15))
        
        summary_frame = tk.Frame(frame, bg='#f8f9fa', relief=tk.FLAT)
        summary_frame.pack(fill=tk.X, padx=20, pady=5)
        
        summary_text = f"Total Venues: {data.get('total_venues', 0)} | "
        summary_text += f"Total Capacity: {data.get('total_capacity', 0)} | "
        summary_text += f"Average Capacity: {data.get('average_capacity', 0)}"
        
        tk.Label(
            summary_frame,
            text=summary_text,
            font=('Arial', 10),
            bg='#f8f9fa',
            fg=self.colors['text_dark']
        ).pack(padx=15, pady=12)
    
    def update_customer_tab(self, data: Dict):
        """Update customer view tab."""
        frame = self.customer_content
        for widget in frame.winfo_children():
            widget.destroy()
        
        tk.Label(
            frame,
            text="Customer Experience Data",
            font=('Arial', 16, 'bold'),
            bg='white',
            fg=self.colors['text_dark']
        ).pack(anchor='w', padx=20, pady=(20, 15))
        
        aqi_frame = tk.Frame(frame, bg='#f8f9fa', relief=tk.FLAT)
        aqi_frame.pack(fill=tk.X, padx=20, pady=5)
        
        avg_aqi = data.get('average_aqi', 0)
        aqi_range = data.get('air_quality_range', {})
        
        aqi_text = f"Average AQI: {avg_aqi} | Range: {aqi_range.get('min', 0)} - {aqi_range.get('max', 0)}"
        
        tk.Label(
            aqi_frame,
            text=aqi_text,
            font=('Arial', 10),
            bg='#f8f9fa',
            fg=self.colors['text_dark']
        ).pack(padx=15, pady=12)
    
    def show_message(self, title: str, message: str, msg_type: str = "info"):
        """Show a message dialog."""
        if msg_type == "error":
            messagebox.showerror(title, message)
        elif msg_type == "warning":
            messagebox.showwarning(title, message)
        else:
            messagebox.showinfo(title, message)
    
    def get_file_path(self, title: str, initialdir: Path) -> Path:
        """Open file dialog to get file path."""
        filepath = filedialog.askopenfilename(
            title=title,
            initialdir=initialdir,
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        return Path(filepath) if filepath else None
    
    def set_load_report_callback(self, callback: Callable):
        """Set callback for load report button."""
        self.load_report_callback = callback
    
    def set_refresh_callback(self, callback: Callable):
        """Set callback for refresh button."""
        self.refresh_callback = callback
    
    def set_generate_callback(self, callback: Callable):
        """Set callback for generate button."""
        self.generate_callback = callback
    
    def _on_load_clicked(self):
        """Handle load button click."""
        if self.load_report_callback:
            self.load_report_callback()
    
    def _on_refresh_clicked(self):
        """Handle refresh button click."""
        if self.refresh_callback:
            self.refresh_callback()
    
    def _on_generate_clicked(self):
        """Handle generate button click."""
        if self.generate_callback:
            self.generate_callback()
