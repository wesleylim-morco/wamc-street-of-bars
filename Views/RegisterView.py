import tkinter as tk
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

        self.english_button.config(image=self.english_flag_image, command=self.change_to_spanish)
        self.spanish_button.config(image=self.spanish_flag_image, command=self.change_to_english)
        self.title_label.config(text="Register")
        self.subtitle_label.config(text="Join us to discover the Best Bars")


        self.clear_inner()

        tk.Label(self.inner_container, text="Username", bg="white", fg="black").pack(anchor="w")
        self.username_entry = tk.Entry(self.inner_container, textvariable=self.username_var)
        self.username_entry.pack(fill="x", pady=(0, 10))

        tk.Label(self.inner_container, text="Email", bg="white", fg="black").pack(anchor="w")
        self.email_entry = tk.Entry(self.inner_container, textvariable=self.email_var)
        self.email_entry.pack(fill="x", pady=(0, 10))

        tk.Label(self.inner_container, text="Password", bg="white", fg="black").pack(anchor="w")
        self.password_entry = tk.Entry(self.inner_container, textvariable=self.password_var, show="*")
        self.password_entry.pack(fill="x", pady=(0, 10))

        tk.Label(self.inner_container, text="Confirm Password", bg="white", fg="black").pack(anchor="w")
        self.confirm_password_entry = tk.Entry(self.inner_container, textvariable=self.confirmPwd_var, show="*")
        self.confirm_password_entry.pack(fill="x", pady=(0, 10))

        tk.Label(self.inner_container, text="Role", bg="white", fg="black").pack(anchor="w")
        self.role_choice = OptionMenu(self.inner_container, self.role_var, "Customer", "Bar Owner", "City Council", "Police Officer")
        self.role_choice.pack(fill="x", pady=(0, 10))

        self.toggle_button = tk.Button(self.inner_container, image=self.show_password_image, command=self.toggle_password)
        self.toggle_button.pack()

        self.primaryButton.config(text="Create Account", command=self.on_register)
        self.secondaryButton.config(text="Login", command=lambda: self.controller.nav.show("Login"))

    def on_register(self):
        self.controller.auth.register(
            self.username_var.get(),
            self.email_var.get(),
            self.password_var.get(),
            self.confirmPwd_var.get(),
            self.role_var.get()
        )