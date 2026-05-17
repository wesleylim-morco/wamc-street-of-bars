import tkinter as tk
import customtkinter as ctk
from tkinter import OptionMenu
from Views.AccountView import AccountView

class RegisterView(AccountView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Register Loaded")

        self.username_var = tk.StringVar()
        self.email_var = tk.StringVar()
        self.password_var = tk.StringVar()
        self.confirmPwd_var = tk.StringVar()
        self.role_var = tk.StringVar(value="Select Role")

        self.title_label.config(text=self.controller.t("signup", "title", default="Register"))
        self.subtitle_label.config(text=self.controller.t("signup", "subtitle", default="Join us to discover the Best Bars"))

        self.clear_inner()

        # Username
        self.username_label = self._build_label(self.controller.t("signup", "username_label", default="Username"))
        self.username_entry = self._build_entry(self.username_var)

        # Email
        self.email_label = self._build_label(self.controller.t("signup", "email_label", default="Email"))
        self.email_entry = self._build_entry(self.email_var)

        # Password row with toggle
        self.password_label = self._build_label(self.controller.t("signup", "password_label", default="Password"))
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

        # Confirm Password
        self.confirm_password_label = self._build_label(self.controller.t("signup", "confirm_password_label", default="Confirm Password"))
        self.confirm_password_entry = self._build_entry(self.confirmPwd_var, show="*")

        # Role dropdown
        self.role_label = self._build_label(self.controller.t("signup", "role_label", default="Role"))
        self.role_choice = ctk.CTkOptionMenu(
            self.inner_container,
            variable=self.role_var,
            values=self.controller.get_section_strings("signup").get("role_options", ["Customer", "Bar Owner", "City Council", "Police Officer"]),
            fg_color="white",
            button_color="#4da6ff",
            button_hover_color="#3d96ef",
            dropdown_fg_color="white",
            dropdown_hover_color="#f0f4f8",
            dropdown_text_color="#2d3748",
            text_color="#2d3748",
            corner_radius=10,
            height=40,
            font=("Helvetica", 13),
        )
        self.role_choice.pack(fill="x", pady=(0, 4))

        self.primaryButton.configure(
            text=self.controller.t("signup", "primary_button", default="Create Account"),
            command=self.on_register
        )
        self.secondaryButton.configure(
            text=self.controller.t("signup", "secondary_button", default="Login"),
            command=lambda: self.controller.nav.show("Login")
        )

    def on_register(self):
        self.controller.auth.register(
            self.username_var.get(),
            self.email_var.get(),
            self.password_var.get(),
            self.confirmPwd_var.get(),
            self.role_var.get()
        )

    def set_language(self, lang: str) -> None:
        self.title_label.config(text=self.controller.t("signup", "title", default="Register"))
        self.subtitle_label.config(text=self.controller.t("signup", "subtitle", default="Join us to discover the Best Bars"))
        self.username_label.config(text=self.controller.t("signup", "username_label", default="Username"))
        self.email_label.config(text=self.controller.t("signup", "email_label", default="Email"))
        self.password_label.config(text=self.controller.t("signup", "password_label", default="Password"))
        self.confirm_password_label.config(text=self.controller.t("signup", "confirm_password_label", default="Confirm Password"))
        self.role_label.config(text=self.controller.t("signup", "role_label", default="Role"))
        self.role_choice.configure(
            values=self.controller.get_section_strings("signup").get("role_options", ["Customer", "Bar Owner", "City Council", "Police Officer"])
        )
        self.primaryButton.configure(text=self.controller.t("signup", "primary_button", default="Create Account"))
        self.secondaryButton.configure(text=self.controller.t("signup", "secondary_button", default="Login"))
        if hasattr(self, "update_language_buttons"):
            self.update_language_buttons()

    def on_show(self):
        self.set_language(self.controller.lang)
