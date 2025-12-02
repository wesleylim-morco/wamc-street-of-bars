from loginModel import AuthModel
from loginController import LoginController
from loginView import AppView
from Login.router import go_to_register

def main():
    view = AppView()
    model = AuthModel()
    LoginController(model, view)

    # Hook into login success to route by role
    try:
        _orig = getattr(view, "on_login_success", None)
        def _wrapped(user: dict):
            if callable(_orig):
                _orig(user)
            from Login.router import go_to_role_home
            root = getattr(view, "_root", None)
            go_to_role_home(root, user.get("role",""))
        # Only wrap once
        if callable(_orig):
            setattr(view, "on_login_success", _wrapped)
    except Exception:
        pass
    try:
        import tkinter as tk
        btn = tk.Button(view, text="Create account", command=lambda: go_to_register(getattr(view, "_root", None)))
        btn.pack(pady=10)
    except Exception:
        pass
    if hasattr(view, "run"):
        view.run()

if __name__ == "__main__":
    main()
