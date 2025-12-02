from datetime import datetime
from police_model import SurveillanceModel
from police_view import SurveillanceView
from tkinter import messagebox


class SurveillanceController:
    def __init__(self, model: SurveillanceModel, view: SurveillanceView):
        self.model = model
        self.view = view
        self.showing_alerts_only = False

        # Register as observer
        self.model.add_observer(self.on_model_change)

        # Bind view events
        self.view.bind_all_cameras_tab(self.on_all_cameras_clicked)
        self.view.bind_alerts_tab(self.on_alerts_clicked)
        self.view.bind_alerts_button(self.on_alerts_button_clicked)
        self.view.bind_camera_card_click(self.on_camera_card_clicked)
        self.view.bind_active_card_click(self.on_active_card_clicked)
        self.view.bind_alert_card_click(self.on_alert_card_clicked)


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

        # Update the selected camera info
        if self.model.selected_camera:
            self.view.update_camera_info(self.model.selected_camera)

        # Update alerts display
        self.view.update_alerts_display(self.model.alerts)

    def on_all_cameras_clicked(self):
        print("All Cameras tab clicked")
        self.showing_alerts_only = False
        camera_list = "\n".join([f"Camera {cam.camera_id}: {cam.name} - {cam.location}"
                                 for cam in self.model.cameras])
        messagebox.showinfo("All Cameras",
                            f"Total Cameras: {len(self.model.cameras)}\n\n{camera_list}")

    def on_alerts_clicked(self):
        # Show only the cameras with alerts
        print("Alerts Only tab clicked")
        self.showing_alerts_only = True
        alert_cameras = self.model.get_alerts_only_cameras()

        if alert_cameras:
            camera_list = "\n".join([f"Camera {cam.camera_id}: {cam.name} - {cam.location}"
                                     for cam in alert_cameras])
            messagebox.showwarning("Cameras with Alerts",
                                   f"Cameras with alerts: {len(alert_cameras)}\n\n{camera_list}")
        else:
            messagebox.showinfo("Cameras with Alerts", "No cameras have active alerts.")

    def on_alerts_button_clicked(self):
        # Show alert details
        if not self.model.alerts:
            messagebox.showinfo("Alerts", "No alerts at this time.")
            return

        alert_details = ""
        for alert in self.model.alerts:
            camera = next((cam for cam in self.model.cameras
                           if cam.camera_id == alert.camera_id), None)
            camera_name = camera.name if camera else f"Camera {alert.camera_id}"

            alert_details += f"[{alert.alert_type.upper()}] {camera_name}\n"
            alert_details += f"{alert.message}\n"
            alert_details += f"{alert.timestamp}\n"
            alert_details += "-" * 50 + "\n\n"

        messagebox.showwarning("All Alerts", alert_details)

    def on_camera_card_clicked(self):
        # Information about cameras
        camera_details = f"Total Cameras: {self.model.get_total_cameras()}\n\n"
        camera_details += "Camera List:\n" + "=" * 40 + "\n"

        for cam in self.model.cameras:
            status = "Active" if cam.is_active else "Inactive"
            alert_status = "⚠ HAS ALERTS" if cam.has_alert else "✓ No Alerts"
            camera_details += f"\nCamera {cam.camera_id}: {cam.name}\n"
            camera_details += f"  Location: {cam.location}\n"
            camera_details += f"  Address: {cam.address}\n"
            camera_details += f"  Status: {status} | {alert_status}\n"

        messagebox.showinfo("Camera Details", camera_details)

    def on_active_card_clicked(self):
        active_cams = [cam for cam in self.model.cameras if cam.is_active]
        inactive_cams = [cam for cam in self.model.cameras if not cam.is_active]

        details = f"Active Cameras: {len(active_cams)}\n"
        details += f"Inactive Cameras: {len(inactive_cams)}\n\n"

        if active_cams:
            details += "ACTIVE:\n" + "=" * 40 + "\n"
            for cam in active_cams:
                details += f"• Camera {cam.camera_id}: {cam.name}\n"

        if inactive_cams:
            details += "\nINACTIVE:\n" + "=" * 40 + "\n"
            for cam in inactive_cams:
                details += f"• Camera {cam.camera_id}: {cam.name}\n"

        messagebox.showinfo("Camera Status", details)

    def on_alert_card_clicked(self):
        if not self.model.alerts:
            messagebox.showinfo("Alerts", "No alerts at this time.")
            return

        details = f"Total Alerts: {len(self.model.alerts)}\n\n"

        # Group alerts by type
        alert_types = {}
        for alert in self.model.alerts:
            if alert.alert_type not in alert_types:
                alert_types[alert.alert_type] = []
            alert_types[alert.alert_type].append(alert)

        for alert_type, alerts in alert_types.items():
            details += f"{alert_type.upper()}: {len(alerts)} alert(s)\n"
            details += "=" * 40 + "\n"
            for alert in alerts:
                camera = next((cam for cam in self.model.cameras
                               if cam.camera_id == alert.camera_id), None)
                camera_name = camera.name if camera else f"Camera {alert.camera_id}"
                details += f"  • {camera_name}\n"
                details += f"    {alert.message}\n"
                details += f"    {alert.timestamp}\n\n"

        messagebox.showwarning("Alert Details", details)

   # Crowd density
    def update_crowd_density(self, bar_name: str, density: int):
        """
        Update crowd density for a specific bar/camera and trigger police alert.
        """
        # Update model's density values
        for cam in self.model.cameras:
            if cam.name == bar_name:
                # Add density attribute dynamically if not in camera object
                if not hasattr(cam, "crowd_density"):
                    cam.crowd_density = 0

                cam.crowd_density = density

               # Pop up alert
                if density >= 85:
                    messagebox.showwarning(
                        "🚨 Police Crowd Alert",
                        f"{bar_name} has reached {density}% crowd density!"
                    )

                break

        # Refresh police view
        self.update_view()


    def update_time_display(self):
        current_time = datetime.now().strftime("%H:%M:%S")
        self.view.update_time(current_time)
        self.view.root.after(1000, self.update_time_display)

    def start_time_update(self):
        self.update_time_display()