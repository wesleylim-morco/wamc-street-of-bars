"""
Weekly Report Dashboard - Standalone Version
Can be run independently for testing or accessed from City Council dashboard
"""

import tkinter as tk
import os
import sys

# Ensure project root is in path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from Weekly_JSON_Report.weekly_model import WeeklyReportModel
from Weekly_JSON_Report.weekly_view import WeeklyReportView
from Weekly_JSON_Report.weekly_controller import WeeklyReportController


def main():
    """Main entry point for weekly report dashboard"""
    root = tk.Tk()
    
    # Create MVC components
    model = WeeklyReportModel()
    view = WeeklyReportView(root)
    controller = WeeklyReportController(model, view)
    
    # Center window on screen
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f'{width}x{height}+{x}+{y}')
    
    print("=" * 60)
    print("📊 WEEKLY REPORT DASHBOARD")
    print("=" * 60)
    print("✅ Dashboard initialized successfully")
    print("📂 Reports directory:", model.reports_dir)
    print("=" * 60)
    
    root.mainloop()


if __name__ == "__main__":
    main()