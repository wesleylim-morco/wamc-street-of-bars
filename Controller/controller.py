import tkinter as tk
from tkinter import messagebox

from Model.model import Model

from Views.LoginView import LoginView
from Views.RegisterView import RegisterView
from Views.CustomerView import CustomerView
from Views.BarOwnerView import BarOwnerView
from Views.CityCouncilView import CityCouncilView
from Views.PoliceOfficerView import PoliceOfficerView
from Views.CrowdednessMapView import CrowdednessMapView

class AuthController:
    def __init__(self, app):
        self.app = app

    def login(self, email:str, password:str):
        user = self.app.model.authenticate(email, password)

        if not user:
            messagebox.showerror(
                self.app.t("common", "login_error_title", "Login Error"),
                self.app.t("common", "login_error_message", "Invalid email or password"),
            )
            print("Invalid email or password, or fail")
            return

        role = (user.role or "").strip().lower()

        routes = {
            "customer": "Customer",
            "city council": "City",
            "bar owner": "Owner",
            "police officer": "Police"
        }

        template = self.app.t(
            "common",
            "login_success_message",
            "Login successful.\n\nEmail: {email}\nRole: {role}"
        )

        message = template.format(email=email.strip(), role=role.strip())

        messagebox.showinfo(
            title=self.app.t("common", "login_success_title", "Login Successful"),
            message=message,
        )

        page = routes.get(role)
        if not page:
            print(f"Unknown role: {role}")
            return
        self.app.nav.route(page)

    def register(self, username:str, email: str, password: str, confirm: str, role: str):
        result = self.app.model.create_account(username, email, password, confirm, role)

        if not result.ok:
            if result.field_errors:
                lines = [f"{k}: {v}" for k, v in result.field_errors.items()]
                messagebox.showerror(
                    self.app.t("common", "registration_error_title", "Registration Error"),
                    "\n".join(lines),
                )

            messagebox.showerror(
                self.app.t("common", "registration_error_title", "Registration Error"),
                result.form_error or self.app.t(
                    "common",
                    "registration_error_message",
                    "Registration failed",
                ),
            )
            return False
        
        template = self.app.t(
            "common",
            "account_created_message",
            "Account created successfully.\n\nName: {name}\nEmail: {email}\nRole: {role}",
        )

        message = template.format(
            name=username.strip(),
            email=email.strip(),
            role=role.strip(),
        )
        
        messagebox.showinfo(
            title=self.app.t("common", "account_created_title", "Account Created"),
            message=message,
        )

        self.app.nav.route("Login")
        return True

class NavigationController:
    def __init__(self, app):
        self.app = app

        self.current_view: str | None = None
        self.history: list[str] = []

    def show(self, name: str) -> None:
        frame = self.app.frames.get(name)
        if frame is None:
            raise KeyError(
                f"View '{name}' not registered. Registered: {list(self.app.frames.keys())}"
            )
        frame.tkraise()
        if hasattr(frame, "on_show"):
            frame.on_show()

        self.current_view = name

    def route(self, name: str) -> None:
        name = (name or "").strip()
        if not name or name not in self.app.frames:
            return

        if self.current_view and self.current_view != name:
            self.history.append(self.current_view)

        self.show(name)

    def go_back(self, fallback: str = "Customer") -> None:
        while self.history and self.history[-1] == self.current_view:
            self.history.pop()

        if self.history:
            self.show(self.history.pop())
            return

        if fallback in self.app.frames:
            self.show(fallback)

class Controller:
    def __init__(self, root: tk.Tk, container: tk.Frame):
        self.root = root
        self.container = container
        self.model = Model()

        # Application-wide language state
        self.lang = "en"

        self.nav = NavigationController(self)
        self.auth = AuthController(self)

        self.frames: dict[str, tk.Frame] = {}

        self._register_views()
        # Starter Page
        self.nav.show("Login")

        self.current_user: str | None = None

    def t(self, section: str, key: str, default: str = "", area: str | None = None) -> str:
        return self.model.get_translation(self.lang, section, key, default, area)

    def get_section_strings(self, section: str, area: str | None = None) -> dict:
        return self.model.get_translations_section(self.lang, section, area)

    def _register_views(self) -> None:
        pages = {
            "Login": LoginView,
            "Register": RegisterView,
            "Customer": CustomerView,
            "Owner": BarOwnerView,
            "City": CityCouncilView,
            "Police": PoliceOfficerView,
            "Map": CrowdednessMapView
        }

        for name, view_cls in pages.items():
            frame = view_cls(self.container, controller=self)
            frame.place(relx=0, rely=0, relwidth=1, relheight=1)
            self.frames[name] = frame

    def set_language(self, lang: str):
        lang = (lang or "").strip().lower()
        if lang not in ("en", "es"):
            return

        self.lang = lang

        if self.nav.current_view and self.nav.current_view in self.frames:
            frame = self.frames[self.nav.current_view]
            if hasattr(frame, "set_language"):
                try:
                    frame.set_language(lang)
                except Exception:
                    pass

            if hasattr(frame, "on_show"):
                frame.on_show()

    def get_current_user(self):
        user = self.model.current_user
        if user:
            template = self.t(
                "common",
                "hello_user",
                "Hello Dear {role} {name}"
            )
            return template.format(role=user.role.title(), name=user.name)

        return self.t("common", "hello_guest", "Hello Dear Guest")

    def load_bars_from_json(self) -> list[dict]:
        bars = self.model.load_bars()

        items: list[dict] = []

        for b in bars:
            items.append({
                "id": b.id,
                "name": b.name,
                "address": b.address
            })

        return items