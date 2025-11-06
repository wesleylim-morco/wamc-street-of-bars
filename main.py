import tkinter as tk
from model.dashboardModel import DashboardModel
from view.dashboardView import DashboardView
from controller.dashboardController import DashboardController

def main():
    root = tk.Tk()
    root.title("City Council Dashboard")
    root.geometry("1400x900")
    root.configure(bg='#2b3e50')
    
    # Create MVC components
    model = DashboardModel('sensor_data.json')
    view = DashboardView(root)
    controller = DashboardController(model, view)
    
    # Auto-refresh every 5 seconds
    def auto_refresh():
        model.refresh_data()
        root.after(5000, auto_refresh)
    
    root.after(5000, auto_refresh)
    
    root.mainloop()


if __name__ == "__main__":
    main()