import tkinter as tk
import customtkinter as ctk
from Views.chatbot_view import ChatbotView

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


class BaseView(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        self.build_main_frame()
        self.build_header()
        self.build_subtitle()
        self.build_main_info_area()
        self._chatbot_window = None
        self._add_chatbot_button()

    def build_main_frame(self):
        self.main_frame = tk.Frame(self, bg="#f0f4f8")
        self.main_frame.pack(fill="both", expand=True)

    def build_header(self):
        self.header_wrap = tk.Frame(self.main_frame, bg="#f0f4f8")
        self.header_wrap.pack(fill="x", padx=40, pady=(30, 0))

        self.header = ctk.CTkFrame(
            self.header_wrap,
            fg_color="#4da6ff",
            corner_radius=16,
            height=120
        )
        self.header.pack(fill="x")
        self.header.pack_propagate(False)

        self.inner = tk.Frame(self.header, bg="#4da6ff")
        self.inner.pack(fill="both", expand=True, padx=24, pady=16)

        left = tk.Frame(self.inner, bg="#4da6ff")
        left.pack(side="left", fill="both", expand=True)

        self.welcome_text = tk.Label(
            left,
            text="Hello Dear Guest",
            fg="white",
            bg="#4da6ff",
            font=("Helvetica", 12)
        )
        self.welcome_text.pack(anchor="w")

        self.sub_role_label = tk.Label(
            left,
            text="",
            fg="#cce5ff",
            bg="#4da6ff",
            font=("Helvetica", 11)
        )
        self.sub_role_label.pack(anchor="w", pady=(8, 0))

        self.role_label = tk.Label(
            left,
            text="",
            fg="white",
            bg="#4da6ff",
            font=("Helvetica", 22, "bold")
        )
        self.role_label.pack(anchor="w")

        right = tk.Frame(self.inner, bg="#4da6ff")
        right.pack(side="right", anchor="center")

        try:
            from PIL import Image, ImageTk
            logo_img = Image.open("Images/logo.png").convert("RGBA").resize((40, 40))
            self.logo_photo = ImageTk.PhotoImage(logo_img)
            tk.Label(
                right,
                image=self.logo_photo,
                bg="#4da6ff"
            ).pack(anchor="e", pady=(0, 6))
        except Exception:
            pass

        self.logout_button = ctk.CTkButton(
            right,
            text="Logout",
            fg_color="#e74c3c",
            hover_color="#c0392b",
            text_color="white",
            corner_radius=12,
            height=36,
            border_width=1,
            border_color="#ec7063",
            font=("Helvetica", 12),
            command=self.logout
        )
        self.logout_button.pack(side="right", padx=(8, 0))

        self.map_button = ctk.CTkButton(
            right,
            text="Crowdedness Map",
            fg_color="#1e88e5",
            hover_color="#1669c1",
            text_color="white",
            corner_radius=12,
            height=36,
            border_width=1,
            border_color="#90caf9",
            font=("Helvetica", 12),
            command=lambda: self.controller.nav.route("Map")
        )
        self.map_button.pack(side="right")

    def _add_chatbot_button(self):
        self.chat_btn = ctk.CTkButton(
            self.main_frame,
            text="WAMC Assistant",
            width=130,
            height=38,
            corner_radius=10,
            fg_color="#4da6ff",
            hover_color="#1e88e5",
            font=("Helvetica", 12, "bold"),
            command=self._toggle_chatbot,
        )
        self.chat_btn.place(relx=1.0, rely=1.0, x=-36, y=-20, anchor="se")
    def _toggle_chatbot(self):
        if self._chatbot_window is None or not self._chatbot_window.winfo_exists():
            self._chatbot_window = ChatbotView(self, self.controller)
        elif self._chatbot_window.winfo_viewable():
            self._chatbot_window.withdraw()
        else:
            self._chatbot_window.deiconify()
            self._chatbot_window.lift()

    def build_subtitle(self):
        self.subtitle_wrap = tk.Frame(self.main_frame, bg="#f0f4f8")
        self.subtitle_wrap.pack(fill="x", padx=40, pady=(16, 0))

        self.subtitle_card = ctk.CTkFrame(
            self.subtitle_wrap,
            fg_color="white",
            corner_radius=12,
            border_width=1,
            border_color="#e2e8f0"
        )
        self.subtitle_card.pack(fill="x")

        self.subtitle_label = tk.Label(
            self.subtitle_card,
            text="",
            fg="#5a6c7d",
            bg="white",
            font=("Helvetica", 12),
            pady=10
        )
        self.subtitle_label.pack()

    def build_main_info_area(self):
        self.main_container = tk.Frame(self.main_frame, bg="#f0f4f8")
        self.main_container.pack(fill="both", expand=True, padx=40, pady=20)

    def hide_subtitle(self):
        self.subtitle_wrap.pack_forget()

    def update_district_badge(self):
        district = self.controller.get_current_user_district()

        base = self.sub_role_label.cget("text")
        if " · " in base:
            base = base.split(" · ")[0]

        if district:
            self.sub_role_label.config(text=f"{base} · {district}")
        else:
            self.sub_role_label.config(text=base)

    def build_sidebar(self) -> None:
        self.sidebar = ctk.CTkFrame(
            self.main_frame,
            fg_color="white",
            corner_radius=16,
            border_width=1,
            border_color="#e2e8f0",
            width=320
        )
        self.sidebar.pack(side="right", fill="y")

        title = tk.Label(
            self.sidebar,
            text="Understanding the Data",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 13, "bold")
        )
        title.pack(anchor="w", padx=20, pady=(25, 20))

    def clear_main(self):
        for w in self.main_container.winfo_children():
            w.destroy()

    def on_show(self):
        if hasattr(self, "welcome_text") and self.welcome_text.winfo_exists():
            self.welcome_text.config(text=self.controller.get_current_user())

    def logout(self):
        if self._chatbot_window and self._chatbot_window.winfo_exists():
            self._chatbot_window.withdraw()
            self._chatbot_window.conversation_history = []
            for widget in self._chatbot_window.scroll_frame.winfo_children():
                widget.destroy()
        self.controller.model.user_model.current_user = None
        self.controller.nav.route("Login")