import tkinter as tk
from Views.AccountView import AccountView


class LoginView(AccountView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Login Loaded")

        self.lang_section = "login"

        self.email_var = tk.StringVar()
        self.password_var = tk.StringVar()

        self.english_button.config(image=self.english_flag_image, command=self.change_to_english)
        self.spanish_button.config(image=self.spanish_flag_image, command=self.change_to_spanish)

        self.clear_inner()

        self.email_label = tk.Label(self.inner_container, text="", bg="white", fg="black")
        self.email_label.pack(anchor="w")
        self.email_entry = tk.Entry(self.inner_container, textvariable=self.email_var)
        self.email_entry.pack(fill="x", pady=(0, 10))

        self.password_label = tk.Label(self.inner_container, text="", bg="white", fg="black")
        self.password_label.pack(anchor="w")
        self.password_entry = tk.Entry(self.inner_container, textvariable=self.password_var, show="*")
        self.password_entry.pack(fill="x", pady=(0, 10))

        self.toggle_button = tk.Button(
            self.inner_container, image=self.show_password_image, command=self.toggle_password
        )
        self.toggle_button.pack()

        self.primaryButton.config(command=self.on_login)
        self.secondaryButton.config(command=lambda: self.controller.nav.show("Register"))

        self.update_texts()

    def update_language_specific(self, strings: dict):
        self.email_label.config(text=strings.get("email_label", self.email_label.cget("text")))
        self.password_label.config(text=strings.get("password_label", self.password_label.cget("text")))

    def on_login(self):
        self.controller.auth.login(
            self.email_var.get(),
            self.password_var.get(),
        )