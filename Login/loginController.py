# Controller.py

class LoginController:
    def __init__(self, model, view):
        self.model = model
        self.view = view

        if hasattr(self.view, "set_handlers"):
            self.view.set_handlers(on_submit=self.handle_submit)

    def handle_submit(self):
        data = self.view.get_form_data() if hasattr(self.view, "get_form_data") else {}
        email = data.get("email", "")
        password = data.get("password", "")

        if not email or not password:
            self._error("Please enter email and password")
            return

        user = self.model.authenticate(email, password)
        if not user:
            self._error("Invalid email or password")
            return

        self._success(user)

    def _error(self, message: str):
        if hasattr(self.view, "show_error"):
            self.view.show_error(message)
        elif hasattr(self.view, "alert"):
            self.view.alert("Error", message)
        elif hasattr(self.view, "show_message"):
            self.view.show_message("Error", message)

    def _success(self, user: dict):
        role = user.get("role", "Unknown")
        if hasattr(self.view, "on_login_success"):
            self.view.on_login_success(user)
        elif hasattr(self.view, "show_success"):
            self.view.show_success(user)
        elif hasattr(self.view, "show_message"):
            self.view.show_message("Success", f"Welcome {user.get('name', '')} - Role: {role}")
