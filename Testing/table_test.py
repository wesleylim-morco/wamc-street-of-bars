import tkinter as tk
from tkinter import ttk
from controller import Controller 

root = tk.Tk()
root.title("WAMC")
root.geometry("1300x800")
root.resizable(False, False)

container = tk.Frame(root, bg="white")
container.pack(fill="both", expand=True)

# Sidebar Configurations
sidebar_frame = tk.Frame(
    container, 
    bg="#1e293b", 
    width=350, 
    relief=tk.RIDGE, 
    bd=3,
    )
sidebar_frame.pack(side=tk.RIGHT, fill=tk.Y)
sidebar_frame.pack_propagate(False)

# Sidebar legend Label
tk.Label(sidebar_frame, text="📊 Crowdedness Levels").pack()

# Sidebar legend rows
crowd_levels = {
    "empty": {"color": "#10b981", "label": "Empty", "range": "0-20%", "icon": "😴"},
    "quiet": {"color": "#34d399", "label": "Quiet", "range": "20-40%", "icon": "🍃"},
    "moderate": {"color": "#fbbf24", "label": "Moderate", "range": "40-60%", "icon": "👥"},
    "busy": {"color": "#fb923c", "label": "Busy", "range": "60-80%", "icon": "🔥"},
    "packed": {"color": "#ef4444", "label": "Packed", "range": "80-100%", "icon": "🚫"},
}

for level in crowd_levels.values():
    frame = tk.Frame(
        sidebar_frame,
        bg="#334155",
        bd=1,
        relief=tk.RAISED,
    )
    frame.pack(fill=tk.X, padx=10, pady=3)

    tk.Label(
        frame,
        text=level["icon"],
        font=("Arial", 16),
        bg=level["color"],
        width=3,
        bd=2,
        relief=tk.RAISED,
    ).pack(side=tk.LEFT, padx=5, pady=5)

    text = tk.Frame(frame, bg="#334155")
    text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)

    tk.Label(
        text,
        text=level["label"],
        font=("Arial", 11, "bold"),
        bg="#334155",
        fg="white",
        anchor=tk.W,
    ).pack(fill=tk.X)

    tk.Label(
        text,
        text=level["range"],
        font=("Arial", 9),
        bg="#334155",
        fg="#c4b5fd",
        anchor=tk.W,
    ).pack(fill=tk.X)

root.mainloop()