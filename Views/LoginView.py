import tkinter as tk
import customtkinter as ctk
from Views.AccountView import AccountView

class LoginView(AccountView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Login Loaded")

        self.email_var = tk.StringVar()
        self.password_var = tk.StringVar()

        self.title_label.config(text="Login")
        self.subtitle_label.config(text="Log in to continue")

        self.clear_inner()

        # Email
        self._build_label("Email")
        self.email_entry = self._build_entry(self.email_var)

        # Password row with toggle
        self._build_label("Password")
        pwd_row = tk.Frame(self.inner_container, bg="white")
        pwd_row.pack(fill="x", pady=(0, 4))

        self.password_entry = ctk.CTkEntry(
            pwd_row,
            textvariable=self.password_var,
            show="*",
            fg_color="white",
            border_color="#e2e8f0",
            border_width=1,
            corner_radius=10,
            height=40,
            font=("Helvetica", 13),
            text_color="#2d3748",
        )
        self.password_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.toggle_button = ctk.CTkButton(
            pwd_row,
            image=self.show_password_image,
            text="",
            fg_color="white",
            hover_color="#f0f4f8",
            border_width=1,
            border_color="#e2e8f0",
            corner_radius=10,
            width=40,
            height=40,
            command=self.toggle_password
        )
        self.toggle_button.pack(side="right")

        self.primaryButton.configure(
            text="Login", 
            command=self.on_login)
        
        self.secondaryButton.configure(
            text="Create an Account",
            command=lambda: self.controller.nav.show("Register")
        )

    def on_login(self):
        self.controller.auth.login(
            self.email_var.get(),
            self.password_var.get()
        )