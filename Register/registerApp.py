from registerModel import AppModel
from registerController import AppController
from registerView import AppView
from Login.Register.router import go_to_login

def main():
    view = AppView(None)
    model = AppModel()
    AppController(model, view)

    # Add Back to Login button
    try:
        import tkinter as tk
        back_btn = tk.Button(view, text="Back to Login", command=lambda: go_to_login(getattr(view, "_root", None)))
        back_btn.pack(pady=10)
    except Exception:
        pass

    if hasattr(view, "run"):
        view.run()

if __name__ == "__main__":
    main()
