import tkinter as tk
from tkinter import ttk

# ---------- Main window ----------
window = tk.Tk()
window.title("Bars Layout")

screen_width = window.winfo_screenwidth()
screen_height = window.winfo_screenheight()

window_width = int(screen_width * 0.8)
window_height = int(screen_height * 0.8)

x = (screen_width - window_width) // 2
y = (screen_height - window_height) // 2

window.geometry(f"{window_width}x{window_height}+{x}+{y}")
window.minsize(900, 600)

window.configure(bg="#eef3f8")

# ---------- Main grid setup ----------
window.grid_rowconfigure(0, weight=0)  # header
window.grid_rowconfigure(1, weight=0)  # info banner
window.grid_rowconfigure(2, weight=1)  # main content

window.grid_columnconfigure(0, weight=1)

# ---------- Header ----------
header = tk.Frame(window, bg="#4aa3f5", height=120)
header.grid(row=0, column=0, sticky="ew", padx=30, pady=(25, 12))
header.grid_propagate(False)

header.grid_columnconfigure(0, weight=1)
header.grid_columnconfigure(1, weight=0)
header.grid_columnconfigure(2, weight=0)

title_area = tk.Frame(header, bg="#4aa3f5")
title_area.grid(row=0, column=0, sticky="w", padx=25, pady=20)

tk.Label(
    title_area,
    text="Hello Dear Guest",
    bg="#4aa3f5",
    fg="white",
    font=("Arial", 9)
).pack(anchor="w")

tk.Label(
    title_area,
    text="Discover",
    bg="#4aa3f5",
    fg="white",
    font=("Arial", 9)
).pack(anchor="w", pady=(14, 0))

tk.Label(
    title_area,
    text="Bars",
    bg="#4aa3f5",
    fg="white",
    font=("Arial", 18, "bold")
).pack(anchor="w")

map_button = tk.Button(
    header,
    text="Crowdedness Map",
    bg="#258ce8",
    fg="white",
    relief="solid",
    bd=1,
    padx=22,
    pady=8
)
map_button.grid(row=0, column=1, padx=(10, 8), pady=40)

logout_button = tk.Button(
    header,
    text="Logout",
    bg="#e84b3c",
    fg="white",
    relief="flat",
    padx=35,
    pady=9
)
logout_button.grid(row=0, column=2, padx=(0, 25), pady=40)

# ---------- Info banner ----------
info_banner = tk.Frame(window, bg="white", height=38)
info_banner.grid(row=1, column=0, sticky="ew", padx=30, pady=(0, 15))
info_banner.grid_propagate(False)

tk.Label(
    info_banner,
    text="Live traffic and air quality data to plan your perfect evening",
    bg="white",
    fg="#52647a",
    font=("Arial", 9)
).pack(expand=True)

# ---------- Content container ----------
content = tk.Frame(window, bg="#eef3f8")
content.grid(row=2, column=0, sticky="nsew", padx=30, pady=(0, 25))

content.grid_rowconfigure(0, weight=1)
content.grid_columnconfigure(0, weight=4)
content.grid_columnconfigure(1, weight=1)

# ---------- Left main area ----------
left_panel = tk.Frame(content, bg="#f8fbfe")
left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 15))

left_panel.grid_rowconfigure(3, weight=1)
left_panel.grid_columnconfigure(0, weight=1)

filter_row = tk.Frame(left_panel, bg="#f8fbfe")
filter_row.grid(row=0, column=0, sticky="ew", pady=(0, 8))

tk.Label(
    filter_row,
    text="District:",
    bg="#f8fbfe",
    fg="#52647a",
    font=("Arial", 9)
).pack(side="left", padx=(0, 10))

all_button = tk.Button(
    filter_row,
    text="All",
    bg="#4aa3f5",
    fg="white",
    relief="flat",
    padx=35,
    pady=7
)
all_button.pack(side="left")

search_box = tk.Entry(
    left_panel,
    font=("Arial", 11),
    relief="solid",
    bd=1
)
search_box.grid(row=1, column=0, sticky="ew", pady=(0, 15), ipady=8)

tk.Label(
    left_panel,
    text="Showing 0 bars",
    bg="#f8fbfe",
    fg="#52647a",
    font=("Arial", 8)
).grid(row=2, column=0, sticky="w", pady=(0, 25))

empty_area = tk.Frame(left_panel, bg="#f8fbfe")
empty_area.grid(row=3, column=0, sticky="nsew")

tk.Label(
    empty_area,
    text="No bars found matching your search.",
    bg="#f8fbfe",
    fg="#52647a",
    font=("Arial", 9)
).pack(anchor="nw")

# ---------- Right sidebar ----------
sidebar = tk.Frame(content, bg="white", bd=1, relief="solid")
sidebar.grid(row=0, column=1, sticky="nsew")

sidebar.grid_columnconfigure(0, weight=1)

tk.Label(
    sidebar,
    text="Understanding the Data",
    bg="white",
    fg="#1f2d3d",
    font=("Arial", 11, "bold")
).pack(anchor="w", padx=25, pady=(30, 25))

traffic_row = tk.Frame(sidebar, bg="white")
traffic_row.pack(anchor="w", padx=25, pady=(0, 28), fill="x")

tk.Label(
    traffic_row,
    text="👥",
    bg="white",
    font=("Arial", 18)
).pack(side="left", padx=(0, 15))

traffic_text = tk.Frame(traffic_row, bg="white")
traffic_text.pack(side="left", fill="x")

tk.Label(
    traffic_text,
    text="Traffic Flow",
    bg="white",
    fg="#1f2d3d",
    font=("Arial", 9, "bold")
).pack(anchor="w")

tk.Label(
    traffic_text,
    text="Camera count vs capacity indicates\ncrowd density",
    bg="white",
    fg="#8fa1b7",
    font=("Arial", 8),
    justify="left"
).pack(anchor="w")

air_row = tk.Frame(sidebar, bg="white")
air_row.pack(anchor="w", padx=25, pady=(0, 28), fill="x")

tk.Label(
    air_row,
    text="🌿",
    bg="white",
    font=("Arial", 18)
).pack(side="left", padx=(0, 15))

air_text = tk.Frame(air_row, bg="white")
air_text.pack(side="left", fill="x")

tk.Label(
    air_text,
    text="Air Quality Index",
    bg="white",
    fg="#1f2d3d",
    font=("Arial", 9, "bold")
).pack(anchor="w")

tk.Label(
    air_text,
    text="0-50 Good, 51-100 Moderate,\n100+ Poor",
    bg="white",
    fg="#8fa1b7",
    font=("Arial", 8),
    justify="left"
).pack(anchor="w")

window.mainloop()