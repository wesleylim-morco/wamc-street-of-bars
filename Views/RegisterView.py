import tkinter as tk
from tkinter import messagebox, StringVar, OptionMenu

class RegisterView(tk.Frame):
    def __init__(self, master: tk.Misc, controller):
        super().__init__(master, bg="white")

        self.controller = controller

        self.name_var = tk.StringVar()
        self.email_var = tk.StringVar()
        self.password_var = tk.StringVar()
        self.confirmPwd_var = tk.StringVar()
        self.role_var = tk.StringVar()

        # initialize handlers to avoid attribute errors before set_handlers is called
        self._on_submit = None
        self._on_field_change = None

        # build UI
        self.build_ui()

    def build_ui(self) -> None:
        container = tk.Frame(self, bg="white")
        container.pack(expand=True)

        title = tk.Label(
            container,
            text="Create Account",
            font=("Times New Roman", 24, "bold"),
        )
        title.pack(pady=(0, 20))

        # Name
        name_label = tk.Label(container, text="Name")
        name_label.pack(anchor="w")
        name_entry = tk.Entry(
            container,
            textvariable=self.name_var,
            font=("Times New Roman", 12),
            width=30,
        )
        name_entry.pack(pady=(0, 10))

        # Email
        emailLabel = tk.Label(container, text="Email:")
        emailLabel.pack()
        self.emailEntry = tk.Entry(
            container, 
            textvariable=self.email_var, 
            font=('Times New Roman', 18),
            )
        self.emailEntry.pack(padx=10, pady=30)
       
        # Password
        passwordLabel = tk.Label(container, text="Password:")
        passwordLabel.pack()
        self.passwordEntry = tk.Entry(
            container, 
            textvariable=self.password_var, 
            font=('Times New Roman', 18),
            )
        self.passwordEntry.pack(padx=10, pady=30)
       
        # Confirm Password
        confirmPasswordLabel = tk.Label(container, text="Confirm Password:")
        confirmPasswordLabel.pack()
        self.confirmPasswordEntry = tk.Entry(
            container, 
            textvariable=self.confirmPwd_var, 
            font=('Times New Roman', 18),
            )
        self.confirmPasswordEntry.pack(padx=10, pady=30)
        
        # Roles
        # Roles (bind OptionMenu to self.role_var so get_form_data reads it)
        self.role_var.set("Select Role")
        self.roleChoice = OptionMenu(
            container,
            self.role_var,
            "Customer",
            "Bar Owner",
            "Police Officer",
            "City Council",
        )
        self.roleChoice.pack()
        
        # Register Button
        self.registerBtn = tk.Button(
            container, 
            text="Create Account", 
            font=('Times New Roman', 18), command=self._on_submit_click,
            )
        self.registerBtn.pack(padx=20, pady=20)

        # small labels to display field/form errors (used by show_errors)
        self.email_error = tk.Label(container, text="", fg="red")
        self.email_error.pack()
        self.password_error = tk.Label(container, text="", fg="red")
        self.password_error.pack()
        self.confirm_error = tk.Label(container, text="", fg="red")
        self.confirm_error.pack()

        # form-level message label
        self.message_label = tk.Label(container, text="", fg="red")
        self.message_label.pack()

        # Enter key submits
        self.bind_all("<Return>", lambda _e: self._on_submit_click())

        

    def _on_register_clicked(self) -> None:
        name = self.name_var.get()
        email = self.email_var.get()
        password = self.password_var.get()
        confirmPassword = self.confirmPwd_var.get()
        role = self.role_var.get()
        # delegate to submit handler for consistency
        self._on_submit_click()
        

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

    def _on_submit_click(self):
        if self._on_submit:
            self._on_submit()

    def _on_any_field_change(self, _event):
        if self._on_field_change:
            self._on_field_change()