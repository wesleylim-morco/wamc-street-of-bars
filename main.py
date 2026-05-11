from dotenv import load_dotenv
load_dotenv()
import tkinter as tk
from Controller.controller import Controller


root = tk.Tk()
root.title("WAMC")
root.geometry("1300x800")
root.resizable(True, True)

container = tk.Frame(root, bg="white")
container.pack(fill="both", expand=True)

controller = Controller(root=root, container=container)

root.mainloop()