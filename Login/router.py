import tkinter as tk

def _safe_destroy(win):
    try:
        win.destroy()
    except Exception:
        pass

def go_to_register(current_window):
    _safe_destroy(current_window)
    from Register.registerApp import main as open_register
    open_register()

def go_to_login(current_window):
    _safe_destroy(current_window)
    from Login.loginApp import main as open_login
    open_login()

def go_to_role_home(current_window, role: str):
    """Route to role-specific homepages."""
    _safe_destroy(current_window)
    role_key = (role or "").strip().lower()

    if role_key == "customer":
        from Customer.customerController import customerController
        root = tk.Tk()
        customerController(root)
        root.mainloop()
        return

    if role_key == "bar owner":
        from BarOwner.owner_main import main as owner_main
        owner_main()
        return

    if role_key == "police officer":
        from PoliceOfficer.police_main import main as police_main
        police_main()
        return

    if role_key in {"city council", "council", "city_council"}:
        from CityCouncil.cityCouncil_main import main as council_main
        council_main()
        return

    # Default / placeholder
    root = tk.Tk()
    root.title(f"{role.title() if role else 'Unknown Role'} – Home")
    msg = f"Role '{role}' not implemented yet" if role else "No role provided"
    tk.Label(root, text=msg, padx=20, pady=20).pack()
    tk.Button(root, text="Back to Login", command=lambda: go_to_login(root)).pack(pady=10)
    root.mainloop()

