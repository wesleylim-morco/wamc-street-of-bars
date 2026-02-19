import tkinter as tk
from Views.AccountView import AccountView

class LoginView(AccountView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Login Loaded")

        self.email_var = tk.StringVar()
        self.password_var = tk.StringVar()

        self.english_button.config(image=self.english_flag_image, command=self.change_to_spanish)
        self.spanish_button.config(image=self.spanish_flag_image, command=self.change_to_english)
        self.title_label.config(text="Login")
        self.subtitle_label.config(text="Log in to continue")

        self.clear_inner()

        tk.Label(self.inner_container, text="Email", bg="white", fg="black").pack(anchor="w")
        self.email_entry = tk.Entry(self.inner_container, textvariable=self.email_var)
        self.email_entry.pack(fill="x", pady=(0, 10))

        tk.Label(self.inner_container, text="Password", bg="white", fg="black").pack(anchor="w")
        self.password_entry = tk.Entry(self.inner_container, textvariable=self.password_var, show="*")
        self.password_entry.pack(fill="x", pady=(0, 10))

        self.toggle_button = tk.Button(self.inner_container, image=self.show_password_image, command=self.toggle_password)
        self.toggle_button.pack()

        self.primaryButton.config(text="Login", command=self.on_login)
        self.secondaryButton.config(text="Create an Account", command=lambda: self.controller.nav.show("Register"))

    def on_login(self):
        self.controller.auth.login(
            self.email_var.get(),
            self.password_var.get()
        )