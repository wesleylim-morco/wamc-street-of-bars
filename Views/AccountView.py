import tkinter as tk
import customtkinter as ctk
from PIL import Image, ImageTk

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

class AccountView(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg="white")
        self.controller = controller

        self.build_background()
        self.build_main_area()

        self.hide_password_image = ctk.CTkImage(light_image=Image.open("Images/hide_password.png"), size=(24, 24))
        self.show_password_image = ctk.CTkImage(light_image=Image.open("Images/show_password.png"), size=(24, 24))

    def build_background(self):
        # Canvas fills the whole frame for drawing blobs + letters
        self.main_frame = tk.Canvas(self, bg="white", highlightthickness=0)
        self.main_frame.pack(fill="both", expand=True)

        # Redraw background whenever window resizes
        self.main_frame.bind("<Configure>", self._draw_background)

    def _draw_background(self, event=None):
        w = self.main_frame.winfo_width()
        h = self.main_frame.winfo_height()

        self.main_frame.delete("background")

        # Top left dark blue blob
        self.main_frame.create_oval(
            -200, -200, w * 0.55, h * 0.75,
            fill="#1565C0", outline="", tags="background"
        )

        # Bottom right light blue blob
        self.main_frame.create_oval(
            w * 0.45, h * 0.35, w + 200, h + 200,
            fill="#90CAF9", outline="", tags="background"
        )

        # Calculate font size based on window size so letters scale too
        font_size = max(80, int(h * 0.35))
        positions = [0.08, 0.28, 0.72, 0.92]

        letters = ["W", "A", "M", "C"]

        for letter, pos in zip(letters, positions):
            self.main_frame.create_text(
                w * pos, h * 0.55,
                text=letter,
                font=("Helvetica", font_size, "bold"),
                fill="white",
                anchor="center",
                tags="background"
            )

    def build_main_area(self):
        # Card sits ON TOP of the canvas using place
        self.center_container = ctk.CTkFrame(
            self,
            fg_color="white",
            corner_radius=20,
            border_width=1,
            border_color="#e2e8f0",
            width=420
        )
        self.center_container.place(relx=0.5, rely=0.5, anchor="center")

        # Logo
        try:
            logo_img = Image.open("Images/logo.png").convert("RGBA").resize((64, 64))
            self.logo_photo = ImageTk.PhotoImage(logo_img)
            logo_label = tk.Label(
                self.center_container,
                image=self.logo_photo,
                bg="white"
            )
            logo_label.pack(pady=(30, 10))
        except Exception:
            tk.Label(
                self.center_container,
                text="WAMC",
                font=("Helvetica", 20, "bold"),
                fg="#4da6ff",
                bg="white"
            ).pack(pady=(30, 10))

        # Title
        self.title_label = tk.Label(
            self.center_container,
            text="",
            font=("Helvetica", 22, "bold"),
            bg="white",
            fg="#2d3748"
        )
        self.title_label.pack(pady=(0, 4))

        # Subtitle
        self.subtitle_label = tk.Label(
            self.center_container,
            text="",
            font=("Helvetica", 13),
            bg="white",
            fg="#718096"
        )
        self.subtitle_label.pack(pady=(0, 24))

        self.language_button_row = tk.Frame(self.center_container, bg="white")
        self.language_button_row.pack(anchor="center", padx=32, pady=(0, 8))

        import functools

        self.language_buttons: dict[str, ctk.CTkButton] = {}
        for code, label in [("en", "EN"), ("es", "ES")]:
            btn = ctk.CTkButton(
                self.language_button_row,
                text=label,
                command=functools.partial(self.controller.set_language, code),
                fg_color="#d1d5db",
                hover_color="#cbd5e1",
                text_color="#1f2937",
                corner_radius=14,
                width=40,
                height=30,
                font=("Helvetica", 12, "bold"),
            )
            btn.pack(side="left", padx=(0, 6))
            self.language_buttons[code] = btn

        # Inner container for fields
        self.inner_container = tk.Frame(
            self.center_container,
            bg="white",
            width=356
        )
        self.inner_container.pack(fill="x", padx=32, pady=(0, 10))
        self.inner_container.pack_propagate(False)

        # Primary button
        self.primaryButton = ctk.CTkButton(
            self.center_container,
            text="",
            fg_color="#4da6ff",
            hover_color="#3d96ef",
            text_color="white",
            corner_radius=10,
            height=44,
            font=("Helvetica", 14, "bold"),
        )
        self.primaryButton.pack(fill="x", padx=32, pady=(8, 0))

        # Divider
        divider_frame = tk.Frame(self.center_container, bg="white")
        divider_frame.pack(fill="x", padx=32, pady=(12, 0))
        tk.Frame(divider_frame, bg="#e2e8f0", height=1).pack(
            side="left", fill="x", expand=True, pady=8
        )
        tk.Label(
            divider_frame,
            text=" or ",
            fg="#a0aec0",
            bg="white",
            font=("Helvetica", 11)
        ).pack(side="left")
        tk.Frame(divider_frame, bg="#e2e8f0", height=1).pack(
            side="left", fill="x", expand=True, pady=8
        )

        # Secondary button
        self.secondaryButton = ctk.CTkButton(
            self.center_container,
            text="",
            fg_color="white",
            hover_color="#f0f4f8",
            text_color="#4da6ff",
            corner_radius=10,
            height=44,
            border_width=1,
            border_color="#4da6ff",
            font=("Helvetica", 14, "bold"),
        )
        self.secondaryButton.pack(fill="x", padx=32, pady=(0, 30))

    def clear_inner(self):
        for w in self.inner_container.winfo_children():
            w.destroy()
        self.inner_container.pack_propagate(True)

    def _build_label(self, text):
        label = tk.Label(
            self.inner_container,
            text=text,
            font=("Helvetica", 12, "bold"),
            fg="#4a5568",
            bg="white"
        )
        label.pack(anchor="w", pady=(8, 2))
        return label

    def _build_entry(self, textvariable, show=""):
        entry = ctk.CTkEntry(
            self.inner_container,
            textvariable=textvariable,
            show=show,
            fg_color="white",
            border_color="#e2e8f0",
            border_width=1,
            corner_radius=10,
            height=40,
            font=("Helvetica", 13),
            text_color="#2d3748",
        )
        entry.pack(fill="x", pady=(0, 4))
        return entry

    def toggle_password(self):
        if self.password_entry.cget("show") == "*":
            self.password_entry.configure(show="")
            try:
                self.confirm_password_entry.configure(show="")
            except AttributeError:
                pass
            self.toggle_button.configure(image=self.hide_password_image)
        else:
            self.password_entry.configure(show="*")
            try:
                self.confirm_password_entry.configure(show="*")
            except AttributeError:
                pass
            self.toggle_button.configure(image=self.show_password_image)

    def set_language(self, lang: str) -> None:
        if hasattr(self, "on_show"):
            self.on_show()

    def update_language_buttons(self) -> None:
        current = getattr(self.controller, "lang", "en")
        for code, btn in self.language_buttons.items():
            if code == current:
                btn.configure(fg_color="#1e88e5", text_color="white")
            else:
                btn.configure(fg_color="#d1d5db", text_color="#1f2937")

    def reload_view(self) -> None:
        return

    def on_show(self):
        if hasattr(self, "update_language_buttons"):
            self.update_language_buttons()
