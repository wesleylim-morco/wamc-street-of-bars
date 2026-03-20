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
    
    def on_show(self):
        if hasattr(self, "welcome_text") and self.welcome_text.winfo_exists():
            self.welcome_text.config(text=self.controller.get_current_user())
