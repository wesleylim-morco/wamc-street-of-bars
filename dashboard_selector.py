import os
import sys
import tkinter as tk
from tkinter import ttk


# ---------- path helpers ----------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def resolve_dir(*candidates):
    """
    Return the first existing directory under BASE_DIR that matches
    one of the candidate names. This lets us handle both 'Bar Owner'
    and 'BarOwner', etc.
    """
    for name in candidates:
        path = os.path.join(BASE_DIR, name)
        if os.path.isdir(path):
            return path
    # fallback: first candidate even if not found (for robustness)
    return os.path.join(BASE_DIR, candidates[0])


CUSTOMER_DIR = resolve_dir("Customer")
OWNER_DIR    = resolve_dir("BarOwner", "Bar Owner")
POLICE_DIR   = resolve_dir("PoliceOfficer", "Police Officer")
COUNCIL_DIR  = resolve_dir("CityCouncil", "City Council")

for path in (CUSTOMER_DIR, OWNER_DIR, POLICE_DIR, COUNCIL_DIR):
    if path not in sys.path:
        sys.path.insert(0, path)


# ---------- launcher functions ----------

def run_customer_dashboard():
    """Launch the Customer dashboard without login/registration."""
    from Customer.customerController import customerController

    root = tk.Tk()
    root.title("Customer Dashboard")
    app = customerController(root)
    root.mainloop()


def run_owner_dashboard():
    """Launch the Bar Owner dashboard."""
    import owner_main
    owner_main.main()
    

def run_police_dashboard():
    """Launch the Police Officer dashboard."""
    import police_main
    police_main.main()


def run_city_council_dashboard():
    """Launch the City Council dashboard."""
    import cityCouncil_main
    cityCouncil_main.main()


def open_selected_dashboard(selection, launcher_root):
    """Close selector window and open the chosen dashboard."""
    launcher_root.destroy()

    if selection == "Customer":
        run_customer_dashboard()
    elif selection == "Bar Owner":
        run_owner_dashboard()
    elif selection == "Police Officer":
        run_police_dashboard()
    elif selection == "City Council":
        run_city_council_dashboard()


def main():
    """Small selection window."""
    root = tk.Tk()
    root.title("Select Dashboard")
    width, height = 320, 160
    root.geometry(f"{width}x{height}")
    root.resizable(False, False)

    # center window
    root.update_idletasks()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f"{width}x{height}+{x}+{y}")

    options = ["Customer", "Bar Owner", "Police Officer", "City Council"]
    selected_dashboard = tk.StringVar(value=options[0])

    label = ttk.Label(root, text="Select dashboard:")
    label.pack(pady=(20, 5))

    combo = ttk.Combobox(
        root,
        textvariable=selected_dashboard,
        values=options,
        state="readonly",
        width=25,
    )
    combo.current(0)
    combo.pack(pady=5)

    open_button = ttk.Button(
        root,
        text="Open dashboard",
        command=lambda: open_selected_dashboard(selected_dashboard.get(), root),
    )
    open_button.pack(pady=(10, 10))

    root.mainloop()


if __name__ == "__main__":
    main()
