from CityCouncil.cityCouncil_model import DashboardModel
from CityCouncil.cityCouncil_view import DashboardView
from tkinter import messagebox
import time
import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from CrowdnessMap.mapMain import open_map


class DashboardController:
    
    def __init__(self, model: DashboardModel, view: DashboardView):
        self.model = model
        self.view = view
        self.current_filter = 'all'

        # Track last known light states per bar
        self.last_light_states = {}  # { bar_name: True/False }
        # Active alerts for popup / alerts window
        self.active_alerts = []

        # Bind Crowdedness Map button
        if hasattr(self.view, "map_button"):
            self.view.map_button.config(command=self.open_map_window)

        #Bind Weekly Report Button
        if hasattr(self.view, "weekly_report_button"):
            self.view.weekly_report_button.config(command=self.open_weekly_report)
        
        # Connect model to view
        self.model.attach(self.on_data_changed)
        
        # Setup event handlers
        self.setup_handlers()
        
        # Initial data load
        self.on_data_changed()

        # Bind Weekly Report button
        if hasattr(self.view, "weekly_report_button"):
            self.view.weekly_report_button.config(command=self.open_weekly_report)
    
    # Opens the crowdedness map window using the shared function
    def open_map_window(self): 
        try:
            open_map()
        except Exception as e:
            print(f"Error opening crowdedness map: {e}")
    
    def setup_handlers(self):
        self.view.filter_buttons['all'].config(command=lambda: self.apply_filter('all'))
        self.view.filter_buttons['alert'].config(command=lambda: self.apply_filter('alert'))
        self.view.filter_buttons['warning'].config(command=lambda: self.apply_filter('warning'))
        
        # Refresh button
        self.view.refresh_btn.config(command=self.refresh_data)
        
        # Update button styles
        self.update_filter_buttons()
    
    def apply_filter(self, filter_type):
        self.current_filter = filter_type
        self.update_filter_buttons()
        self.update_bars_display()
    
    def update_filter_buttons(self):
        for key, btn in self.view.filter_buttons.items():
            if key == self.current_filter:
                btn.config(bg=self.view.blue, fg='white')
            else:
                btn.config(bg='#e8e8e8', fg='#34495e')
    
    def refresh_data(self):
        self.model.refresh_data()
        self.view.refresh_btn.config(text="✓ Refreshed!")
        self.view.after(2000, lambda: self.view.refresh_btn.config(text="🔄 Refresh Data"))
    
    def on_data_changed(self):#handle data changes
        # Update statistics
        stats = self.model.get_statistics()
        self.view.update_statistics(stats)
        
        # Update filter button labels
        self.view.filter_buttons['alert'].config(text=f"Alerts ({stats['alerts']})")
        self.view.filter_buttons['warning'].config(text=f"Warnings ({stats['warnings']})")
        
        # Update bars display
        self.update_bars_display()
    
    # Update the bars list based on current filter
    def update_bars_display(self): 
        if self.current_filter == 'all':
            bars = self.model.get_bars()
        else:
            bars = self.model.get_bars(filter_status=self.current_filter)
        
        self.view.update_bars_list(bars, self.model.error_message)


    def check_light_alerts(self, bars):
        """
        Monitors light levels per bar. When a bar crosses threshold ON/OFF,
        raise a popup notification (using tkinter.messagebox).
        
        We assume:
        - level <= 39  → lights ON
        - level >  39  → lights OFF
        """
        for bar in bars:
            name = bar.get("name")
            level = bar.get("light_level", 100)

            is_low_now = level <= 39  # Means lights ON
            was_low_before = self.last_light_states.get(name)

            # First time seeing this bar → store state but no popup
            if was_low_before is None:
                self.last_light_states[name] = is_low_now
                continue

            # ===== LIGHTS TURNED ON =====
            if is_low_now and not was_low_before:
                messagebox.showinfo("Lighting Update", f"Lights turned ON at {name}")

            # ===== LIGHTS TURNED OFF =====
            if not is_low_now and was_low_before:
                messagebox.showinfo("Lighting Update", f"Lights turned OFF at {name}")

            # Save state
            self.last_light_states[name] = is_low_now

    # Handles the search logic and updates the view
    def handle_search(self, query):

        all_data = self.model.load_data()  # Assuming this loads all data from the JSON

        if not query:
            self.view.update_bars_list(all_data.get('bars', []), self.model.error_message)
            return

        filtered_data = [
            record for record in all_data.get('bars', [])
            if query.lower() in record.get('name', '').lower()
        ]

        self.view.update_bars_list(filtered_data, self.model.error_message)

    def check_alerts(self): #Periodically checks the model for new alerts and updates the view.

        current_data = self.model.load_data()
        new_alerts = self.model.check_for_alerts(current_data.get('bars', []))

        new_unseen_alerts = [
            alert for alert in new_alerts
            if alert['id'] not in [a['id'] for a in self.active_alerts]
        ]

        if new_unseen_alerts:
            # Merge them into active alerts
            self.active_alerts.extend(new_unseen_alerts)
            # Inform the view that there are alerts
            self.view.set_alert_status(True)
            # Show the most critical one in a central popup
            critical_alert = new_unseen_alerts[0]
            self.view.display_central_popup_alert(critical_alert)

        # If there are no alerts at all, update the view
        if not new_alerts:
            self.view.set_alert_status(False)

        return len(new_alerts) > 0

    def show_all_alerts(self):
        if self.active_alerts:
            self.view.display_alerts_window(self.active_alerts)
        else:
            self.view.display_no_alerts_message()

    def acknowledge_alert(self, alert_id):
        self.active_alerts = []
        self.view.set_alert_status(False)
        self.view.hide_central_popup_alert()
        self.view.update_bars_list(self.model.load_data().get('bars', []), self.model.error_message)
        print(f"Alert {alert_id} acknowledged.")


    """
    WEEKLY REPORT DASHBOARD FOR SPRINT 4
    """
    def open_weekly_report(self):
    #Opens the Weekly Report dashboard
        try:
            import tkinter as tk
            import os
            import sys
            
            # Ensure WeeklyReport path is accessible
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            weekly_report_dir = os.path.join(base_dir, "WeeklyReport")
            
            if weekly_report_dir not in sys.path:
                sys.path.insert(0, weekly_report_dir)
            
            # Import MVC components
            from weekly_model import WeeklyReportModel
            from weekly_view import WeeklyReportView
            from weekly_controller import WeeklyReportController
            
            # Create new window
            report_window = tk.Toplevel(self.view.root)
            report_window.title("Weekly Report Dashboard")
            report_window.geometry("1300x850")
            
            # Create MVC components
            report_model = WeeklyReportModel()
            report_view = WeeklyReportView(report_window)
            report_controller = WeeklyReportController(report_model, report_view)
            
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror("Error", f"Failed to open Weekly Report:\n{str(e)}")

    def open_weekly_report(self):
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

