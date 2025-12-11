from tkinter import filedialog
from pathlib import Path


class WeeklyReportController:
    """Controller for weekly report functionality"""
    
    def __init__(self, model, view):
        self.model = model
        self.view = view
        
        # Register as observer
        self.model.attach(self._on_model_change)
        
        # Set controller callback in view
        self.view.set_controller_callback(self.handle_action)
        
        # Initial update if report exists
        if self.model.current_report:
            self._on_model_change()
    
    def _on_model_change(self):
        """Handle model changes"""
        self.view.display_report(self.model.get_current_report())
    
    def handle_action(self, action):
        """Handle view actions"""
        if action == "generate":
            self.generate_new_report()
        elif action == "load":
            self.load_report_dialog()
    
    def generate_new_report(self):
        """Generate and save new report"""
        try:
            print("🔄 Generating weekly report...")
            filepath = self.model.generate_and_save()
            self.view.show_success(f"✅ Report generated successfully!\n\nSaved to: {filepath.name}")
        except Exception as e:
            self.view.show_error(f"❌ Error generating report:\n{str(e)}")
    
    def load_report_dialog(self):
        """Show file dialog to load report"""
        report_dir = self.model.reports_dir
        
        # Create directory if it doesn't exist
        report_dir.mkdir(exist_ok=True)
        
        # Show file dialog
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
                self.model.load_report(Path(filepath))
                self.view.show_success(f"✅ Report loaded successfully!\n\n{Path(filepath).name}")
            except Exception as e:
                self.view.show_error(f"❌ Error loading report:\n{str(e)}")