import tkinter as tk
import customtkinter as ctk
import functools

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


class BaseView(tk.Frame):
    auto_refresh_interval_ms: int | None = None

    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        self._auto_refresh_job = None
        self._auto_refresh_active = False

        self.build_main_frame()
        self.build_header()
        self.build_subtitle()
        self.build_main_info_area()
        self._chatbot_window = None

    def build_main_frame(self):
        self.main_frame = tk.Frame(self, bg="#f0f4f8")
        self.main_frame.pack(fill="both", expand=True)

        self.main_frame.grid_rowconfigure(0, weight=0)
        self.main_frame.grid_rowconfigure(1, weight=0)
        self.main_frame.grid_rowconfigure(2, weight=1)
        self.main_frame.grid_columnconfigure(0, weight=1)

    def build_header(self):
        self.header_wrap = tk.Frame(self.main_frame, bg="#f0f4f8")
        self.header_wrap.grid(row=0, column=0, sticky="ew", padx=40, pady=(30, 0))

        # Responsive header. No fixed height, so extra buttons do not get clipped.
        self.header = ctk.CTkFrame(
            self.header_wrap,
            fg_color="#4da6ff",
            corner_radius=16,
        )
        self.header.pack(fill="x")

        self.inner = tk.Frame(self.header, bg="#4da6ff")
        self.inner.pack(fill="both", expand=True, padx=24, pady=16)

        self.inner.grid_rowconfigure(0, weight=1)
        self.inner.grid_columnconfigure(0, weight=1)
        self.inner.grid_columnconfigure(1, weight=0)

        left = tk.Frame(self.inner, bg="#4da6ff")
        left.grid(row=0, column=0, sticky="nsew")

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
        right.grid(row=0, column=1, sticky="e")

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

        button_row = tk.Frame(right, bg="#4da6ff")
        button_row.pack(anchor="e")

        self.button_left_frame = tk.Frame(button_row, bg="#4da6ff")
        self.button_left_frame.pack(side="left")

        self.button_right_frame = tk.Frame(button_row, bg="#4da6ff")
        self.button_right_frame.pack(side="right")

        self.map_button = ctk.CTkButton(
            self.button_left_frame,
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
        self.map_button.pack(side="left", padx=(0, 8))

        # Inbox button with unread badge.
        self._inbox_container = tk.Frame(self.button_left_frame, bg="#4da6ff")
        self._inbox_container.pack(side="left", padx=(0, 8))

        self.inbox_button = ctk.CTkButton(
            self._inbox_container,
            text="✉  Inbox",
            fg_color="#1e88e5",
            hover_color="#1669c1",
            text_color="white",
            corner_radius=12,
            height=36,
            border_width=1,
            border_color="#90caf9",
            font=("Helvetica", 12),
            command=self._on_inbox_click
        )
        self.inbox_button.pack()

        self._badge_var = tk.StringVar(value="")
        self._badge_label = tk.Label(
            self._inbox_container,
            textvariable=self._badge_var,
            fg="white",
            bg="#e74c3c",
            font=("Helvetica", 8, "bold"),
            padx=4,
            pady=0
        )
        self._badge_label.place_forget()

        self.language_buttons: dict[str, ctk.CTkButton] = {}
        for code, label in [("en", "EN"), ("es", "ES")]:
            btn = ctk.CTkButton(
                self.button_right_frame,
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
            btn.pack(side="left", padx=(0, 4))
            self.language_buttons[code] = btn

        self.logout_button = ctk.CTkButton(
            self.button_right_frame,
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
        self.logout_button.pack(side="left")

    def build_subtitle(self):
        self.subtitle_wrap = tk.Frame(self.main_frame, bg="#f0f4f8")
        self.subtitle_wrap.grid(row=1, column=0, sticky="ew", padx=40, pady=(16, 0))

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
        self.content_area = tk.Frame(self.main_frame, bg="#f0f4f8")
        self.content_area.grid(row=2, column=0, sticky="nsew", padx=40, pady=20)

        # Single full-width content column.
        self.content_area.grid_rowconfigure(0, weight=1)
        self.content_area.grid_columnconfigure(0, weight=1)

        self.main_container = tk.Frame(self.content_area, bg="#f8fbfe")
        self.main_container.grid(row=0, column=0, sticky="nsew")

    def build_sidebar(self):
        self.sidebar = ctk.CTkFrame(
            self.content_area,
            fg_color="white",
            corner_radius=16,
            border_width=1,
            border_color="#e2e8f0",
            width=320
        )
        self.sidebar.grid(row=0, column=1, sticky="nsew")
        self.sidebar.grid_propagate(False)

        title = tk.Label(
            self.sidebar,
            text="Understanding the Data",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 13, "bold")
        )
        title.pack(anchor="w", padx=20, pady=(25, 20))

    def hide_subtitle(self):
        self.subtitle_wrap.grid_remove()

    def clear_main(self):
        for w in self.main_container.winfo_children():
            w.destroy()

    def hide_inbox_button(self):
        """Call this from views that should not show the inbox."""
        if hasattr(self, "_inbox_container") and self._inbox_container.winfo_exists():
            self._inbox_container.pack_forget()

    def update_district_badge(self):
        district = self.controller.get_current_user_district()

        base = self.sub_role_label.cget("text")
        if " · " in base:
            base = base.split(" · ")[0]

        if district:
            self.sub_role_label.config(text=f"{base} · {district}")
        else:
            self.sub_role_label.config(text=base)

    def update_inbox_badge(self):
        try:
            count = self.controller.get_unread_count()
        except Exception:
            count = 0

        if count > 0:
            self._badge_var.set(str(count))
            self._badge_label.place(relx=1.0, rely=0.0, anchor="ne", x=4, y=-4)
        else:
            self._badge_label.place_forget()

    def _on_inbox_click(self):
        from Views.MessageView import MessageView

        self.stop_auto_refresh()
        self.clear_main()

        cols, rows = self.main_container.grid_size()
        for row in range(rows + 1):
            self.main_container.grid_rowconfigure(row, weight=0, minsize=0)
        for col in range(cols + 1):
            self.main_container.grid_columnconfigure(col, weight=0, minsize=0)

        self.main_container.grid_rowconfigure(0, weight=1)
        self.main_container.grid_columnconfigure(0, weight=1)

        panel = MessageView(
            self.main_container,
            controller=self.controller,
            on_close=self._restore_dashboard
        )
        panel.grid(row=0, column=0, sticky="nsew")

        self._badge_label.place_forget()

    def _restore_dashboard(self):
        self.clear_main()
        self._rebuild_after_inbox()

    def _rebuild_after_inbox(self):
        """
        Called after returning from the inbox.
        Subclasses can override this if they need custom rebuilding logic.
        """
        self.on_show()

    def on_show(self):
        if hasattr(self, "welcome_text") and self.welcome_text.winfo_exists():
            self.welcome_text.config(text=self.controller.get_current_user())

        if hasattr(self, "map_button") and self.map_button.winfo_exists():
            self.map_button.configure(
                text=self.controller.t(
                    "common",
                    "crowdedness_map",
                    default="Crowdedness Map"
                )
            )
        if hasattr(self, "inbox_button") and self.inbox_button.winfo_exists():
            self.inbox_button.configure(
                text=self.controller.t("common", "inbox", default="✉  Inbox")
            )
        if hasattr(self, "logout_button") and self.logout_button.winfo_exists():
            self.logout_button.configure(
                text=self.controller.t("common", "logout", default="Logout")
            )

        self.update_language_buttons()
        self.update_inbox_badge()
        self.reload_view()
        self.start_auto_refresh()

    def on_hide(self):
        """Called by NavigationController before switching away."""
        self.stop_auto_refresh()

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

    def auto_refresh(self) -> None:
        self.reload_view()

    def start_auto_refresh(self) -> None:
        interval = self.auto_refresh_interval_ms
        if not interval:
            return

        self.stop_auto_refresh()
        self._auto_refresh_active = True
        self._auto_refresh_job = self.after(interval, self._auto_refresh_tick)

    def stop_auto_refresh(self) -> None:
        self._auto_refresh_active = False
        if not self._auto_refresh_job:
            return

        try:
            self.after_cancel(self._auto_refresh_job)
        except Exception:
            pass
        self._auto_refresh_job = None

    def _auto_refresh_tick(self) -> None:
        self._auto_refresh_job = None
        if not self._auto_refresh_active:
            return

        try:
            if self.winfo_ismapped():
                self.auto_refresh()
        except Exception as e:
            print(f"Auto-refresh failed for {type(self).__name__}: {e}")

        if self._auto_refresh_active and self.auto_refresh_interval_ms:
            self._auto_refresh_job = self.after(
                self.auto_refresh_interval_ms,
                self._auto_refresh_tick,
            )

    def logout(self):
        self.stop_auto_refresh()
        self.controller.model.user_model.current_user = None
        self.controller.nav.route("Login")
