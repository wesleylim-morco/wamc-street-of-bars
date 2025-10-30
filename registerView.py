import tkinter as tk
from tkinter import *

class AppView(tk.Frame):
    def __init__(self, master: tk.Misc):
        super().__init__(master, bg="white")
        self.master.title("Registration")
        self.master.geometry("420x600")

        self._on_submit = None
        self._on_form_change = None

        self.name_var = tk.StringVar()
        self.email_var = tk.StringVar()
        self.password_var = tk.StringVar()
        self.confirmPwd_var = tk.StringVar()
        self.role_var = tk.StringVar()

        self.build_ui()
        self.pack(fill = "both", expand = True, padx = 20, pady = 20)

    def build_ui(self):
        mainframe = tk.Frame(self)
        mainframe.config(background="white")
        mainframe.pack(padx=20, pady=20)

        titleLabel = tk.Label(mainframe, text="Create Account", font=('Times New Roman', 18))
        titleLabel.pack(padx=20, pady=20)

        nameLabel = tk.Label(mainframe, text="Name:")
        nameLabel.pack()
        self.nameEntry = tk.Entry(mainframe, textvariable=self.name_var, font=("Times New Roman", 18))
        self.nameEntry.pack()

        emailLabel = tk.Label(mainframe, text="Email:")
        emailLabel.pack()
        self.emailEntry = tk.Entry(mainframe, textvariable=self.email_var, font=('Times New Roman', 18))
        self.emailEntry.pack(padx=10, pady=30)

        passwordLabel = tk.Label(mainframe, text="Password:")
        passwordLabel.pack()
        self.passwordEntry = tk.Entry(mainframe, textvariable=self.password_var, font=('Times New Roman', 18))
        self.passwordEntry.pack(padx=10, pady=30)

        confirmPasswordLabel = tk.Label(mainframe, text="Confirm Password:")
        confirmPasswordLabel.pack()
        self.confirmPasswordEntry = tk.Entry(mainframe, textvariable=self.confirmPwd_var, font=('Times New Roman', 18))
        self.confirmPasswordEntry.pack(padx=10, pady=30)

        roles = StringVar(mainframe)
        roles.set("Select Role")
        self.roleChoice = OptionMenu(mainframe, roles, "Customer", "Bar Owner", "Police Officer", "City Council")
        self.roleChoice.pack()

        self.registerBtn = tk.Button(mainframe, text="Create Account", font=('Times New Roman', 18), command=self._on_submit_click)
        self.registerBtn.pack(padx=20, pady=20)

    def set_handlers(self, on_submit, on_field_change):
        self._on_submit = on_submit
        self._on_field_change = on_field_change
    
    def get_form_data(self):
        return {
            "name": self.name_var.get(),
            "email": self.email_var.get(),
            "password": self.password_var.get(),
            "confirm": self.confirmPwd_var.get(),
            "role": self.role_var.get()
        }
    
    def show_errors(self, field_errors: dict, form_error: str | None):
        self.email_error.config(text="")
        self.password_error.config(text="")
        self.confirm_error.config(text="")
        self.message_label.config(text="")

        if "email" in field_errors:
            self.email_error.config(text=field_errors["email"])
        if "password" in field_errors:
            self.password_error.config(text=field_errors["password"])
        if "confirm" in field_errors:
            self.confirm_error.config(text=field_errors["confirm"])

        if form_error:
            self.message_label.config(text=form_error, fg="red")

    def show_success(self, message: str):
        self.email_error.config(text="")
        self.password_error.config(text="")
        self.confirm_error.config(text="")
        self.message_label.config(text=message, fg="green")
        self.name_var.set("")
        self.email_var.set("")
        self.password_var.set("")
        self.confirmPwd_var.set("")
        self.role_var.set("")

    def set_loading(self, is_loading: bool):
        state = "disabled" if is_loading else "normal"
        self.nameEntry.configure(state=state)
        self.emailEntry.configure(state=state)
        self.passwordEntry.configure(state=state)
        self.confirmPasswordEntry.configure(state=state)
        self.role_var.configure(state=state)
        self.registerBtn.configure(state=state, text=("Creating..." if is_loading else "Create Account"))

    def _on_submit_click(self):
        if self._on_submit:
            self._on_submit()

    def _on_any_field_change(self, _event):
        if self._on_field_change:
            self._on_field_change()
    
