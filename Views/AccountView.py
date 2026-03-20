# Base template for registration and login pages
import tkinter as tk
from PIL import Image, ImageTk


class AccountView(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg="white")
        self.controller = controller

        # language state (tracked on controller)
        self.lang = getattr(controller, "lang", "en")
        self.lang_section: str | None = None

        self.build_background()
        self.build_main_area()

        self.hide_password_image = ImageTk.PhotoImage(Image.open("Images/hide_password.png").resize((30, 30)))
        self.show_password_image = ImageTk.PhotoImage(Image.open("Images/show_password.png").resize((30, 30)))
        self.english_flag_image = ImageTk.PhotoImage(Image.open("Images/english_flag.png").resize((30, 30)))
        self.spanish_flag_image = ImageTk.PhotoImage(Image.open("Images/spanish_flag.png").resize((30, 30)))

        # Apply the initially selected language
        self.set_language(self.lang)

    def _get_section_strings(self) -> dict:
        if not self.lang_section:
            return {}
        return self.controller.get_section_strings(self.lang_section)

    def build_background(self):
        self.main_frame = tk.Frame(self, bg="#ffffff")
        self.main_frame.pack(fill="both", expand=True)

    def build_main_area(self):
        self.center_container = tk.Frame(
            self.main_frame,
            bg="#FFFFFF",
            width=500,
            height=1000,
            relief="solid",
            borderwidth=1,
        )
        self.center_container.pack(padx=40, anchor="n")

        self.language_container = tk.Frame(
            self.center_container,
            bg="#FFFFFF",
        )
        self.language_container.pack(pady=(0, 30))

        self.english_button = tk.Button(
            self.language_container,
            state="disabled",
        )
        self.english_button.pack()

        self.spanish_button = tk.Button(
            self.language_container,
            state="normal",
        )
        self.spanish_button.pack()

        self.title_label = tk.Label(
            self.center_container,
            bg="#ffffff",
            fg="#2196f3",
        )
        self.title_label.pack(pady=(0, 10))

        self.subtitle_label = tk.Label(
            self.center_container,
            bg="white",
            fg="#78909C",
        )
        self.subtitle_label.pack(pady=(0, 30))

        # Container for Text Fields and Labels
        self.inner_container = tk.Frame(self.center_container)
        self.inner_container.pack(pady=(0, 10))

        # Both Buttons
        self.primaryButton = tk.Button(
            self.center_container,
            text="test",
            font=("Times New Roman", 14, "bold"),
            bg="#2196F3",
            fg="#ffffff",
            activebackground="#1976D2",
            activeforeground="#ffffff",
            relief="flat",
            bd=0,
            cursor="hand2",
        )
        self.primaryButton.pack(fill="x", ipady=12, pady=(10, 0))

        self.secondaryButton = tk.Button(
            self.center_container,
            text="test",
            font=("Times New Roman", 14, "bold"),
            bg="#2196F3",
            fg="#ffffff",
            activebackground="#1976D2",
            activeforeground="#ffffff",
            relief="flat",
            bd=0,
            cursor="hand2",
        )
        self.secondaryButton.pack(fill="x", ipady=12, pady=(10, 0))

    def clear_inner(self):
        for w in self.inner_container.winfo_children():
            w.destroy()

    def toggle_password(self):
        if self.password_entry.cget("show") == "*":
            self.password_entry.config(show="")

            try:
                self.confirm_password_entry.config(show="")
            except AttributeError:
                pass
        else:
            self.password_entry.config(show="*")
            try:
                self.confirm_password_entry.config(show="*")
            except AttributeError:
                pass

        self._update_toggle_button_text()

    def _get_section_strings(self) -> dict:
        if not self.lang_section:
            return {}
        return self.controller.get_section_strings(self.lang_section)

    def _update_toggle_button_text(self):
        strings = self._get_section_strings()
        show_text = strings.get("show_password", "Show Password")
        hide_text = strings.get("hide_password", "Hide Password")

        if self.password_entry.cget("show") == "*":
            self.toggle_button.config(text=show_text, image=self.show_password_image)
        else:
            self.toggle_button.config(text=hide_text, image=self.hide_password_image)

    def update_texts(self):
        strings = self._get_section_strings()
        if not strings:
            return

        self.title_label.config(text=strings.get("title", self.title_label.cget("text")))
        self.subtitle_label.config(text=strings.get("subtitle", self.subtitle_label.cget("text")))

        self.primaryButton.config(text=strings.get("primary_button", self.primaryButton.cget("text")))
        self.secondaryButton.config(text=strings.get("secondary_button", self.secondaryButton.cget("text")))

        # Subclasses can override this to update their own labels / widgets.
        if hasattr(self, "update_language_specific"):
            try:
                self.update_language_specific(strings)
            except Exception:
                pass

        if hasattr(self, "toggle_button"):
            self._update_toggle_button_text()

    def set_language(self, lang: str):
        self.lang = lang
        if hasattr(self, "controller"):
            setattr(self.controller, "lang", lang)

        self.english_button.config(state="disabled" if lang == "en" else "normal")
        self.spanish_button.config(state="disabled" if lang == "es" else "normal")

        self.update_texts()

    def on_show(self):
        # Keep language in sync across views.
        self.set_language(getattr(self.controller, "lang", self.lang))

    def change_to_english(self):
        self.set_language("en")

    def change_to_spanish(self):
        self.set_language("es")
