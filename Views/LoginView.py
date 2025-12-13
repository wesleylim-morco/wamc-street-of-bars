import tkinter as tk
from tkinter import messagebox


class LoginView(tk.Frame):
    def __init__(self, master: tk.Misc, controller):
        super().__init__(master, bg="white")

        self.controller = controller

        self.email_var = tk.StringVar()
        self.password_var = tk.StringVar()

        self._build_ui()

    def _build_ui(self) -> None:
        container = tk.Frame(self, bg="white")
        container.pack(expand=True)

        title = tk.Label(
            container,
            text="Welcome Back",
            font=("Times New Roman", 24, "bold"),
        )
        title.pack(pady=(0, 20))

        # Email
        email_label = tk.Label(container, text="Email")
        email_label.pack(anchor="w")
        email_entry = tk.Entry(
            container,
            textvariable=self.email_var,
            font=("Arial", 12),
            width=30,
        )
        email_entry.pack(pady=(0, 10))

        # Password
        password_label = tk.Label(container, text="Password")
        password_label.pack(anchor="w")
        password_entry = tk.Entry(
            container,
            textvariable=self.password_var,
            font=("Arial", 12),
            width=30,
            show="*",
        )
        password_entry.pack(pady=(0, 20))

        # Login button
        login_button = tk.Button(
            container,
            text="Login",
            font=("Arial", 12, "bold"),
            command=self._on_login_clicked,
        )
        login_button.pack(pady=(0, 10))

        # Create Account Button
        create_account_button = tk.Button(
            container,
            text="Create Account",
            font=("Times New Roman", 12, "bold"),
            command=self._on_create_button_clicked,
        )
        create_account_button.pack(pady=(0, 10))

        # Enter key submits
        self.bind_all("<Return>", lambda _e: self._on_login_clicked())

    # ----------------- controller interaction -----------------

    def _on_login_clicked(self) -> None:
        email = self.email_var.get()
        password = self.password_var.get()
        self.controller.login(email, password)
    
    def _on_create_button_clicked(self) -> None:
        self.controller.go_to_register()

    # ----------------- hooks used by controller -----------------

    def show_error(self, message: str) -> None:
        messagebox.showerror("Login error", message)

    def refresh(self) -> None:
        """
        Clear fields when view is shown.
        """
        self.email_var.set("")
        self.password_var.set("")
