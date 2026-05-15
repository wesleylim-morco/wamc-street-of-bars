import io
import tkinter as tk
import customtkinter as ctk
from tkinter import messagebox
from Views.BaseView import BaseView
from PIL import Image, ImageTk

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


class PoliceOfficerView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Police Officer Loaded")

        self.sub_role_label.config(text=self._t("sub_role", default="Smart City · Downtown, Old Town"))
        self.role_label.config(text=self._t("role", default="Police Surveillance"))
        self.subtitle_label.config(
            text=self._t("subtitle", default="Camera frame inventory, recent captures, and quick actions for Street of Bars")
        )

        self._scroll_canvas = None
        self._scroll_frame = None
        self._scrollbar = None

        # State
        self._all_cameras = []
        self._filter_var = tk.StringVar(value=self._t("all_bars", default="All Bars"))
        self._camera_list_frame = None
        self._captures_list_frame = None

    def _setup_scroll(self):
        for widget in self.main_container.winfo_children():
            widget.destroy()

        self.main_container.grid_rowconfigure(0, weight=1)
        self.main_container.grid_columnconfigure(0, weight=1)
        self.main_container.grid_columnconfigure(1, weight=0)

        self._scroll_canvas = tk.Canvas(
            self.main_container,
            bg="#f0f4f8",
            highlightthickness=0
        )
        self._scroll_canvas.grid(row=0, column=0, sticky="nsew")

        self._scrollbar = tk.Scrollbar(
            self.main_container,
            orient="vertical",
            cursor="arrow",
            command=self._scroll_canvas.yview
        )
        self._scrollbar.grid(row=0, column=1, sticky="ns")

        self._scroll_canvas.configure(
            yscrollcommand=self._scrollbar.set
        )

        self._scroll_frame = tk.Frame(
            self._scroll_canvas,
            bg="#f0f4f8"
        )

        self._canvas_window = self._scroll_canvas.create_window(
            (0, 0),
            window=self._scroll_frame,
            anchor="nw"
        )

        def on_frame_configure(event):
            self._scroll_canvas.configure(
                scrollregion=self._scroll_canvas.bbox("all")
            )

        def on_canvas_configure(event):
            self._scroll_canvas.itemconfig(
                self._canvas_window,
                width=event.width
            )

        self._scroll_frame.bind("<Configure>", on_frame_configure)
        self._scroll_canvas.bind("<Configure>", on_canvas_configure)

        self._scroll_canvas.bind_all(
            "<MouseWheel>",
            lambda e: self._scroll_canvas.yview_scroll(
                int(-1 * (e.delta / 120)),
                "units"
            )
        )

        self._scroll_canvas.bind_all(
            "<Button-4>",
            lambda e: self._scroll_canvas.yview_scroll(-1, "units")
        )

        self._scroll_canvas.bind_all(
            "<Button-5>",
            lambda e: self._scroll_canvas.yview_scroll(1, "units")
        )

        self.content_frame = self._scroll_frame

    def _t(self, key: str, default: str = "") -> str:
        return self.controller.t("police", key, default=default)

    def _translate_location(self, location: str) -> str:
        if not location:
            return ""
        return self._t(f"location_{location.strip().lower()}", default=location)

    def set_language(self, lang: str) -> None:
        self.sub_role_label.config(text=self._t("sub_role", default="Smart City · Downtown, Old Town"))
        self.role_label.config(text=self._t("role", default="Police Surveillance"))
        self.subtitle_label.config(
            text=self._t("subtitle", default="Camera frame inventory, recent captures, and quick actions for Street of Bars")
        )
        super().set_language(lang)

    def on_show(self):
        super().on_show()
        self.update_district_badge()

        if self._scroll_canvas is None:
            self._setup_scroll()

        for widget in self.content_frame.winfo_children():
            widget.destroy()
        self._all_cameras = self.controller.get_police_all_cameras()
        self.build_dashboard()

    def build_dashboard(self):
        self._build_stats_row()
        self._build_two_panel()

    def _build_stats_row(self):
        stats = self.controller.get_police_stats()

        row = tk.Frame(self.content_frame, bg="#f0f4f8")
        row.pack(fill="x", pady=(0, 14))

        row.columnconfigure(0, weight=1)
        row.columnconfigure(1, weight=1)

        cards = [
            (self._t("active_cameras", default="Active Cameras"), stats.get("active_cameras", 0), "#378ADD"),
            (self._t("recent_captures", default="Recent Captures"), stats.get("recent_captures", 0), "#378ADD"),
        ]

        for i, (label, value, color) in enumerate(cards):
            card = ctk.CTkFrame(
                row,
                fg_color="white",
                corner_radius=12,
                border_width=1,
                border_color="#e2e8f0"
            )

            card.grid(
                row=0,
                column=i,
                padx=(0 if i == 0 else 6, 0),
                sticky="nsew"
            )

            inner = tk.Frame(card, bg="white")
            inner.pack(fill="both", expand=True, padx=16, pady=14)

            tk.Label(
                inner,
                text=label,
                fg="#718096",
                bg="white",
                font=("Helvetica", 11)
            ).pack(anchor="w")

            tk.Label(
                inner,
                text=str(value),
                fg=color,
                bg="white",
                font=("Helvetica", 22, "bold")
            ).pack(anchor="w")

    def _build_two_panel(self):
        panels = tk.Frame(self.content_frame, bg="#f0f4f8")
        panels.pack(fill="both", expand=True)

        panels.rowconfigure(0, weight=1)
        panels.columnconfigure(0, weight=3)
        panels.columnconfigure(1, weight=2)

        left = ctk.CTkFrame(
            panels,
            fg_color="white",
            corner_radius=12,
            border_width=1,
            border_color="#e2e8f0"
        )
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 4))

        self._build_camera_panel(left)

        right = ctk.CTkFrame(
            panels,
            fg_color="white",
            corner_radius=12,
            border_width=1,
            border_color="#e2e8f0"
        )
        right.grid(row=0, column=1, sticky="nsew")

        self._build_captures_panel(right)

    def _build_camera_panel(self, parent):
        # Header
        header = tk.Frame(parent, bg="white")
        header.pack(fill="x", padx=16, pady=(14, 10))

        tk.Label(header, text=self._t("camera_frames", default="Camera Frames"), fg="#2d3748", bg="white",
             font=("Helvetica", 13, "bold")).pack(side="left")

        # Filter row
        filter_row = tk.Frame(parent, bg="white")
        filter_row.pack(fill="x", padx=16, pady=(0, 10))

        tk.Label(filter_row, text=self._t("filter_by_bar", default="Filter by bar"), fg="#4a5568", bg="white",
             font=("Helvetica", 10)).pack(side="left", padx=(0, 8))

        # Build bar options
        # build dropdown values; keep the translated "All Bars" as the first item
        all_label = self._t("all_bars", default="All Bars")
        bar_names = [all_label] + sorted(set(c["bar_name"] for c in self._all_cameras))
        self._filter_var.set(all_label)

        dropdown = ctk.CTkOptionMenu(
            filter_row,
            variable=self._filter_var,
            values=bar_names,
            fg_color="white",
            button_color="#e2e8f0",
            button_hover_color="#cbd5e0",
            text_color="#2d3748",
            dropdown_fg_color="white",
            dropdown_text_color="#2d3748",
            dropdown_hover_color="#f0f4f8",
            corner_radius=8,
            width=180,
            command=self._on_filter_change
        )
        dropdown.pack(side="left")

        view_btn = ctk.CTkButton(
            filter_row,
            text=self._t("view_details", default="View Details"),
            fg_color="#f0f4f8",
            hover_color="#e2e8f0",
            text_color="#4a5568",
            corner_radius=8,
            height=32,
            border_width=1,
            border_color="#e2e8f0",
            font=("Helvetica", 11),
            command=self._on_view_details
        )
        view_btn.pack(side="left", padx=(8, 0))

        tk.Frame(parent, bg="#e2e8f0", height=1).pack(fill="x", padx=16, pady=(0, 6))

        # Scrollable camera list
        self._camera_list_frame = tk.Frame(parent, bg="white")
        self._camera_list_frame.pack(fill="both", expand=True, padx=16, pady=(0, 14))

        self._render_camera_list()

    def _on_filter_change(self, value):
        self._render_camera_list()

    def _render_camera_list(self):
        for w in self._camera_list_frame.winfo_children():
            w.destroy()

        selected = self._filter_var.get()
        all_label = self._t("all_bars", default="All Bars")
        cameras = self._all_cameras if selected == all_label or selected == "All Bars" else [
            c for c in self._all_cameras if c["bar_name"] == selected
        ]

        if not cameras:
            tk.Label(self._camera_list_frame, text=self._t("no_cameras_found", default="No cameras found."),
                     fg="#a0aec0", bg="white", font=("Helvetica", 11)).pack(pady=20)
            return

        for cam in cameras:
            self._build_camera_card(self._camera_list_frame, cam)

    def _build_camera_card(self, parent, cam: dict):
        card = tk.Frame(parent, bg="white")
        card.pack(fill="x", pady=(0, 14))

        feed_bg = "#1a1a2e"
        is_active = cam.get("is_active", False)
        image_blob = cam.get("image_blob")

        feed_frame = tk.Frame(
            card, bg=feed_bg, height=120,
            cursor="hand2" if is_active else "arrow"
        )
        feed_frame.pack(fill="x")
        feed_frame.pack_propagate(False)

        if image_blob:
            try:
                img = Image.open(io.BytesIO(image_blob))
                img.thumbnail((600, 120))
                photo = ImageTk.PhotoImage(img)
                img_lbl = tk.Label(feed_frame, image=photo, bg=feed_bg)
                img_lbl.image = photo
                img_lbl.place(relx=0.5, rely=0.5, anchor="center")
            except Exception as e:
                print(f"Error loading camera image: {e}")
                self._feed_placeholder(feed_frame, cam.get("image_ref", ""))
        else:
            self._feed_placeholder(feed_frame, cam.get("image_ref", ""))

        # "Click to view" hover label — only for active cameras
        if is_active:
            hover_lbl = tk.Label(
                feed_frame,
                text=self._t("click_to_view", default="🎥  Click to view camera feed"),
                fg="white", bg="#378ADD",
                font=("Helvetica", 10),
                padx=10, pady=4
            )

            def on_enter(e):
                hover_lbl.place(relx=0.5, rely=1.0, anchor="s", y=-8)

            def on_leave(e):
                hover_lbl.place_forget()

            def on_click(e, c=cam):
                self.open_camera_modal(c["bar_name"], c.get("image_blob"), c.get("occupancy", "—"))

            feed_frame.bind("<Enter>", on_enter)
            feed_frame.bind("<Leave>", on_leave)
            feed_frame.bind("<Button-1>", on_click)
            for child in feed_frame.winfo_children():
                child.bind("<Enter>", on_enter)
                child.bind("<Leave>", on_leave)
                child.bind("<Button-1>", on_click)

        info_row = tk.Frame(card, bg="white")
        info_row.pack(fill="x", pady=(8, 0))

        left = tk.Frame(info_row, bg="white")
        left.pack(side="left", fill="both", expand=True)

        tk.Label(left, text=f"{cam['bar_name']} • {cam['district_name']}",
                 fg="#2d3748", bg="white",
                 font=("Helvetica", 11, "bold")).pack(anchor="w")

        status_text = f"{self._t('status_prefix', default='Status:')} {self._t('status_live', default='Live')}" if is_active else f"{self._t('status_prefix', default='Status:')} {self._t('status_offline', default='Offline')}"
        status_color = "#48bb78" if is_active else "#e53e3e"
        detail_row = tk.Frame(left, bg="white")
        detail_row.pack(anchor="w")
        tk.Label(detail_row,
                 text=f"Camera {cam['sensor_id']} • {self._translate_location(cam.get('location', ''))} • ",
                 fg="#48bb78", bg="white",
                 font=("Helvetica", 10)).pack(side="left")
        tk.Label(detail_row, text=status_text, fg=status_color, bg="white",
                 font=("Helvetica", 10)).pack(side="left")

        tk.Label(left, text=f"{self._t('latest_frame', default='Latest frame:')} {cam.get('latest_frame', '')}",
             fg="#a0aec0", bg="white", font=("Helvetica", 9)).pack(anchor="w")

        # Take Picture button — greyed out if offline
        take_btn = ctk.CTkButton(
            info_row,
            text=self._t('take_picture', default='Take Picture'),
            fg_color="#378ADD" if is_active else "#a0aec0",
            hover_color="#2b6cb0" if is_active else "#a0aec0",
            text_color="white",
            corner_radius=8,
            height=32,
            font=("Helvetica", 11),
            state="normal" if is_active else "disabled",
            command=lambda c=cam: self._on_take_picture(c)
        )
        take_btn.pack(side="right", padx=(8, 0))

        tk.Frame(card, bg="#e2e8f0", height=1).pack(fill="x", pady=(10, 0))

    def _feed_placeholder(self, parent, image_ref: str):
        label_text = image_ref if image_ref else "No frame available"
        tk.Label(parent, text=label_text, fg="white", bg="#1a1a2e",
                 font=("Helvetica", 11, "bold")).place(relx=0.5, rely=0.5, anchor="center")

    def _on_take_picture(self, cam: dict):
        result = self.controller.police_take_picture(cam["sensor_id"])
        if result.get("ok"):
            messagebox.showinfo("Picture Captured", result["message"])
            # Refresh data
            self._all_cameras = self.controller.get_police_all_cameras()
            self._render_camera_list()
            self._render_captures_list()
        else:
            messagebox.showerror("Error", result["message"])

    def _on_view_details(self):
        selected = self._filter_var.get()
        all_label = self._t("all_bars", default="All Bars")
        if selected == all_label or selected == "All Bars":
            messagebox.showinfo(
                self._t("select_a_bar", default="Select a bar"),
                self._t("select_a_bar_message", default="Please filter by a specific bar first, then click View Details.")
            )
            return
        cameras = [c for c in self._all_cameras if c["bar_name"] == selected]
        if not cameras:
            messagebox.showinfo("No Camera", "No camera found for that bar.")
            return
        self._open_detail_modal(cameras[0])

    def _build_captures_panel(self, parent):
        header = tk.Frame(parent, bg="white")
        header.pack(fill="x", padx=16, pady=(14, 10))

        tk.Label(header, text=self._t("recent_captures_title", default="Recent Captures"), fg="#2d3748", bg="white",
                 font=("Helvetica", 13, "bold")).pack(side="left")

        tk.Frame(parent, bg="#e2e8f0", height=1).pack(fill="x", padx=16, pady=(0, 6))

        self._captures_list_frame = tk.Frame(parent, bg="white")
        self._captures_list_frame.pack(fill="both", expand=True, padx=16, pady=(0, 14))

        self._render_captures_list()

    def _render_captures_list(self):
        if not self._captures_list_frame:
            return
        for w in self._captures_list_frame.winfo_children():
            w.destroy()

        captures = self.controller.get_police_recent_captures()

        if not captures:
            tk.Label(self._captures_list_frame, text=self._t('no_recent_captures', default='No recent captures.'),
                     fg="#a0aec0", bg="white", font=("Helvetica", 11)).pack(pady=20)
            return

        for cap in captures:
            self._build_capture_row(self._captures_list_frame, cap)

    def _build_capture_row(self, parent, cap: dict):
        row = ctk.CTkFrame(parent, fg_color="#f8fafc", corner_radius=10,
                           border_width=1, border_color="#e2e8f0")
        row.pack(fill="x", pady=(0, 8))

        inner = tk.Frame(row, bg="#f8fafc")
        inner.pack(fill="x", padx=12, pady=10)

        # Bar name (bold)
        tk.Label(inner, text=cap["bar_name"], fg="#2d3748", bg="#f8fafc",
             font=("Helvetica", 11, "bold")).pack(anchor="w")

        # District • sensor • location
        meta = f"{cap['district_name']} • Camera {cap['sensor_id']} • {self._translate_location(cap.get('location', ''))}"
        tk.Label(inner, text=meta, fg="#718096", bg="#f8fafc",
                 font=("Helvetica", 9)).pack(anchor="w")

        # image_ref filename
        tk.Label(inner, text=cap.get("image_ref", ""), fg="#4a5568", bg="#f8fafc",
                 font=("Helvetica", 10)).pack(anchor="w", pady=(2, 0))

        # Timestamp
        tk.Label(inner, text=f"{self._t('captured', default='Captured:')} {cap.get('timestamp', '')}", fg="#a0aec0", bg="#f8fafc",
             font=("Helvetica", 9)).pack(anchor="w")

        # Preview button
        preview_btn = ctk.CTkButton(
            inner,
            text=self._t('preview', default='Preview'),
            fg_color="#378ADD",
            hover_color="#2b6cb0",
            text_color="white",
            corner_radius=8,
            height=28,
            font=("Helvetica", 10),
            command=lambda c=cap: self.open_camera_modal(
                c["bar_name"], c.get("image_blob"), "—"
            )
        )
        preview_btn.pack(anchor="e", pady=(6, 0))

    def _open_detail_modal(self, cam: dict):
        modal = tk.Toplevel(self)
        modal.title(f"{cam['bar_name']} — Camera Details")
        modal.geometry("480x340")
        modal.resizable(False, False)
        modal.configure(bg="white")
        modal.grab_set()

        header = tk.Frame(modal, bg="white")
        header.pack(fill="x", padx=20, pady=(16, 0))

        tk.Label(header, text=f"{cam['bar_name']} — {self._t('camera_details', default='Camera Details')}",
             fg="#2d3748", bg="white",
             font=("Helvetica", 13, "bold")).pack(side="left")
        tk.Button(header, text="✕", fg="#718096", bg="white",
              font=("Helvetica", 12), bd=0, cursor="hand2",
              command=modal.destroy).pack(side="right")

        tk.Frame(modal, bg="#e2e8f0", height=1).pack(fill="x", padx=20, pady=(12, 12))

        info = tk.Frame(modal, bg="white")
        info.pack(fill="x", padx=20)

        fields = [
            ("Bar", cam["bar_name"]),
            ("District", cam["district_name"]),
            ("Camera ID", cam["sensor_id"]),
            ("Location", cam.get("location", "")),
            ("Status", "Live ✓" if cam.get("is_active") else "Offline ✗"),
            ("Latest Frame", cam.get("latest_frame", "No frames yet")),
            ("Last Image Ref", cam.get("image_ref", "—")),
        ]

        for label, value in fields:
            field_row = tk.Frame(info, bg="white")
            field_row.pack(fill="x", pady=3)
            # label is in English keys for fields; map to translation keys where possible
            translated_label = self._t(f'field_{label.lower().replace(" ", "_")}', default=f"{label}:")
            tk.Label(field_row, text=f"{translated_label}:", fg="#718096", bg="white",
                     font=("Helvetica", 10), width=14, anchor="w").pack(side="left")
            status_color = "#48bb78" if (label == "Status" and cam.get("is_active")) else "#2d3748"
            tk.Label(field_row, text=value, fg=status_color, bg="white",
                     font=("Helvetica", 10, "bold")).pack(side="left")

        tk.Frame(modal, bg="#e2e8f0", height=1).pack(fill="x", padx=20, pady=(14, 12))

        footer = tk.Frame(modal, bg="white")
        footer.pack(fill="x", padx=20, pady=(0, 16))

        ctk.CTkButton(
            footer,
            text="Take Picture Now",
            fg_color="#378ADD",
            hover_color="#2b6cb0",
            text_color="white",
            corner_radius=8,
            height=36,
            font=("Helvetica", 12),
            command=lambda: [modal.destroy(), self._on_take_picture(cam)]
        ).pack(side="right")

        ctk.CTkButton(
            footer,
            text="Preview Latest",
            fg_color="#f0f4f8",
            hover_color="#e2e8f0",
            text_color="#4a5568",
            corner_radius=8,
            height=36,
            border_width=1,
            border_color="#e2e8f0",
            font=("Helvetica", 12),
            command=lambda: self.open_camera_modal(
                cam["bar_name"], cam.get("image_blob"), "—"
            )
        ).pack(side="right", padx=(0, 8))

    def open_camera_modal(self, bar_name: str, image_blob, occupancy: str):
        modal = tk.Toplevel(self)
        modal.title(f"{bar_name} — Camera Feed")
        modal.geometry("520x400")
        modal.resizable(False, False)
        modal.configure(bg="white")
        modal.grab_set()

        header = tk.Frame(modal, bg="white")
        header.pack(fill="x", padx=20, pady=(16, 0))
        tk.Label(header, text=f"{bar_name} — {self._t('camera_feed', default='Camera Feed')}",
             fg="#2d3748", bg="white",
             font=("Helvetica", 13, "bold")).pack(side="left")
        tk.Button(header, text="✕", fg="#718096", bg="white",
              font=("Helvetica", 12), bd=0, cursor="hand2",
              command=modal.destroy).pack(side="right")

        tk.Label(modal, text=self._t('camera_feed_preview', default='Camera feed preview'), fg="#a0aec0", bg="white",
             font=("Helvetica", 10)).pack(anchor="w", padx=20, pady=(2, 12))

        img_frame = tk.Frame(modal, bg="#1a1a2e", width=480, height=240)
        img_frame.pack(padx=20)
        img_frame.pack_propagate(False)

        if image_blob:
            try:
                img = Image.open(io.BytesIO(image_blob))
                img.thumbnail((480, 240))
                photo = ImageTk.PhotoImage(img)
                lbl = tk.Label(img_frame, image=photo, bg="#1a1a2e")
                lbl.image = photo
                lbl.place(relx=0.5, rely=0.5, anchor="center")
            except Exception as e:
                print(f"Error loading image blob: {e}")
                tk.Label(img_frame, text="⚠️  Could not load image",
                         fg="#a0aec0", bg="#1a1a2e",
                         font=("Helvetica", 11)).place(relx=0.5, rely=0.5, anchor="center")
        else:
            tk.Label(img_frame, text="📷  No image available",
                     fg="#a0aec0", bg="#1a1a2e",
                     font=("Helvetica", 11)).place(relx=0.5, rely=0.5, anchor="center")

        footer = tk.Frame(modal, bg="white")
        footer.pack(fill="x", padx=20, pady=(12, 16))

        dot = tk.Canvas(footer, width=8, height=8, bg="white", highlightthickness=0)
        dot.pack(side="left", padx=(0, 6))
        dot.create_oval(1, 1, 7, 7, fill="#48bb78", outline="")
        tk.Label(footer, text=self._t('feed_active', default='Feed active'), fg="#718096", bg="white",
             font=("Helvetica", 10)).pack(side="left")

        if occupancy and occupancy != "—":
            occ_colors = {
                "empty": ("#27500A", "#EAF3DE"),
                "quiet": ("#27500A", "#EAF3DE"),
                "moderate": ("#633806", "#FAEEDA"),
                "busy": ("#791F1F", "#FCEBEB"),
                "packed": ("#791F1F", "#FCEBEB"),
            }
            occ_fg, occ_bg = occ_colors.get(occupancy, ("#718096", "#f0f4f8"))
            tk.Label(footer, text=self._t(f'level_{occupancy}', default=occupancy.title()),
                     fg=occ_fg, bg=occ_bg,
                     font=("Helvetica", 11, "bold"),
                     padx=8, pady=3).pack(side="right")