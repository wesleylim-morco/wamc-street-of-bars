import tkinter as tk
from CrowdnessMap.mapController import MapController


# Function to open the map from any dashboard
def open_map(parent=None):
    # If a parent Tk() window exists → open map inside it
    if parent is None:
        # standalone window (rarely used)
        root = tk.Tk()
    else:
        # new window on top of existing app
        root = tk.Toplevel(parent)

    MapController(root)
    root.mainloop()


# Standalone run (for testing only)
def main():
    root = tk.Tk()
    MapController(root)
    root.mainloop()


if __name__ == "__main__":
    main()
