
from tkinter import messagebox
from pathlib import Path
from typing import Optional
from weekly_model import WeeklyReportModel
from weekly_view import WeeklyReportView

#controller: Coordinates model and view interactions
class WeeklyReportController:
    
    def __init__(self, model: WeeklyReportModel, view: WeeklyReportView):
        self.model = model
        self.view = view
        
        # Connect model to view
        self.model.attach(self._on_model_changed)
        
        # Setup view callbacks
        self.view.set_load_report_callback(self.load_report_dialog)
        self.view.set_refresh_callback(self.load_latest_report)
        self.view.set_generate_callback(self.generate_new_report)
        
        # Initial load
        self.load_latest_report()
    
    def _on_model_changed(self): #handle model changes or update view

        report = self.model.get_current_report()
        if report:
            self.view.display_report(report)
    
    def load_report_dialog(self): #handle load report dialog

        reports_dir = self.model.reports_dir
        reports_dir.mkdir(exist_ok=True)
        
        filepath = self.view.get_file_path( 
            "Select Weekly Report",
            reports_dir
        )
        
        if filepath and filepath.exists():
            try:
                self.model.load_report(filepath)
                self.view.show_message(
                    "Success",
                    f"Report loaded successfully from:\n{filepath.name}"
                )
            except Exception as e:
                self.view.show_message(
                    "Error",
                    f"Failed to load report:\n{str(e)}",
                    "error"
                )
    
    def load_latest_report(self): #load the most recent report
        try:
            reports = self.model.get_available_reports()
            
            if not reports:
                self.view.show_message(
                    "No Reports",
                    "No reports found. Generate a new report to get started.",
                    "warning"
                )
                return
            
            latest = reports[0]
            self.model.load_report(latest)
            
        except Exception as e:
            self.view.show_message(
                "Error",
                f"Failed to load report:\n{str(e)}",
                "error"
            )
    
    def generate_new_report(self): #generate a new report

        try:
            self.view.show_message(
                "Generating",
                "Report generation started. This may take a moment..."
            )
            
            report_path = self.model.generate_and_save()
            self.model.load_report(report_path)
            
            self.view.show_message(
                "Success",
                f"Report generated successfully!\n\nSaved to:\n{report_path.name}"
            )
            
        except Exception as e:
            self.view.show_message(
                "Error",
                f"Failed to generate report:\n{str(e)}",
                "error"
            )
