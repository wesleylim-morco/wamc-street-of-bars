import sys
sys.dont_write_bytecode = True #get rid and stop the creation of .pyc files

import tkinter as tk
from CityCouncil.cityCouncil_model import DashboardModel
from CityCouncil.cityCouncil_view import DashboardView
from CityCouncil.cityCouncil_controller import DashboardController


def main():
    """Main application entry point"""
    # Create root window
    root = tk.Tk()
    root.title("City Council Dashboard")
    root.geometry("1400x900")
    root.configure(bg='#f8f9fd')
    
    # Create MVC components
    cityCouncil_model = DashboardModel('CC_barsData.json')
    cityCouncil_view = DashboardView(root)
    cityCouncil_controller = DashboardController(cityCouncil_model, cityCouncil_view)
    
    # Auto-refresh every 5 seconds (5000 milliseconds)
    def auto_refresh():
        cityCouncil_model.refresh_data()
        root.after(5000, auto_refresh)
    
    # Start auto-refresh
    root.after(5000, auto_refresh)
    
    # Start main loop
    root.mainloop()


if __name__ == "__main__":
    main()