import tkinter as tk
import os
import sys

# Ensure project root is on sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from weekly_model import WeeklyReportModel
from weekly_report_viewer import WeeklyReportView
from weekly_controller import WeeklyReportController


def main():
    root = tk.Tk()
    
    # Create MVC components
    model = WeeklyReportModel()
    view = WeeklyReportView(root)
    controller = WeeklyReportController(model, view)
    
    root.mainloop()


if __name__ == "__main__":
    main()