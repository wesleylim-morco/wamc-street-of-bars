import sys
sys.dont_write_bytecode = True #get rid and stop the creation of .pyc files

import tkinter as tk
from model import DashboardModel
from view import DashboardView
from controller import DashboardController


def main():
    """Main application entry point"""
    # Create root window
    root = tk.Tk()
    root.title("City Council Dashboard")
    root.geometry("1400x900")
    root.configure(bg='#f8f9fd')
    
    # Create MVC components
    model = DashboardModel('barsData.json')
    view = DashboardView(root)
    controller = DashboardController(model, view)
    
    # Auto-refresh every 5 seconds (5000 milliseconds)
    def auto_refresh():
        model.refresh_data()
        root.after(5000, auto_refresh)
    
    # Start auto-refresh
    root.after(5000, auto_refresh)
    
    # Start main loop
    root.mainloop()


if __name__ == "__main__":
    main()