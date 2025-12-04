"""
Weekly Report Viewer - MVC Main Entry Point
Clean launch point for the weekly report application
"""

import sys
import tkinter as tk
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from weekly_model import WeeklyReportModel
from weekly_view import WeeklyReportView
from weekly_controller import WeeklyReportController


def main():
    """Main entry point for the weekly report viewer."""
    root = tk.Tk()
    root.title("Weekly Report Viewer - Street of Bars")
    root.geometry("1200x800")
    root.configure(bg="#f0f4f8")
    
    # Create MVC components
    model = WeeklyReportModel()
    view = WeeklyReportView(root)
    controller = WeeklyReportController(model, view)
    
    root.mainloop()


if __name__ == "__main__":
    main()
