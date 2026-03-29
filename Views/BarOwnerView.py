import tkinter as tk
import customtkinter as ctk
from Views.BaseView import BaseView
from tkinter import messagebox

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

class BarOwnerView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Bar Owner Loaded")

        self.sub_role_label.config(text="Smart Venue Dashboard")
        self.role_label.config(text="Bar Owner")
        self.subtitle_label.config(text="📡 Automatic monitoring from the sensor hub.\nDisplay-only dashboard.")

        self.clear_main()
        self.build_dashboard()

    def build_dashboard(self):
        # Top action row
        actions_frame = tk.Frame(self.main_container, bg="#f0f4f8")
        actions_frame.pack(fill="x", pady=(0, 12))

        self.requests_button = ctk.CTkButton(
            actions_frame,
            text="Requests",
            command=self.open_requests_popup,
            width=120,
            height=36
        )
        self.requests_button.pack(side="right", padx=(8, 0))

        # Top 3 cards grid
        grid = tk.Frame(self.main_container, bg="#f0f4f8")
        grid.pack(fill="x", pady=(0, 16))

        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)
        grid.columnconfigure(2, weight=1)

        self.build_light_card(grid)
        self.build_air_card(grid)
        self.build_crowd_card(grid)
        self.build_info_card()

    # -----------------------
    # Ambient Light Card
    # -----------------------
    def build_light_card(self, parent):
        card = ctk.CTkFrame(
            parent,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0"
        )
        card.grid(row=0, column=0, padx=(0, 8), pady=0, sticky="nsew")

        tk.Label(
            card, text="Ambient Light & Outdoor Lights",
            fg="#2d3748", bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(anchor="w", padx=16, pady=(16, 2))

        tk.Label(
            card, text="LDR sensor decides when facade lights turn on.",
            fg="#a0aec0", bg="white",
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=16, pady=(0, 12))

        # Metric row
        metric = tk.Frame(card, bg="white")
        metric.pack(fill="x", padx=16)

        tk.Label(metric, text="💡", bg="white",
                 font=("Helvetica", 16)).pack(side="left", padx=(0, 6))
        tk.Label(metric, text="Ambient light:",
                 fg="#4a5568", bg="white",
                 font=("Helvetica", 11)).pack(side="left")

        # Placeholder value
        lux_value = 1000
        tk.Label(metric, text=f"{lux_value} lx",
                 fg="#0C447C", bg="#E6F1FB",
                 font=("Helvetica", 11, "bold"),
                 padx=8, pady=3).pack(side="right")

        # Progress bar
        bar_bg = tk.Frame(card, bg="#e2e8f0", height=6)
        bar_bg.pack(fill="x", padx=16, pady=(8, 4))
        bar_bg.pack_propagate(False)
        pct = min(lux_value, 1000) / 1000
        tk.Frame(bar_bg, bg="#378ADD", height=6).place(relwidth=pct, relheight=1)

        # Status
        is_on = lux_value < 30
        status_text = "Lights: ON (low light)" if is_on else "Lights: OFF (daylight)"
        status_color = "#A32D2D" if is_on else "#27500A"
        tk.Label(card, text=status_text,
                 fg=status_color, bg="white",
                 font=("Helvetica", 10, "bold")).pack(anchor="w", padx=16, pady=(0, 8))

        # Divider
        tk.Frame(card, bg="#e2e8f0", height=1).pack(fill="x", padx=16, pady=(0, 8))

        # Info bullets
        for dot_color, text in [
            ("#27500A", "Lights turn ON automatically when lux < 30"),
            ("#378ADD", f"Current reading: {'low light' if is_on else 'bright daylight'}")
        ]:
            row = tk.Frame(card, bg="white")
            row.pack(fill="x", padx=16, pady=(0, 4))
            tk.Canvas(row, width=8, height=8, bg="white",
                      highlightthickness=0).pack(side="left", padx=(0, 6))
            dot = row.winfo_children()[0]
            dot.create_oval(1, 1, 7, 7, fill=dot_color, outline="")
            tk.Label(row, text=text, fg="#718096", bg="white",
                     font=("Helvetica", 10),
                     wraplength=180, justify="left").pack(side="left", pady=(0, 4))

        tk.Frame(card, bg="white", height=8).pack()

    # -----------------------
    # Air Quality Card
    # -----------------------
    def build_air_card(self, parent):
        card = ctk.CTkFrame(
            parent,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0"
        )
        card.grid(row=0, column=1, padx=8, pady=0, sticky="nsew")

        tk.Label(
            card, text="Indoor Air Quality",
            fg="#2d3748", bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(anchor="w", padx=16, pady=(16, 2))

        tk.Label(
            card, text="Live AQI from the interior sensor.",
            fg="#a0aec0", bg="white",
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=16, pady=(0, 12))

        # Metric row
        metric = tk.Frame(card, bg="white")
        metric.pack(fill="x", padx=16)

        tk.Label(metric, text="🌿", bg="white",
                 font=("Helvetica", 16)).pack(side="left", padx=(0, 6))
        tk.Label(metric, text="AQI:",
                 fg="#4a5568", bg="white",
                 font=("Helvetica", 11)).pack(side="left")

        # Placeholder value
        aqi_value = 200

        if aqi_value <= 50:
            badge_fg, badge_bg = "#27500A", "#EAF3DE"
            bar_color = "#639922"
            status_text = "Air quality: Good"
            status_color = "#27500A"
        elif aqi_value <= 100:
            badge_fg, badge_bg = "#633806", "#FAEEDA"
            bar_color = "#EF9F27"
            status_text = "Moderate — monitor closely"
            status_color = "#633806"
        else:
            badge_fg, badge_bg = "#791F1F", "#FCEBEB"
            bar_color = "#E24B4A"
            status_text = "URGENT — Ventilate now!"
            status_color = "#A32D2D"

        tk.Label(metric, text=f"{aqi_value} AQI",
                 fg=badge_fg, bg=badge_bg,
                 font=("Helvetica", 11, "bold"),
                 padx=8, pady=3).pack(side="right")

        # Progress bar
        bar_bg_frame = tk.Frame(card, bg="#e2e8f0", height=6)
        bar_bg_frame.pack(fill="x", padx=16, pady=(8, 4))
        bar_bg_frame.pack_propagate(False)
        pct = min(aqi_value, 200) / 200
        tk.Frame(bar_bg_frame, bg=bar_color, height=6).place(relwidth=pct, relheight=1)

        tk.Label(card, text=status_text,
                 fg=status_color, bg="white",
                 font=("Helvetica", 10, "bold")).pack(anchor="w", padx=16, pady=(0, 8))

        # Divider
        tk.Frame(card, bg="#e2e8f0", height=1).pack(fill="x", padx=16, pady=(0, 8))

        # Legend
        for dot_color, text in [
            ("#639922", "0–50: Good"),
            ("#EF9F27", "51–100: Moderate"),
            ("#E24B4A", "100+: Poor — ventilation needed")
        ]:
            row = tk.Frame(card, bg="white")
            row.pack(fill="x", padx=16, pady=(0, 4))
            tk.Canvas(row, width=8, height=8, bg="white",
                      highlightthickness=0).pack(side="left", padx=(0, 6))
            dot = row.winfo_children()[0]
            dot.create_oval(1, 1, 7, 7, fill=dot_color, outline="")
            tk.Label(row, text=text, fg="#718096", bg="white",
                     font=("Helvetica", 10)).pack(side="left", pady=(0, 4))

        tk.Frame(card, bg="white", height=8).pack()

    # -----------------------
    # Crowd Card
    # -----------------------
    def build_crowd_card(self, parent):
        card = ctk.CTkFrame(
            parent,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0"
        )
        card.grid(row=0, column=2, padx=(8, 0), pady=0, sticky="nsew")

        tk.Label(
            card, text="Outdoor Seating & Crowd",
            fg="#2d3748", bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(anchor="w", padx=16, pady=(16, 2))

        tk.Label(
            card, text="Camera counts terrace occupancy.",
            fg="#a0aec0", bg="white",
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=16, pady=(0, 12))

        # Metric row
        metric = tk.Frame(card, bg="white")
        metric.pack(fill="x", padx=16)

        tk.Label(metric, text="👥", bg="white",
                 font=("Helvetica", 16)).pack(side="left", padx=(0, 6))
        tk.Label(metric, text="Occupancy:",
                 fg="#4a5568", bg="white",
                 font=("Helvetica", 11)).pack(side="left")

        # Placeholder value
        guests = 120
        capacity = 160
        pct = min(guests, capacity) / capacity

        if pct < 0.6:
            badge_fg, badge_bg = "#27500A", "#EAF3DE"
        elif pct < 0.85:
            badge_fg, badge_bg = "#633806", "#FAEEDA"
        else:
            badge_fg, badge_bg = "#791F1F", "#FCEBEB"

        tk.Label(metric, text=f"{guests} guests",
                 fg=badge_fg, bg=badge_bg,
                 font=("Helvetica", 11, "bold"),
                 padx=8, pady=3).pack(side="right")

        # Progress bar
        bar_bg = tk.Frame(card, bg="#e2e8f0", height=6)
        bar_bg.pack(fill="x", padx=16, pady=(8, 4))
        bar_bg.pack_propagate(False)
        tk.Frame(bar_bg, bg="#378ADD", height=6).place(relwidth=pct, relheight=1)

        tk.Label(card, text=f"Capacity: {capacity} guests",
                 fg="#718096", bg="white",
                 font=("Helvetica", 10)).pack(anchor="w", padx=16, pady=(0, 8))

        # Camera feed placeholder
        cam_frame = tk.Frame(card, bg="#f0f4f8", height=80)
        cam_frame.pack(fill="x", padx=16, pady=(4, 16))
        cam_frame.pack_propagate(False)
        tk.Label(cam_frame, text="📷  Camera feed loading...",
                 fg="#a0aec0", bg="#f0f4f8",
                 font=("Helvetica", 11)).place(relx=0.5, rely=0.5, anchor="center")

    # -----------------------
    # How the System Reacts
    # -----------------------
    def build_info_card(self):
        card = ctk.CTkFrame(
            self.main_container,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0"
        )
        card.pack(fill="x", pady=(0, 16))

        tk.Label(
            card, text="How the System Reacts",
            fg="#2d3748", bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(anchor="w", padx=16, pady=(16, 12))

        info_grid = tk.Frame(card, bg="white")
        info_grid.pack(fill="x", padx=16, pady=(0, 16))

        info_grid.columnconfigure(0, weight=1)
        info_grid.columnconfigure(1, weight=1)
        info_grid.columnconfigure(2, weight=1)

        items = [
            "LDR Sensor: Lights turn ON when lux < 30.",
            "Camera: Tracks terrace crowd in real time.",
            "Air Quality Sensor: AQI > 100 requires ventilation.",
        ]

        for i, text in enumerate(items):
            row = tk.Frame(info_grid, bg="white")
            row.grid(row=0, column=i, padx=(0, 12), sticky="w")
            tk.Canvas(row, width=8, height=8, bg="white",
                      highlightthickness=0).pack(side="left", padx=(0, 6))
            dot = row.winfo_children()[0]
            dot.create_oval(1, 1, 7, 7, fill="#378ADD", outline="")
            tk.Label(row, text=text, fg="#718096", bg="white",
                     font=("Helvetica", 10),
                     wraplength=200, justify="left").pack(side="left")

    def open_requests_popup(self):
        popup = tk.Toplevel(self)
        popup.title("Requests")
        popup.geometry("520x460")
        popup.configure(bg="#f0f4f8")
        popup.resizable(False, False)

        tk.Label(
            popup,
            text="Bar Owner Requests",
            font=("Helvetica", 14, "bold"),
            bg="#f0f4f8",
            fg="#2d3748"
        ).pack(anchor="w", padx=20, pady=(20, 8))

        tk.Label(
            popup,
            text="Choose the type of request you want to send to City Council.",
            font=("Helvetica", 10),
            bg="#f0f4f8",
            fg="#4a5568"
        ).pack(anchor="w", padx=20, pady=(0, 12))

        button_row = tk.Frame(popup, bg="#f0f4f8")
        button_row.pack(fill="x", padx=20, pady=(0, 12))

        content_frame = tk.Frame(popup, bg="#f0f4f8")
        content_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        def clear_content():
            for widget in content_frame.winfo_children():
                widget.destroy()

        def show_transfer_form():
            clear_content()

            tk.Label(
                content_frame,
                text="Request Bar Transfer",
                font=("Helvetica", 13, "bold"),
                bg="#f0f4f8",
                fg="#2d3748"
            ).pack(anchor="w", pady=(0, 8))

            tk.Label(
                content_frame,
                text="Enter the email of the customer you want to transfer the bar to.",
                font=("Helvetica", 10),
                bg="#f0f4f8",
                fg="#4a5568",
                wraplength=440,
                justify="left"
            ).pack(anchor="w", pady=(0, 10))

            email_entry = ctk.CTkEntry(
                content_frame,
                width=440,
                placeholder_text="customer@email.com"
            )
            email_entry.pack(pady=(0, 16))

            def submit_transfer():
                new_owner_email = email_entry.get().strip()
                success, message = self.controller.submit_bar_transfer_request(new_owner_email)

                if success:
                    messagebox.showinfo("Success", message)
                    popup.destroy()
                else:
                    messagebox.showerror("Request Error", message)

            ctk.CTkButton(
                content_frame,
                text="Send Transfer Request",
                command=submit_transfer,
                width=180,
                height=36
            ).pack(pady=(0, 10))

        def show_update_form():
            clear_content()

            tk.Label(
                content_frame,
                text="Modify Bar Data",
                font=("Helvetica", 13, "bold"),
                bg="#f0f4f8",
                fg="#2d3748"
            ).pack(anchor="w", pady=(0, 8))

            tk.Label(
                content_frame,
                text="Fill in only the fields you want to change.",
                font=("Helvetica", 10),
                bg="#f0f4f8",
                fg="#4a5568"
            ).pack(anchor="w", pady=(0, 10))

            name_entry = ctk.CTkEntry(
                content_frame,
                width=440,
                placeholder_text="New bar name"
            )
            name_entry.pack(pady=(0, 10))

            address_entry = ctk.CTkEntry(
                content_frame,
                width=440,
                placeholder_text="New bar address"
            )
            address_entry.pack(pady=(0, 10))

            capacity_entry = ctk.CTkEntry(
                content_frame,
                width=440,
                placeholder_text="New capacity"
            )
            capacity_entry.pack(pady=(0, 10))

            reason_entry = ctk.CTkEntry(
                content_frame,
                width=440,
                placeholder_text="Reason for change (optional)"
            )
            reason_entry.pack(pady=(0, 16))

            def submit_update():
                new_name = name_entry.get().strip()
                new_address = address_entry.get().strip()
                new_capacity = capacity_entry.get().strip()
                reason = reason_entry.get().strip()

                success, message = self.controller.submit_update_request(
                    new_name,
                    new_address,
                    new_capacity,
                    reason
                )

                if success:
                    messagebox.showinfo("Success", message)
                    popup.destroy()
                else:
                    messagebox.showerror("Request Error", message)

            ctk.CTkButton(
                content_frame,
                text="Send Update Request",
                command=submit_update,
                width=180,
                height=36
            ).pack(pady=(0, 10))

        ctk.CTkButton(
            button_row,
            text="Transfer Bar",
            command=show_transfer_form,
            width=150,
            height=36
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            button_row,
            text="Modify Bar Data",
            command=show_update_form,
            width=150,
            height=36
        ).pack(side="left")

        show_transfer_form()

