import tkinter as tk
import customtkinter as ctk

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

        # ── left side: welcome, sub-role, role title, district badge ──────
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

        # District badge — created here but NOT packed by default.
        # Non-customer views call update_district_badge() in on_show()
        # which fills in the text and packs it.  CustomerView never calls
        # it, so the badge never appears there.
        self.district_badge = tk.Label(
            left,
            text="",
            fg="#1e3a5f",
            bg="#90caf9",
            font=("Helvetica", 10, "bold"),
            padx=8,
            pady=2,
        )
        # Not packed yet — update_district_badge() handles that.

        # ── right side: map button (child views may add more here) ────────
        right = tk.Frame(self.inner, bg="#4da6ff")
        right.pack(side="right", anchor="center")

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
        self.map_button.pack(anchor="e")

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
        """Hides the entire subtitle bar."""
        self.subtitle_wrap.pack_forget()

    def update_district_badge(self):
        """
        Fetches the logged-in user's district from the controller and displays
        it as a small pill label below the role title in the header.

        Call this from on_show() in any view that is district-specific
        (BarOwner, CityCouncil, Police).  CustomerView should NOT call it.

        If the user has no district (e.g. not yet linked in the DB), the
        badge is hidden cleanly.
        """
        district = self.controller.get_current_user_district()

        if district:
            self.district_badge.config(text=f"📍 {district}")
            # pack_forget first so repeated calls don't stack duplicates
            self.district_badge.pack_forget()
            self.district_badge.pack(anchor="w", pady=(4, 0))
        else:
            self.district_badge.pack_forget()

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