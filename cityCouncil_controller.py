from cityCouncil_model import DashboardModel
from cityCouncil_view import DashboardView
from tkinter import messagebox
import time


class DashboardController:
    """Controller: Handles user interactions and updates"""

    def __init__(self, model: DashboardModel, view: DashboardView):
        self.model = model
        self.view = view
        self.current_filter = 'all'

        # NEW — Track last known light states per bar
        self.last_light_states = {}  # { bar_name: True/False }

        # Connect model to view
        self.model.attach(self.on_data_changed)

        # Setup event handlers
        self.setup_handlers()

        # Initial data load
        self.on_data_changed()

    def setup_handlers(self):
        """Setup event handlers for UI interactions"""
        self.view.filter_buttons['all'].config(command=lambda: self.apply_filter('all'))
        self.view.filter_buttons['alert'].config(command=lambda: self.apply_filter('alert'))
        self.view.filter_buttons['warning'].config(command=lambda: self.apply_filter('warning'))
        self.view.refresh_btn.config(command=self.refresh_data)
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

    # ===========================================================
    # 🔥 CHECK LDR LIGHT LEVEL CHANGES (NEW FEATURE)
    # ===========================================================
    def check_light_alerts(self, bars):
        """
        Detect ON/OFF transitions for lights.

        ON  = light_level <= 39
        OFF = light_level > 39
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

    # ===========================================================
    # MODEL → VIEW UPDATES
    # ===========================================================
    def on_data_changed(self):
        stats = self.model.get_statistics()
        self.view.update_statistics(stats)

        self.view.filter_buttons['alert'].config(text=f"Alerts ({stats['alerts']})")
        self.view.filter_buttons['warning'].config(text=f"Warnings ({stats['warnings']})")

        bars = self.model.get_bars()

        # 🔥 Our new light ON/OFF sensor popup check
        self.check_light_alerts(bars)

        self.update_bars_display()

    def update_bars_display(self):
        if self.current_filter == 'all':
            bars = self.model.get_bars()
        else:
            bars = self.model.get_bars(filter_status=self.current_filter)

        self.view.update_bars_list(bars, self.model.error_message)


# ===============================================================
# ====== SECOND CONTROLLER (YOUR ORIGINAL CODE - RESTORED) ======
# ===============================================================

# Sprint 3:
# In cityCouncil_controller.py

# Assuming your main class is CityCouncilController
class CityCouncilController:
    # ... (Your existing __init__ method) ...
    def __init__(self, model, view):
        self.model = model
        self.view = view
        self.active_alerts = []  # To store the current list of alerts
        # Link UI actions to controller methods
        self.view.set_search_command(self.handle_search)
        self.view.set_alerts_command(self.show_all_alerts)
        self.view.set_popup_ack_command(self.acknowledge_alert)
        # Start continuous alert checking (will be called from main.py)

    def handle_search(self, query):
        """Handles the search logic and updates the view."""
        # This is a simplified search (e.g., search by bar name)
        all_data = self.model.load_data()  # Assuming this loads all data from the JSON

        if not query:
            self.view.update_dashboard_data(all_data)
            return

        filtered_data = [
            record for record in all_data
            if query.lower() in record.get('name', '').lower()
        ]

        self.view.update_dashboard_data(filtered_data)

    def check_alerts(self):
        """Periodically checks the model for new alerts and updates the view."""
        current_data = self.model.load_data()
        new_alerts = self.model.check_for_alerts(current_data)

        new_unseen_alerts = [
            alert for alert in new_alerts
            if alert['id'] not in [a['id'] for a in self.active_alerts]
        ]

        if new_unseen_alerts:
            self.active_alerts = new_alerts
            first_new_alert = new_unseen_alerts[0]
            self.view.display_central_popup_alert(first_new_alert)
            self.view.set_alert_status(True)
        elif new_alerts and not self.active_alerts:
            self.active_alerts = new_alerts
            self.view.set_alert_status(True)
        elif not new_alerts:
            self.active_alerts = []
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
        self.view.update_dashboard_data(self.model.load_data())
        print(f"Alert {alert_id} acknowledged.")
