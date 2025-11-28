import tkinter as tk
from customerController import customerController

if __name__ == "__main__":
    # Create the main window
    root = tk.Tk()
    
    # Create the controller (which creates model and view)
    app = customerController(root)
    
    # Start the GUI loop
    root.mainloop()