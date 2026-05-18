import tkinter as tk
from Controller.controller import Controller
from compat import patch_ctk_toplevel_root


root = tk.Tk()
patch_ctk_toplevel_root(root)
root.title("WAMC")
screen_width = root.winfo_screenwidth()
screen_height = root.winfo_screenheight()

window_width = int(screen_width * 0.8)
window_height = int(screen_height * 0.8)

x = (screen_width - window_width) // 2
y = (screen_height - window_height) // 2
root.geometry(f"{window_width}x{window_height}+{x}+{y}")
root.resizable(True, True)
root.minsize(900, 600)

container = tk.Frame(root, bg="white")
container.pack(fill="both", expand=True)

controller = Controller(root=root, container=container)

root.mainloop()