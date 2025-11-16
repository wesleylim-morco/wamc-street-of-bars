
import tkinter as tk

def _safe_destroy(win):
    try:
        win.destroy()
    except Exception:
        pass

def go_to_register(current_window):
    _safe_destroy(current_window)
    from registerApp import main as open_register
    open_register()

def go_to_login(current_window):
    _safe_destroy(current_window)
    from loginApp import main as open_login
    open_login()

def go_to_role_home(current_window, role: str):
    """Route to role-specific homepages.
    Supported roles (case-insensitive):
      - customer
      - bar owner
      - police officer
      - city council (placeholder)
    """
    _safe_destroy(current_window)
    role_key = (role or "").strip().lower()

    if role_key == "customer":
        from customerController import customerController
        root = tk.Tk()
        customerController(root)
        root.mainloop()
        return

    if role_key == "bar owner":
        # Full owner homepage (MVC) via its main
        from owner_main import main as owner_main
        owner_main()
        return

    if role_key == "police officer":
        from police_main import main as police_main
        police_main()
        return

    # Default / placeholder for roles not implemented yet
    root = tk.Tk()
    root.title(f"{role.title() if role else 'Unknown Role'} – Home")
    msg = f"Role '{role}' not implemented yet" if role else "No role provided"
    tk.Label(root, text=msg, padx=20, pady=20).pack()
    tk.Button(root, text="Back to Login", command=lambda: go_to_login(root)).pack(pady=10)
    root.mainloop()
