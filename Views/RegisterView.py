import tkinter as tk
from tkinter import OptionMenu
from Views.AccountView import AccountView


class RegisterView(AccountView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Register Loaded")

        self.lang_section = "signup"

        self.username_var = tk.StringVar()
        self.email_var = tk.StringVar()
        self.password_var = tk.StringVar()
        self.confirmPwd_var = tk.StringVar()
        self.role_var = tk.StringVar()

        self.english_button.config(image=self.english_flag_image, command=self.change_to_english)
        self.spanish_button.config(image=self.spanish_flag_image, command=self.change_to_spanish)

        self.clear_inner()

        self.username_label = tk.Label(self.inner_container, text="", bg="white", fg="black")
        self.username_label.pack(anchor="w")
        self.username_entry = tk.Entry(self.inner_container, textvariable=self.username_var)
        self.username_entry.pack(fill="x", pady=(0, 10))

        self.email_label = tk.Label(self.inner_container, text="", bg="white", fg="black")
        self.email_label.pack(anchor="w")
        self.email_entry = tk.Entry(self.inner_container, textvariable=self.email_var)
        self.email_entry.pack(fill="x", pady=(0, 10))

        self.password_label = tk.Label(self.inner_container, text="", bg="white", fg="black")
        self.password_label.pack(anchor="w")
        self.password_entry = tk.Entry(self.inner_container, textvariable=self.password_var, show="*")
        self.password_entry.pack(fill="x", pady=(0, 10))

        self.confirm_password_label = tk.Label(self.inner_container, text="", bg="white", fg="black")
        self.confirm_password_label.pack(anchor="w")
        self.confirm_password_entry = tk.Entry(self.inner_container, textvariable=self.confirmPwd_var, show="*")
        self.confirm_password_entry.pack(fill="x", pady=(0, 10))

        self.role_label = tk.Label(self.inner_container, text="", bg="white", fg="black")
        self.role_label.pack(anchor="w")
        self.role_choice = OptionMenu(self.inner_container, self.role_var, "")
        self.role_choice.pack(fill="x", pady=(0, 10))

        self.toggle_button = tk.Button(
            self.inner_container, image=self.show_password_image, command=self.toggle_password
        )
        self.toggle_button.pack()

        self.primaryButton.config(command=self.on_register)
        self.secondaryButton.config(command=lambda: self.controller.nav.show("Login"))

        self.update_texts()

    def update_language_specific(self, strings: dict):
        self.username_label.config(text=strings.get("username_label", self.username_label.cget("text")))
        self.email_label.config(text=strings.get("email_label", self.email_label.cget("text")))
        self.password_label.config(text=strings.get("password_label", self.password_label.cget("text")))
        self.confirm_password_label.config(
            text=strings.get("confirm_password_label", self.confirm_password_label.cget("text"))
        )
        self.role_label.config(text=strings.get("role_label", self.role_label.cget("text")))

        options = strings.get(
            "role_options",
            ["Customer", "Bar Owner", "City Council", "Police Officer"],
        )
        menu = self.role_choice["menu"]
        menu.delete(0, "end")
        for opt in options:
            menu.add_command(label=opt, command=lambda value=opt: self.role_var.set(value))

        if self.role_var.get() not in options:
            self.role_var.set(options[0] if options else "")

    def on_register(self):
        self.controller.auth.register(
            self.username_var.get(),
            self.email_var.get(),
            self.password_var.get(),
            self.confirmPwd_var.get(),
            self.role_var.get(),
        )