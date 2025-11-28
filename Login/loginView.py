# View.py

import tkinter as tk
from tkinter import *
from tkinter import messagebox

class AppView(tk.Frame):
    def __init__(self, master: tk.Misc | None = None):
        self._root = master or tk.Tk()
        super().__init__(self._root, bg="white")
        self._root.title("Login")
        self._root.geometry("420x700")

        self._on_submit = None
        self._on_field_change = None

        self.email_var = tk.StringVar()
        self.password_var = tk.StringVar()

        self.build_ui()
        self.pack(fill="both", expand=True, padx=20, pady=20)

    def build_ui(self):
        mainframe = tk.Frame(self)
        mainframe.config(background="white")
        mainframe.pack(padx=20, pady=20)

        titleLabel = tk.Label(mainframe, text="Welcome Back", font=('Times New Roman', 18))
        titleLabel.pack(padx=20, pady=20)

        emailLabel = tk.Label(mainframe, text="Email:")
        emailLabel.pack()
        self.emailEntry = tk.Entry(mainframe, textvariable=self.email_var, font=('Times New Roman', 18))
        self.emailEntry.pack(padx=10, pady=30)

        passwordLabel = tk.Label(mainframe, text="Password:")
        passwordLabel.pack()
        self.passwordEntry = tk.Entry(mainframe, textvariable=self.password_var, font=('Times New Roman', 18), show="*")
        self.passwordEntry.pack(padx=10, pady=30)

        self.loginBtn = tk.Button(mainframe, text="Login", font=('Times New Roman', 18), command=self._on_submit_click)
        self.loginBtn.pack(padx=20, pady=20)

        self.emailEntry.bind("<KeyRelease>", self._on_field_change_event)
        self.passwordEntry.bind("<KeyRelease>", self._on_field_change_event)
        self._root.bind("<Return>", lambda e: self._on_submit_click())

    def _on_submit_click(self):
        if self._on_submit:
            self._on_submit()

    def _on_create_account_click(self):
        self

    def _on_field_change_event(self, _e=None):
        if self._on_field_change:
            self._on_field_change()

    def set_handlers(self, on_submit=None, on_field_change=None):
        self._on_submit = on_submit
        self._on_field_change = on_field_change

    def get_form_data(self):
        return {
            "email": self.email_var.get(),
            "password": self.password_var.get(),
        }

    def show_error(self, message: str):
        messagebox.showerror("Error", message)

    def show_message(self, title: str, message: str):
        messagebox.showinfo(title, message)

    def show_success(self, user: dict):
        name = user.get("name", "")
        role = user.get("role", "Unknown")
        self.show_message("Success", f"Welcome {name} - Role: {role}")

    def on_login_success(self, user: dict):
        self.show_success(user)

    def run(self):
        self._root.mainloop()
