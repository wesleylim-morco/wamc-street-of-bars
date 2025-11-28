import tkinter as tk
from tkinter import *

from registerModel import AppModel, RegistrationResult

class AppController:
    def __init__(self, model: AppModel, view):
        self.model = model
        self.view = view

        self.view.set_handlers(
            on_submit = self.handle_submit,
            on_field_change = self.handle_field_change
        )
    
    def handle_field_change(self):
        data = self.view.get_form_data()
    
    def handle_submit(self):
        data = self.view.get_form_data()
        name = data.get("name", "")
        email = data.get("email", "")
        password = data.get("password", "")
        role = data.get("role", "")
        confirm = data.get("confirm", "")

        self.view.set_loading(True)
        try:
            result: RegistrationResult = self.model.register_user(name, email, password, role, confirm)
            if result.ok:
                self.view.show_errors({}, None)
                self.view.show_success("Account created successfully")
            
            else:
                self.view.show_errors(result.field_errors, result.form_error)
        
        except Exception:
            self.view.show_errors({}, "Something went wrong. Please try again")
        
        finally:
            self.view.set_loading(False)

        