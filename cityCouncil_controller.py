from cityCouncil_model import DashboardModel
from cityCouncil_view import DashboardView


class DashboardController:
    """Controller: Handles user interactions and updates"""
    
    def __init__(self, model: DashboardModel, view: DashboardView):
        self.model = model
        self.view = view
        self.current_filter = 'all'
        
        # Connect model to view
        self.model.attach(self.on_data_changed)
        
        # Setup event handlers
        self.setup_handlers()
        
        # Initial data load
        self.on_data_changed()
    
    def setup_handlers(self):
        """Setup event handlers for UI interactions"""
        # Filter buttons
        self.view.filter_buttons['all'].config(command=lambda: self.apply_filter('all'))
        self.view.filter_buttons['alert'].config(command=lambda: self.apply_filter('alert'))
        self.view.filter_buttons['warning'].config(command=lambda: self.apply_filter('warning'))
        
        # Refresh button
        self.view.refresh_btn.config(command=self.refresh_data)
        
        # Update button styles
        self.update_filter_buttons()
    
    def apply_filter(self, filter_type):
        """Apply filter to bars list"""
        self.current_filter = filter_type
        self.update_filter_buttons()
        self.update_bars_display()
    
    def update_filter_buttons(self):
        """Update filter button styles"""
        for key, btn in self.view.filter_buttons.items():
            if key == self.current_filter:
                btn.config(bg=self.view.blue, fg='white')
            else:
                btn.config(bg='#e8e8e8', fg='#34495e')
    
    def refresh_data(self):
        """Refresh data from file"""
        self.model.refresh_data()
        self.view.refresh_btn.config(text="✓ Refreshed!")
        self.view.after(2000, lambda: self.view.refresh_btn.config(text="🔄 Refresh Data"))
    
    def on_data_changed(self):
        """Handle data changes"""
        # Update statistics
        stats = self.model.get_statistics()
        self.view.update_statistics(stats)
        
        # Update filter button labels
        self.view.filter_buttons['alert'].config(text=f"Alerts ({stats['alerts']})")
        self.view.filter_buttons['warning'].config(text=f"Warnings ({stats['warnings']})")
        
        # Update bars display
        self.update_bars_display()
    
    def update_bars_display(self):
        """Update the bars list based on current filter"""
        if self.current_filter == 'all':
            bars = self.model.get_bars()
        else:
            bars = self.model.get_bars(filter_status=self.current_filter)
        
        self.view.update_bars_list(bars, self.model.error_message)

    #Sprint 3: 
    # In cityCouncil_controller.py

# Assuming your main class is CityCouncilController
import time

class CityCouncilController:
    # ... (Your existing __init__ method) ...
    def __init__(self, model, view):
        self.model = model
        self.view = view
        self.active_alerts = [] # To store the current list of alerts
        # Link UI actions to controller methods
        self.view.set_search_command(self.handle_search)
        self.view.set_alerts_command(self.show_all_alerts)
        self.view.set_popup_ack_command(self.acknowledge_alert)
        # Start continuous alert checking (will be called from main.py)

        """
        Sprint 4 Weekly Report Button
        """
        if hasattr(self.view, "weekly_report_button"):
            self.view.weekly_report_button.config(command=self.open_weekly_report)

    def open_weekly_report(self):
        """
        Opens the Weekly Report dashboard.
        """
        try:
            # Import the weekly report modules
            import sys
            import os
            sys.path.append(os.path.dirname(os.path.dirname(__file__)))
            
            from Weekly_JSON_Report.weekly_model import WeeklyReportModel
            from Weekly_JSON_Report.weekly_view import WeeklyReportView
            from Weekly_JSON_Report.weekly_controller import WeeklyReportController
            
            # Create new window for Weekly Report
            import tkinter as tk
            weekly_window = tk.Toplevel(self.view.master)
            weekly_window.title("Weekly Report")
            
            # Create MVC components
            model = WeeklyReportModel()
            view = WeeklyReportView(weekly_window)
            controller = WeeklyReportController(model, view)
            
        except Exception as e:
            print(f"Error opening Weekly Report: {e}")

        
    def handle_search(self, query):
        """Handles the search logic and updates the view."""
        # This is a simplified search (e.g., search by bar name)
        all_data = self.model.load_data() # Assuming this loads all data from the JSON
        
        if not query:
            # If search is empty, show all data
            self.view.update_dashboard_data(all_data)
            return

        # Simple case-insensitive search by 'name' key
        filtered_data = [
            record for record in all_data
            if query.lower() in record.get('name', '').lower()
        ]
        
        self.view.update_dashboard_data(filtered_data)
        
    def check_alerts(self):
        """Periodically checks the model for new alerts and updates the view."""
        current_data = self.model.load_data() 
        new_alerts = self.model.check_for_alerts(current_data)
        
        # Determine which alerts are truly new (not in active_alerts)
        new_unseen_alerts = [
            alert for alert in new_alerts 
            if alert['id'] not in [a['id'] for a in self.active_alerts]
        ]

        if new_unseen_alerts:
            self.active_alerts = new_alerts # Update the list of active alerts
            # Trigger the main visual pop-up for the *first* new alert
            first_new_alert = new_unseen_alerts[0]
            self.view.display_central_popup_alert(first_new_alert)
            # Update the main dashboard color/status to indicate an alert
            self.view.set_alert_status(True)
        elif new_alerts and not self.active_alerts:
             # Case where alerts exist, but the system just started or was reset
            self.active_alerts = new_alerts 
            self.view.set_alert_status(True)
        elif not new_alerts:
            # No alerts active
            self.active_alerts = []
            self.view.set_alert_status(False)
            
        return len(new_alerts) > 0 # Return True if any alerts are active

    def show_all_alerts(self):
        """Displays a full list of all active alerts."""
        if self.active_alerts:
            # In a real app, you would pass a formatted list to the view
            self.view.display_alerts_window(self.active_alerts)
        else:
            self.view.display_no_alerts_message()

    def acknowledge_alert(self, alert_id):
        """Marks an alert as acknowledged (for the popup)."""
        # For simplicity, we just clear the list and reset the status
        # In a production app, you would only mark the specific alert as acknowledged
        self.active_alerts = []
        self.view.set_alert_status(False)
        self.view.hide_central_popup_alert()
        self.view.update_dashboard_data(self.model.load_data())
        print(f"Alert {alert_id} acknowledged.")

    # ... (Your other existing methods) ...