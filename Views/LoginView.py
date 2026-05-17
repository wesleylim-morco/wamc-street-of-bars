import tkinter as tk
import customtkinter as ctk
from Views.AccountView import AccountView

class LoginView(AccountView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Login Loaded")

        self.email_var = tk.StringVar()
        self.password_var = tk.StringVar()

        self.title_label.config(text=self.controller.t("login", "title", default="Login"))
        self.subtitle_label.config(text=self.controller.t("login", "subtitle", default="Log in to continue"))

        self.clear_inner()

        # Email
        self.email_label = self._build_label(self.controller.t("login", "email_label", default="Email"))
        self.email_entry = self._build_entry(self.email_var)

        # Password row with toggle
        self.password_label = self._build_label(self.controller.t("login", "password_label", default="Password"))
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
            text=self.controller.t("login", "primary_button", default="Login"),
            command=self.on_login
        )
        self.secondaryButton.configure(
            text=self.controller.t("login", "secondary_button", default="Create an Account"),
            command=lambda: self.controller.nav.show("Register")
        )

    def on_login(self):
        self.controller.auth.login(
            self.email_var.get(),
            self.password_var.get()
        )

    def set_language(self, lang: str) -> None:
        self.title_label.config(text=self.controller.t("login", "title", default="Login"))
        self.subtitle_label.config(text=self.controller.t("login", "subtitle", default="Log in to continue"))
        self.email_label.config(text=self.controller.t("login", "email_label", default="Email"))
        self.password_label.config(text=self.controller.t("login", "password_label", default="Password"))
        self.primaryButton.configure(text=self.controller.t("login", "primary_button", default="Login"))
        self.secondaryButton.configure(text=self.controller.t("login", "secondary_button", default="Create an Account"))
        if hasattr(self, "update_language_buttons"):
            self.update_language_buttons()

    def on_show(self):
        self.set_language(self.controller.lang)
