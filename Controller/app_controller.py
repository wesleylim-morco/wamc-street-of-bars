import json
import tkinter as tk
import threading
import time
from tkinter import messagebox, filedialog
from datetime import datetime
from pathlib import Path

from owner_sources import DataSaver, DATA_FILE

from Model.app_state import AppModel, WeeklyReportModel
from Views.LoginView import LoginView
from Views.CustomerView import CustomerView
from Views.RegisterView import RegisterView
from Views.CrowdnessMapView import MapView
from Views.CityCouncilView import CityCouncilView
from Views.BarOwnerView import BarOwnerView
from Views.PoliceOfficerView import PoliceOfficerView
from Views.WeeklyReportView import WeeklyReportView

class AppController:
    """
    Single controller coordinating:
    - App model (AppModel)
    - Surveillance model (SurveillanceModel) for police view
    - Weekly Report model and view
    - All views (LoginView, CustomerView, etc.)
    """

    def __init__(self, root: tk.Tk):
        self.root = root

        # Main app model
        self.model = AppModel()

        # Weekly Report Model (shares json_dir with AppModel)
        self.weekly_report_model = WeeklyReportModel(json_dir=str(self.model.json_dir))

        self.current_report_type = 'weekly'

        self.showing_alerts_only = False

        # Views and navigation
        self.views: dict[str, tk.Frame] = {}
        self.current_view: tk.Frame | None = None

        self.current_view_name: str | None = None
        self.previous_view_name: str | None = None

        self._build_views()

        # Wire register view handlers (register submission / field change)
        reg = self.views.get("register")
        if reg and hasattr(reg, "set_handlers"):
            reg.set_handlers(self._handle_register_submit, self._on_register_field_change)

        # Police view reference (surveillance UI)
        self.police_view: PoliceOfficerView | None = self.views.get("police")  # type: ignore[assignment]

        # ---- Wire old SurveillanceController logic ----
        # Register as observer on surveillance model
        self.model.add_observer(self.on_model_change)

        # Bind police view events if methods exist
        if self.police_view is not None:
            pv = self.police_view

            if hasattr(pv, "bind_all_cameras_tab"):
                pv.bind_all_cameras_tab(self.on_all_cameras_clicked)
            if hasattr(pv, "bind_alerts_tab"):
                pv.bind_alerts_tab(self.on_alerts_clicked)
            if hasattr(pv, "bind_alerts_button"):
                pv.bind_alerts_button(self.on_alerts_button_clicked)
            if hasattr(pv, "bind_camera_card_click"):
                pv.bind_camera_card_click(self.on_camera_card_clicked)
            if hasattr(pv, "bind_active_card_click"):
                pv.bind_active_card_click(self.on_active_card_clicked)
            if hasattr(pv, "bind_alert_card_click"):
                pv.bind_alert_card_click(self.on_alert_card_clicked)

        # Initial update of the surveillance view and time
        self.update_surveillance_view()
        self.start_time_update()

        # -------------- Owner / sensor logic (from old OwnerController) --------------

        # Model just for owner/sensor logic
        self.saver = DataSaver()

        # background thread shared values
        self.latest_entry = None
        self.data_lock = threading.Lock()

        # previous values (UI updates only when changed)
        self.prev_ldr = None
        self.prev_air = None
        self.prev_crowd = None

        # Flags
        self.suppress_popup = True

        # Bind buttons on owner view if present
        owner_view = self.views.get("owner")
        if owner_view is not None:
            if hasattr(owner_view, "notify_btn"):
                owner_view.notify_btn.config(command=self.notify_staff)
            if hasattr(owner_view, "open_cam_btn"):
                owner_view.open_cam_btn.config(command=self.open_camera_feed)

        # Start UI loop for owner view updates
        self.root.after(100, self.ui_update_loop)

        # Start background thread (JSON polling)
        self.stop_thread = False
        threading.Thread(target=self.background_json_reader, daemon=True).start()

        # -------------- Existing wiring for customer view map button --------------

        cust = self.views.get("customer")
        if cust and hasattr(cust, "map_button"):
            try:
                cust.map_button.config(command=self.open_map)
            except Exception:
                pass

    # ------------------------------------------------------
    # VIEW CONSTRUCTION
    # ------------------------------------------------------
    def _build_views(self) -> None:
        self.views["login"] = LoginView(self.root, self)
        self.views["customer"] = CustomerView(self.root, self)
        self.views["register"] = RegisterView(self.root, self)
        self.views["map"] = MapView(self.root, self)
        self.views["city"] = CityCouncilView(self.root, self)
        self.views["owner"] = BarOwnerView(self.root, self)
        self.views["police"] = PoliceOfficerView(self.root, self)
        self.views["weekly_report"] = WeeklyReportView(self.root, self)

    # ------------------------------------------------------
    # APPLICATION LIFECYCLE                                   
    # ------------------------------------------------------
    def start(self) -> None:
        """
        Initial navigation.
        """
        self.show_view("city")

    # ------------------------------------------------------
    # NAVIGATION
    # ------------------------------------------------------
    def show_view(self, name: str) -> None:
        now = time.time()
        if not hasattr(self, "_nav_busy"):
            self._nav_busy = False
            self._nav_last = 0.0

        # Debounce + lock to stop spam switching
        if self._nav_busy or (now - self._nav_last) < 0.12:
            return

        self._nav_busy = True
        self._nav_last = now

        try:
            # Hide current view
            if self.current_view is not None:
                try:
                    self.current_view.pack_forget()
                except Exception:
                    pass

            # Get target view
            view = self.views.get(name)
            if view is None:
                raise ValueError(f"View '{name}' not registered")

            self.current_view = view
            self.current_view_name = name

            # Show new view first so it has real width/height
            view.pack(fill="both", expand=True)

            # Flush geometry so canvases get correct sizes
            try:
                self.root.update_idletasks()
                view.update_idletasks()
            except Exception:
                pass

            # Preferred hook when a page becomes visible
            if hasattr(view, "on_show"):
                try:
                    view.on_show()  # type: ignore[attr-defined]
                    return
                except Exception:
                    pass

            # Fallback hook
            if hasattr(view, "refresh"):
                try:
                    view.refresh()  # type: ignore[attr-defined]
                except Exception:
                    pass

        finally:
            self._nav_busy = False


    # ------------------------------------------------------
    # WEEKLY REPORT FUNCTIONS
    # ------------------------------------------------------
    def show_weekly_report(self) -> None:
        # Save previous view for back button
        if self.current_view_name and self.current_view_name != "weekly_report":
            self.previous_view_name = self.current_view_name
    
        # Set report type to weekly
        self.current_report_type = 'weekly'
    
        self.show_view("weekly_report")
    
        try:
            reports = list(self.weekly_report_model.reports_dir.glob("weekly_report_*.json"))
            if reports:
                latest_weekly = max(reports, key=lambda p: p.stat().st_mtime)
                self.weekly_report_model.load_report(latest_weekly)
                report = self.weekly_report_model.get_current_report()
                self.views["weekly_report"].display_report(report)
            else:
                # No weekly reports found, clear the view
                self.views["weekly_report"].display_report(None)
        except Exception:
            
            self.views["weekly_report"].display_report(None)

    def show_three_day_report(self) -> None:
       
        if self.current_view_name and self.current_view_name != "weekly_report":
            self.previous_view_name = self.current_view_name
    
            
            self.current_report_type = '3_day'
    
            self.show_view("weekly_report")
    
            
            self.generate_three_day_report()
           
    def handle_weekly_report_action(self, action: str) -> None:
        if action == "generate":
            self.generate_weekly_report()
        elif action == "load":
            self.load_weekly_report()
        elif action == "back":
            self.go_back_from_weekly_report()

    def generate_weekly_report(self) -> None: # Generate new weekly or 3-day report based on current view
        try:
            
            if self.current_report_type == '3_day':
                print("Generating 3-day report...")
                filepath = self.weekly_report_model.generate_and_save_three_day_report()
                report = self.weekly_report_model.get_current_report()
                self.views["weekly_report"].display_report(report)
            
                messagebox.showinfo(
                "Success", 
                f"3-Day Report generated successfully!\n\nSaved to: {filepath.name}"
            )
            else:
                print("Generating weekly report...")
                filepath = self.weekly_report_model.generate_and_save()
                report = self.weekly_report_model.get_current_report()
                self.views["weekly_report"].display_report(report)
            
                messagebox.showinfo(
                "Success", 
                f"Weekly Report generated successfully!\n\nSaved to: {filepath.name}"
            )
        except Exception as e:
                messagebox.showerror("Error", f"Error generating report:\n{str(e)}")

    def load_weekly_report(self) -> None:
        report_dir = self.weekly_report_model.reports_dir
        report_dir.mkdir(exist_ok=True)
        
        filepath = filedialog.askopenfilename(
            initialdir=report_dir,
            title="Select Weekly Report",
            filetypes=[
                ("JSON files", "*.json"),
                ("All files", "*.*")
            ]
        )
        
        if filepath:
            try:
                self.weekly_report_model.load_report(Path(filepath))
                report = self.weekly_report_model.get_current_report()
                self.views["weekly_report"].display_report(report)
                
                messagebox.showinfo(
                    "Success", 
                    f"Report loaded successfully!\n\n{Path(filepath).name}"
                )
            except Exception as e:
                messagebox.showerror("Error", f"Error loading report:\n{str(e)}")

    def go_back_from_weekly_report(self) -> None:
        prev = getattr(self, "previous_view_name", None)
        if not prev or prev not in self.views:
            prev = "city"  # Default back to city council
        
        if prev:
            self.show_view(prev)
        
        self.previous_view_name = None

    def show_three_day_report(self) -> None:
        # Save previous view for back button
        if self.current_view_name and self.current_view_name != "weekly_report":
            self.previous_view_name = self.current_view_name
        
        self.show_view("weekly_report")
        
        # Generate and display 3-day report
        self.generate_three_day_report()

    def generate_three_day_report(self) -> None:
        try:
            # Make sure we in 3-day mode
            self.current_report_type = '3_day'
        
            print("Generating 3-day report...")
            filepath = self.weekly_report_model.generate_and_save_three_day_report()
        
            # Display the new report
            report = self.weekly_report_model.get_current_report()
            self.views["weekly_report"].display_report(report)
        
            messagebox.showinfo(
            "Success", 
            f"3-Day Report generated successfully!\n\nSaved to: {filepath.name}"
        )
        except Exception as e:
         messagebox.showerror("Error", f"Error generating 3-day report:\n{str(e)}")
        
    # ------------------------------------------------------
    # AUTH / GENERAL BUSINESS ACTIONS
    # ------------------------------------------------------
    def login(self, email: str, password: str) -> None:
        user = self.model.authenticate(email, password)

        if not user:
            if hasattr(self.current_view, "show_error"):
                self.current_view.show_error("Invalid email or password")
            else:
                messagebox.showerror("Login failed", "Invalid email or password")
            return

        role = user.role.strip().lower()

        if role == "customer":
            self.show_view("customer")

        elif role == "city council":
            self.show_view("city")

        elif role == "bar owner":
            self.show_view("owner")

        elif role == "police":
            self.show_view("police")

        else:
            messagebox.showerror("Error", f"Unknown role: {role}")


    def go_to_register(self) -> None:
        self.show_view("register")

    def _on_register_field_change(self) -> None:
        # Called on field change; we could implement live validation in the future.
        pass

    def _handle_register_submit(self) -> None:
        reg_view = self.views.get("register")
        if reg_view is None:
            return

        data = reg_view.get_form_data()
        result = self.model.register_user(data)

        if not result.ok:
            reg_view.show_errors(result.field_errors or {}, result.form_error)
            return

        messagebox.showinfo("Success", "Account created successfully. Please log in.")
        # clear the form and go to login
        try:
            reg_view.refresh()
        except Exception:
            pass
        self.show_view("login")

    def go_to_login(self) -> None:
        self.show_view("login")

    def go_back_to_previous(self):
        prev = getattr(self, "previous_view_name", None)
        if not prev or prev not in self.views:
            prev = "customer" if "customer" in self.views else None

        if prev:
            self.show_view(prev)

        self.previous_view_name = None

    # Customer Control
    def display_bars(self):
        bars = self.model.get_all_bars()

        for index, bar in enumerate(bars):
            # create a card on the customer view if available
            if "customer" in self.views:
                self.views["customer"].create_bar_card(bar, lambda i=index: self.view_details(i))

    def view_details(self, bar_index):
        bar = self.model.get_bar(bar_index)
        if bar and "customer" in self.views:
            self.views["customer"].open_details_window(bar)

    # Map Functions
    def open_map(self):
        try:
            if getattr(self, "current_view_name", None) != "map":
                self.previous_view_name = getattr(self, "current_view_name", None)
        
        except Exception:
            self.previous_view_name = None
        self.show_view("map")

    def update_crowdness(self):
        self.model.update_bars()
        self.views["map"].update_last_update_label(self.model.last_update)
        self.views["map"].refresh()

    def logout(self) -> None:
        self.model.logout()
        self.show_view("login")

    # ------------------------------------------------------
    # STAFF AND CAMERA BUTTONS (from old OwnerController)
    # ------------------------------------------------------
    def notify_staff(self):
        messagebox.showinfo("Notification", "Floor staff notified.")
        self.saver.save({"event": "floor_staff_notified"})

    def open_camera_feed(self):
        print("Camera feed clicked")

    # ------------------------------------------------------
    # BACKGROUND JSON READER  (never freezes UI)
    # ------------------------------------------------------
    def background_json_reader(self): # Reads json every 2 secs
        while not self.stop_thread:
            try:
                entry = self._get_latest_sensor_entry()
                if entry:
                    with self.data_lock:
                        self.latest_entry = entry
            except Exception as e:
                print("BACKGROUND JSON ERROR:", e)

            time.sleep(2)

    # ------------------------------------------------------
    # JSON PARSER (loads entire file)
    # ------------------------------------------------------
    def _get_latest_sensor_entry(self):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)

            if not isinstance(data, list):
                return None

            # find last entry with sensor values
            for entry in reversed(data):
                if all(k in entry for k in ("ldr", "air", "crowd")):
                    return entry

        except Exception as e:
            print("JSON LOAD ERROR:", e)

        return None

    # ------------------------------------------------------
    # APPLY ENTRY TO OWNER MODEL / OWNER VIEW
    # ------------------------------------------------------
    def _apply_sensor_entry(self, entry):
        ldr = entry["ldr"]
        air = entry["air"]
        crowd = entry["crowd"]

        # skip if unchanged
        if (ldr, air, crowd) == (self.prev_ldr, self.prev_air, self.prev_crowd):
            return

        # remember new
        self.prev_ldr = ldr
        self.prev_air = air
        self.prev_crowd = crowd

        # update owner model thresholds / logic
        # assumes you have an owner_model attribute somewhere in your code
        self.model.set_ldr(ldr)
        self.model.set_air(air)
        self.model.set_camera(crowd)

        # update owner view if available
        owner_view = self.views.get("owner")
        if owner_view is not None:
            if hasattr(owner_view, "update_lights"):
                owner_view.update_lights(self.model.lights_on, ldr)  # type: ignore[attr-defined]
            if hasattr(owner_view, "update_air"):
                owner_view.update_air(self.model.air_status, air)  # type: ignore[attr-defined]
            if hasattr(owner_view, "update_cam"):
                owner_view.update_cam(crowd)  # type: ignore[attr-defined]


    def ui_update_loop(self):
        try:
            with self.data_lock:
                entry = self.latest_entry

            if entry:
                self._apply_sensor_entry(entry)

        except Exception as e:
            print("UI LOOP ERROR:", e)

        finally:
            # schedule next UI update (fast, safe)
            self.root.after(200, self.ui_update_loop)

    def on_model_change(self):

        self.update_surveillance_view()

    def update_surveillance_view(self):

        if self.police_view is None:
            return

        m = self.model
        v = self.police_view

        # Update stats
        if hasattr(v, "update_stats"):
            v.update_stats(
                m.get_total_cameras(),
                m.get_active_cameras(),
                m.get_total_alerts()
            )


        # Update alerts display
        if hasattr(v, "update_alerts_display"):
            v.update_alerts_display(m.alerts)

        # --- Update scrollable camera list ---     added this part
        if hasattr(v, "update_camera_list"):
            cameras = (
                m.get_alerts_only_cameras()
                if self.showing_alerts_only
                else m.cameras
            )

            v.update_camera_list(
                cameras,
                m.select_camera
            )
        # --- Update active tab styling ---
        if hasattr(v, "set_active_tab"):
            v.set_active_tab(self.showing_alerts_only)

        # --- Update FEED WALL ---
        if hasattr(v, "update_camera_feeds"):
            cameras = (
                m.get_alerts_only_cameras()
                if self.showing_alerts_only
                else m.cameras
            )
            v.update_camera_feeds(cameras)

    #Added                                                             new
    def on_all_cameras_clicked(self):
        self.showing_alerts_only = False
        self.update_surveillance_view()

    def on_alerts_clicked(self):
        self.showing_alerts_only = True
        self.update_surveillance_view()

    def on_alerts_button_clicked(self):
        # Show alert details
        if not self.model.alerts:
            messagebox.showinfo("Alerts", "No alerts at this time.")
            return

        alert_details = ""
        for alert in self.model.alerts:
            camera = next(
                (cam for cam in self.model.cameras
                 if cam.camera_id == alert.camera_id),
                None
            )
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
        alert_types: dict[str, list] = {}
        for alert in self.model.alerts:
            if alert.alert_type not in alert_types:
                alert_types[alert.alert_type] = []
            alert_types[alert.alert_type].append(alert)

        for alert_type, alerts in alert_types.items():
            details += f"{alert_type.upper()}: {len(alerts)} alert(s)\n"
            details += "=" * 40 + "\n"
            for alert in alerts:
                camera = next(
                    (cam for cam in self.model.cameras
                     if cam.camera_id == alert.camera_id),
                    None
                )
                camera_name = camera.name if camera else f"Camera {alert.camera_id}"
                details += f"  • {camera_name}\n"
                details += f"    {alert.message}\n"
                details += f"    {alert.timestamp}\n\n"

        messagebox.showwarning("Alert Details", details)

    def update_time_display(self):
        current_time = datetime.now().strftime("%H:%M:%S")
        if self.police_view is not None and hasattr(self.police_view, "update_time"):
            self.police_view.update_time(current_time)
        self.root.after(1000, self.update_time_display)

    def start_time_update(self):
        self.update_time_display()