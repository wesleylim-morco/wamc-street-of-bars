from datetime import datetime
from police_model import SurveillanceModel
from police_view import SurveillanceView


class SurveillanceController:
    def __init__(self, model: SurveillanceModel, view: SurveillanceView):
        self.model = model
        self.view = view

        # Register as observer
        self.model.add_observer(self.on_model_change)

        # Bind view events
        self.view.bind_all_cameras_tab(self.on_all_cameras_clicked)
        self.view.bind_alerts_tab(self.on_alerts_clicked)

        # Initialize view
        self.update_view()
        self.start_time_update()

    def on_model_change(self):
        self.update_view()

    def update_view(self):
        # Update stats
        self.view.update_stats(
            self.model.get_total_cameras(),
            self.model.get_active_cameras(),
            self.model.get_total_alerts()
        )

        # Update selected camera info
        if self.model.selected_camera:
            self.view.update_camera_info(self.model.selected_camera)

    def on_all_cameras_clicked(self):
        print("All Cameras tab clicked")
        # Could implement filtering logic here

    def on_alerts_clicked(self):
        print("Alerts Only tab clicked")
        alerts = self.model.get_alerts_only_cameras()
        print(f"Found {len(alerts)} cameras with alerts")
        # Could implement filtering logic here in future (maybe)

    def update_time_display(self):
        current_time = datetime.now().strftime("%H:%M:%S")
        self.view.update_time(current_time)
        self.view.root.after(1000, self.update_time_display)

    def start_time_update(self):
        self.update_time_display()