import tkinter as tk

from mapController import MapController


def main():
    root = tk.Tk()
    MapController(root)
    root.mainloop()


if __name__ == "__main__":
    main()