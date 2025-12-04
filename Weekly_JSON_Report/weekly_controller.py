from tkinter import filedialog, messagebox
from pathlib import Path

class WeeklyReportController:
    def __init__(self, model, view):
        self.model = model
        self.view = view
        self.model.attach(self._on_model_change)
        self.view.set_controller_callback(self.handle_action)
    
    def _on_model_change(self): 
        self.view.display_report(self.model.get_current_report())
    
    def handle_action(self, action):
        if action == "generate": self.generate_new_report()
        elif action == "load": self.load_report_dialog()
    
    def load_report_dialog(self):
        report_dir = self.model.reports_dir
        file = filedialog.askopenfilename(initialdir=report_dir, filetypes=[("JSON", "*.json"), ("All", "*.*")])
        if file:
            try:
                self.model.load_report(Path(file))
                self.view.show_success(f"Report loaded: {Path(file).name}")
            except Exception as e: self.view.show_error(f"Error loading report: {e}")
    
    def generate_new_report(self):
        try:
            self.model.generate_and_save()
            self.view.show_success("Report generated and saved successfully!")
        except Exception as e: self.view.show_error(f"Error generating report: {e}")
