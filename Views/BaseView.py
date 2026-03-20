# Base template for all main dashboards

import tkinter as tk

class BaseView(tk.Frame):
    def __init__(self, parent, controller):

        super().__init__(parent)

        self.controller = controller

        self.build_main_frame()
        self.build_header()
        self.build_subtitle()
        self.build_main_info_area()

    def build_main_frame(self):
        self.main_frame = tk.Frame(self, bg="#ffffff")
        self.main_frame.pack(fill="both", expand=True)
    
    def build_header(self):
        self.header = tk.Frame(self.main_frame, bg="#4da6ff", height=120)
        self.header.pack(fill="x", padx=40, pady=40)

        # Labels in header left area
        self.welcome_text = tk.Label(
            self.header,
            text="Hello Guest",
            fg="white",
            bg="#4da6ff"
        )
        self.welcome_text.pack(anchor="w", padx=30, pady=(10, 0))

        self.sub_role_label = tk.Label(
            self.header,
            text="test",
            fg="white",
            bg="#4da6ff"
            )
        self.sub_role_label.pack(anchor="w", padx=30, pady=(15, 0))

        self.role_label = tk.Label(
            self.header,
            text="test",
            fg="white", 
            bg="#4da6ff"
        )
        self.role_label.pack(anchor="w", padx=30)

        # Map Button
        self.lang_frame = tk.Frame(self.header, bg="#1e293b")
        self.lang_frame.pack(side=tk.RIGHT, padx=(0, 10), pady=10)

        self.en_button = tk.Button(
            self.lang_frame,
            text="EN",
            width=4,
            bg="#10b981",
            fg="white",
            relief="flat",
            cursor="hand2",
            command=lambda: self.set_language("en"),
        )
        self.en_button.pack(side=tk.LEFT, padx=(0, 5))

        self.es_button = tk.Button(
            self.lang_frame,
            text="ES",
            width=4,
            bg="#3b82f6",
            fg="white",
            relief="flat",
            cursor="hand2",
            command=lambda: self.set_language("es"),
        )
        self.es_button.pack(side=tk.LEFT)

        self.map_button = tk.Button(
            self.header,
            text="Crowdedness Map",
            fg="white",
            bg="#1e88e5",
            cursor="hand2",
            relief="flat",
            pady=8,
            padx=15,
            borderwidth=0,
            highlightthickness=0,
            activebackground="#1669c1",
            activeforeground="white",
            command=lambda: self.controller.nav.route("Map")
        )
        self.map_button.pack(anchor="e", padx=30, pady=(0, 10))

    def build_subtitle(self):
        self.subtitle_frame = tk.Frame(
            self.main_frame,
            bg="#ffffff",
            relief="solid",
            borderwidth=1
            )
        self.subtitle_frame.pack(fill="x", padx=40, pady=(0, 30))

        self.subtitle_label = tk.Label(
            self.subtitle_frame,
            text="Label",
            # font=self.subtitle_font,
            fg="#5a6c7d",
            bg="white"
            )
        self.subtitle_label.pack(pady=2, padx=30)

    def build_main_info_area(self):
        self.main_container = tk.Frame(self.main_frame, bg="#f0f4f8")
        self.main_container.pack(fill="both", expand=True, padx=40, pady=(0, 40))
        
    def build_sidebar(self) -> None:
        self.sidebar = tk.Frame(
            self.main_frame,
            bg="white",
            width=320,
            relief="solid",
            borderwidth=1
        )
        self.sidebar.pack(side="right", fill="y")
        
        title = tk.Label(
            self.sidebar,
            text="Understanding the Data",
            fg="#2d3748",
            bg="white"
        )
        title.pack(anchor="w", padx=20, pady=(25, 20))

    def clear_main(self):
        for w in self.main_container.winfo_children():
            w.destroy()
    
    def set_language(self, lang: str):
        self.controller.set_language(lang)
        self._update_language_buttons()

    def _update_language_buttons(self):
        if not hasattr(self, "en_button") or not hasattr(self, "es_button"):
            return

        current = getattr(self.controller, "lang", "en")
        if current == "en":
            self.en_button.config(state="disabled", relief="sunken")
            self.es_button.config(state="normal", relief="raised")
        else:
            self.en_button.config(state="normal", relief="raised")
            self.es_button.config(state="disabled", relief="sunken")

    def reload_view(self):
        """Subclass hook for reloading view-specific text and data."""
        pass

    def on_show(self):
        if hasattr(self, "welcome_text") and self.welcome_text.winfo_exists():
            self.welcome_text.config(text=self.controller.get_current_user())

        # Update shared UI strings when language changes.
        if hasattr(self, "map_button") and self.map_button.winfo_exists():
            self.map_button.config(
                text=self.controller.t("common", "crowdedness_map", "Crowdedness Map")
            )

        if hasattr(self, "subtitle_label") and self.subtitle_label.winfo_exists():
            # Some subclasses may update subtitle themselves; this is a safe no-op.
            self.subtitle_label.config(
                text=self.controller.t("common", "subtitle", self.subtitle_label.cget("text"))
            )

        self._update_language_buttons()

        # View-specific translations/data reload hook
        self.reload_view()
