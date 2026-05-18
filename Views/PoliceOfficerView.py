import io
import tkinter as tk
import customtkinter as ctk
from tkinter import messagebox
from Views.BaseView import BaseView
from PIL import Image, ImageTk
import requests
import cv2
import numpy as np
import threading

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


class PoliceOfficerView(BaseView):
    auto_refresh_interval_ms = 30_000

    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Police Officer Loaded")

        self.sub_role_label.config(text="Smart City")
        self.role_label.config(text="Police Surveillance")
        self.subtitle_label.config(
            text="Camera frame inventory, recent captures, and quick actions for Street of Bars"
        )

        self._scroll_canvas = None
        self._scroll_frame = None
        self._scrollbar = None

        # State
        self._all_cameras = []
        self._filter_var = tk.StringVar(value="All Bars")
        self._camera_list_frame = None
        self._captures_list_frame = None
        self.camera_running = False
        self.camera_thread = None
        self.camera_latest_frame = None
        self._new_officer_vars = {}

    

    def _t(self, key: str, default: str = "") -> str:
        try:
            return self.controller.t("police", key, default=default)
        except Exception:
            return default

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

        # NOTE: bind_all is intentionally NOT used here.
        # Scroll is bound/unbound via on_show/on_hide to avoid
        # firing on destroyed canvases when navigating between views.
        self.content_frame = self._scroll_frame

    def _bind_scroll(self):
        self._scroll_canvas.bind_all(
            "<MouseWheel>",
            self._safe_scroll
        )
        self._scroll_canvas.bind_all(
            "<Button-4>",
            lambda e: self._safe_scroll_direction(-1)
        )
        self._scroll_canvas.bind_all(
            "<Button-5>",
            lambda e: self._safe_scroll_direction(1)
        )

    def _unbind_scroll(self):
        try:
            if self._scroll_canvas and self._scroll_canvas.winfo_exists():
                self._scroll_canvas.unbind_all("<MouseWheel>")
                self._scroll_canvas.unbind_all("<Button-4>")
                self._scroll_canvas.unbind_all("<Button-5>")
        except Exception:
            pass

    def _safe_scroll(self, e):
        try:
            if self._scroll_canvas and self._scroll_canvas.winfo_exists():
                self._scroll_canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")
        except Exception:
            pass

    def _safe_scroll_direction(self, direction: int):
        try:
            if self._scroll_canvas and self._scroll_canvas.winfo_exists():
                self._scroll_canvas.yview_scroll(direction, "units")
        except Exception:
            pass

    def on_show(self):
        super().on_show()
        self.update_district_badge()

        # Always rebuild the scroll area fresh on every show
        self._scroll_canvas = None
        self._scroll_frame = None
        self._setup_scroll()

        for widget in self.content_frame.winfo_children():
            widget.destroy()

        self._all_cameras = self.controller.get_police_all_cameras()
        self.build_dashboard()
        self._bind_scroll()

    def on_hide(self):
        super().on_hide()
        self._unbind_scroll()

    def auto_refresh(self) -> None:
        if self._scroll_canvas is None:
            return
        for widget in self.content_frame.winfo_children():
            widget.destroy()
        self._all_cameras = self.controller.get_police_all_cameras()
        self.build_dashboard()
        self.update_district_badge()

    def build_dashboard(self):
        self._build_stats_row()
        self._build_two_panel()

    def _build_stats_row(self):
        stats = self.controller.get_police_stats()

        row = tk.Frame(self.content_frame, bg="#f0f4f8")
        row.pack(fill="x", pady=(0, 14))

        row.columnconfigure(0, weight=1)
        row.columnconfigure(1, weight=1)
        row.columnconfigure(2, weight=0)

        cards = [
            ("Active Cameras", stats.get("active_cameras", 0), "#378ADD"),
            ("Recent Captures", stats.get("recent_captures", 0), "#378ADD"),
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

        action_card = ctk.CTkFrame(
            row,
            fg_color="white",
            corner_radius=12,
            border_width=1,
            border_color="#e2e8f0",
        )
        action_card.grid(row=0, column=2, padx=(6, 0), sticky="nsew")

        action_inner = tk.Frame(action_card, bg="white")
        action_inner.pack(fill="both", expand=True, padx=16, pady=14)

        tk.Label(
            action_inner,
            text="Officer Accounts",
            fg="#718096",
            bg="white",
            font=("Helvetica", 11),
        ).pack(anchor="w")

        ctk.CTkButton(
            action_inner,
            text="Create Officer",
            fg_color="#378ADD",
            hover_color="#2b6cb0",
            text_color="white",
            corner_radius=8,
            height=32,
            font=("Helvetica", 11),
            command=self.open_create_officer_modal,
        ).pack(anchor="w", pady=(8, 0))

        ctk.CTkButton(
            action_inner,
            text="Request in Other District",
            fg_color="#f0f4f8",
            hover_color="#e2e8f0",
            text_color="#4a5568",
            corner_radius=8,
            height=32,
            border_width=1,
            border_color="#e2e8f0",
            font=("Helvetica", 11),
            command=self.open_request_officer_modal,
        ).pack(anchor="w", pady=(6, 0))

        ctk.CTkButton(
            action_inner,
            text="Review Officer Requests",
            fg_color="#f0f4f8",
            hover_color="#e2e8f0",
            text_color="#4a5568",
            corner_radius=8,
            height=32,
            border_width=1,
            border_color="#e2e8f0",
            font=("Helvetica", 11),
            command=self.open_officer_requests_modal,
        ).pack(anchor="w", pady=(6, 0))

    def open_create_officer_modal(self):
        district = self.controller.get_current_user_district() or "your district"

        modal = tk.Toplevel(self)
        modal.title("Create Officer Account")
        modal.geometry("440x430")
        modal.resizable(False, False)
        modal.configure(bg="white")
        modal.grab_set()

        header = tk.Frame(modal, bg="white")
        header.pack(fill="x", padx=20, pady=(18, 0))

        tk.Label(
            header,
            text="Create Officer Account",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 15, "bold"),
        ).pack(side="left")

        tk.Button(
            header,
            text="X",
            fg="#718096",
            bg="white",
            font=("Helvetica", 12),
            bd=0,
            cursor="hand2",
            command=modal.destroy,
        ).pack(side="right")

        tk.Label(
            modal,
            text=f"The new officer will be assigned to {district}.",
            fg="#718096",
            bg="white",
            font=("Helvetica", 10),
        ).pack(anchor="w", padx=20, pady=(4, 16))

        form = tk.Frame(modal, bg="white")
        form.pack(fill="x", padx=20)

        fields = [
            ("Name", "username", ""),
            ("Email", "email", ""),
            ("Password", "password", "*"),
            ("Confirm Password", "confirm", "*"),
        ]

        self._new_officer_vars = {}
        for label, key, show in fields:
            tk.Label(
                form,
                text=label,
                fg="#4a5568",
                bg="white",
                font=("Helvetica", 11, "bold"),
            ).pack(anchor="w", pady=(0, 4))

            var = tk.StringVar()
            self._new_officer_vars[key] = var
            entry = ctk.CTkEntry(
                form,
                textvariable=var,
                show=show,
                fg_color="white",
                border_color="#e2e8f0",
                text_color="#2d3748",
                height=38,
            )
            entry.pack(fill="x", pady=(0, 10))

        self._new_officer_status = tk.Label(
            modal,
            text="",
            fg="#718096",
            bg="white",
            font=("Helvetica", 10),
            wraplength=380,
            justify="left",
        )
        self._new_officer_status.pack(anchor="w", padx=20, pady=(0, 10))

        footer = tk.Frame(modal, bg="white")
        footer.pack(fill="x", padx=20, pady=(0, 18))

        ctk.CTkButton(
            footer,
            text="Cancel",
            fg_color="#f0f4f8",
            hover_color="#e2e8f0",
            text_color="#4a5568",
            corner_radius=8,
            height=36,
            border_width=1,
            border_color="#e2e8f0",
            font=("Helvetica", 11),
            command=modal.destroy,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            footer,
            text="Create Account",
            fg_color="#378ADD",
            hover_color="#2b6cb0",
            text_color="white",
            corner_radius=8,
            height=36,
            font=("Helvetica", 11),
            command=lambda: self._submit_new_officer(modal),
        ).pack(side="right")

    def _submit_new_officer(self, modal):
        result = self.controller.create_police_account(
            self._new_officer_vars["username"].get(),
            self._new_officer_vars["email"].get(),
            self._new_officer_vars["password"].get(),
            self._new_officer_vars["confirm"].get(),
        )

        if result.get("ok"):
            messagebox.showinfo("Officer Created", result.get("message", "Officer account created."))
            modal.destroy()
            return

        self._new_officer_status.config(
            text=result.get("error", "Could not create officer account."),
            fg="#e53e3e",
        )

    def open_request_officer_modal(self):
        districts = self.controller.get_police_all_districts()
        if not districts:
            messagebox.showwarning("No Districts", "No districts found.")
            return

        modal = tk.Toplevel(self)
        modal.title("Request Officer Account — Other District")
        modal.geometry("460x510")
        modal.resizable(False, False)
        modal.configure(bg="white")
        modal.grab_set()

        header = tk.Frame(modal, bg="white")
        header.pack(fill="x", padx=20, pady=(18, 0))
        tk.Label(
            header,
            text="Request Officer in Other District",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 15, "bold"),
        ).pack(side="left")
        tk.Button(
            header,
            text="X",
            fg="#718096",
            bg="white",
            font=("Helvetica", 12),
            bd=0,
            cursor="hand2",
            command=modal.destroy,
        ).pack(side="right")

        tk.Label(
            modal,
            text="The request will be reviewed by officers in the selected district.",
            fg="#718096",
            bg="white",
            font=("Helvetica", 10),
            wraplength=400,
            justify="left",
        ).pack(anchor="w", padx=20, pady=(6, 14))

        form = tk.Frame(modal, bg="white")
        form.pack(fill="x", padx=20)

        tk.Label(form, text="Target District", fg="#4a5568", bg="white",
                 font=("Helvetica", 11, "bold")).pack(anchor="w", pady=(0, 4))

        district_names = [d["name"] for d in districts]
        district_by_name = {d["name"]: d["district_id"] for d in districts}
        self._req_district_var = tk.StringVar(value=district_names[0])
        ctk.CTkOptionMenu(
            form,
            variable=self._req_district_var,
            values=district_names,
            fg_color="white",
            button_color="#e2e8f0",
            button_hover_color="#cbd5e0",
            text_color="#2d3748",
            dropdown_fg_color="white",
            dropdown_text_color="#2d3748",
            dropdown_hover_color="#f0f4f8",
            corner_radius=8,
        ).pack(fill="x", pady=(0, 12))

        fields = [
            ("Name", "username", ""),
            ("Email", "email", ""),
            ("Password", "password", "*"),
            ("Confirm Password", "confirm", "*"),
        ]

        self._req_officer_vars = {}
        for label, key, show in fields:
            tk.Label(form, text=label, fg="#4a5568", bg="white",
                     font=("Helvetica", 11, "bold")).pack(anchor="w", pady=(0, 4))
            var = tk.StringVar()
            self._req_officer_vars[key] = var
            ctk.CTkEntry(
                form,
                textvariable=var,
                show=show,
                fg_color="white",
                border_color="#e2e8f0",
                text_color="#2d3748",
                height=38,
            ).pack(fill="x", pady=(0, 10))

        self._req_officer_status = tk.Label(
            modal, text="", fg="#718096", bg="white",
            font=("Helvetica", 10), wraplength=400, justify="left",
        )
        self._req_officer_status.pack(anchor="w", padx=20, pady=(0, 8))

        footer = tk.Frame(modal, bg="white")
        footer.pack(fill="x", padx=20, pady=(0, 18))

        ctk.CTkButton(
            footer,
            text="Cancel",
            fg_color="#f0f4f8",
            hover_color="#e2e8f0",
            text_color="#4a5568",
            corner_radius=8,
            height=36,
            border_width=1,
            border_color="#e2e8f0",
            font=("Helvetica", 11),
            command=modal.destroy,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            footer,
            text="Send Request",
            fg_color="#378ADD",
            hover_color="#2b6cb0",
            text_color="white",
            corner_radius=8,
            height=36,
            font=("Helvetica", 11),
            command=lambda: self._submit_officer_request(modal, district_by_name),
        ).pack(side="right")

    def _submit_officer_request(self, modal, district_by_name: dict):
        district_name = self._req_district_var.get()
        district_id = district_by_name.get(district_name)
        if not district_id:
            self._req_officer_status.config(text="Please select a district.", fg="#e53e3e")
            return

        result = self.controller.request_police_account_other_district(
            target_district_id=district_id,
            username=self._req_officer_vars["username"].get(),
            email=self._req_officer_vars["email"].get(),
            password=self._req_officer_vars["password"].get(),
            confirm=self._req_officer_vars["confirm"].get(),
        )

        if result.get("ok"):
            messagebox.showinfo("Request Sent", result.get("message", "Request submitted."))
            modal.destroy()
            return

        self._req_officer_status.config(
            text=result.get("error", "Could not submit request."),
            fg="#e53e3e",
        )

    def open_officer_requests_modal(self):
        requests = self.controller.get_pending_officer_account_requests()

        modal = tk.Toplevel(self)
        modal.title("Pending Officer Account Requests")
        modal.geometry("520x500")
        modal.resizable(False, True)
        modal.configure(bg="white")
        modal.grab_set()

        header = tk.Frame(modal, bg="white")
        header.pack(fill="x", padx=20, pady=(18, 0))
        tk.Label(
            header,
            text="Pending Officer Requests",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 15, "bold"),
        ).pack(side="left")
        tk.Button(
            header,
            text="X",
            fg="#718096",
            bg="white",
            font=("Helvetica", 12),
            bd=0,
            cursor="hand2",
            command=modal.destroy,
        ).pack(side="right")

        tk.Label(
            modal,
            text="Review requests from other districts to create officer accounts in your district.",
            fg="#718096",
            bg="white",
            font=("Helvetica", 10),
            wraplength=460,
            justify="left",
        ).pack(anchor="w", padx=20, pady=(6, 12))

        tk.Frame(modal, bg="#e2e8f0", height=1).pack(fill="x", padx=20, pady=(0, 10))

        canvas = tk.Canvas(modal, bg="white", highlightthickness=0)
        scrollbar = tk.Scrollbar(modal, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y", padx=(0, 4))
        canvas.pack(side="left", fill="both", expand=True, padx=(20, 0))

        list_frame = tk.Frame(canvas, bg="white")
        list_window = canvas.create_window((0, 0), window=list_frame, anchor="nw")

        def on_frame_configure(e):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def on_canvas_configure(e):
            canvas.itemconfig(list_window, width=e.width)

        list_frame.bind("<Configure>", on_frame_configure)
        canvas.bind("<Configure>", on_canvas_configure)

        def refresh():
            for w in list_frame.winfo_children():
                w.destroy()
            fresh = self.controller.get_pending_officer_account_requests()
            if not fresh:
                tk.Label(list_frame, text="No pending requests.", fg="#a0aec0",
                         bg="white", font=("Helvetica", 11)).pack(pady=20)
                return
            for req in fresh:
                self._build_officer_request_card(list_frame, req, refresh)

        refresh()

    def _build_officer_request_card(self, parent, req: dict, refresh_fn):
        card = tk.Frame(parent, bg="white", bd=0,
                        highlightbackground="#e2e8f0", highlightthickness=1)
        card.pack(fill="x", pady=(0, 10))

        inner = tk.Frame(card, bg="white")
        inner.pack(fill="x", padx=14, pady=12)

        tk.Label(inner, text=req["new_username"], fg="#2d3748", bg="white",
                 font=("Helvetica", 12, "bold")).pack(anchor="w")
        tk.Label(inner, text=req["new_email"], fg="#4a5568", bg="white",
                 font=("Helvetica", 10)).pack(anchor="w")
        tk.Label(
            inner,
            text=f"District: {req['district_name']}  •  Requested by: {req['requester_name']} ({req['requester_email']})",
            fg="#718096",
            bg="white",
            font=("Helvetica", 9),
        ).pack(anchor="w", pady=(2, 0))

        ts = req.get("requested_at")
        if ts:
            tk.Label(inner, text=f"Submitted: {ts}", fg="#a0aec0",
                     bg="white", font=("Helvetica", 9)).pack(anchor="w")

        btn_row = tk.Frame(inner, bg="white")
        btn_row.pack(anchor="e", pady=(8, 0))

        def approve(rid=req["request_id"]):
            result = self.controller.approve_officer_account_request(rid)
            if result.get("ok"):
                messagebox.showinfo("Approved", result.get("message", "Officer account created."))
                refresh_fn()
            else:
                messagebox.showerror("Error", result.get("error", "Could not approve."))

        def reject(rid=req["request_id"]):
            result = self.controller.reject_officer_account_request(rid)
            if result.get("ok"):
                messagebox.showinfo("Rejected", result.get("message", "Request rejected."))
                refresh_fn()
            else:
                messagebox.showerror("Error", result.get("error", "Could not reject."))

        ctk.CTkButton(
            btn_row,
            text="Approve",
            fg_color="#38a169",
            hover_color="#2f855a",
            text_color="white",
            corner_radius=8,
            height=30,
            width=90,
            font=("Helvetica", 11),
            command=approve,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            btn_row,
            text="Reject",
            fg_color="#e53e3e",
            hover_color="#c53030",
            text_color="white",
            corner_radius=8,
            height=30,
            width=90,
            font=("Helvetica", 11),
            command=reject,
        ).pack(side="left")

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
        header = tk.Frame(parent, bg="white")
        header.pack(fill="x", padx=16, pady=(14, 10))

        tk.Label(header, text=self._t("camera_frames", default="Camera Frames"), fg="#2d3748", bg="white",
                 font=("Helvetica", 13, "bold")).pack(side="left")

        filter_row = tk.Frame(parent, bg="white")
        filter_row.pack(fill="x", padx=16, pady=(0, 10))

        tk.Label(filter_row, text="Filter by bar", fg="#4a5568", bg="white",
                 font=("Helvetica", 10)).pack(side="left", padx=(0, 8))

        bar_names = ["All Bars"] + sorted(set(c["bar_name"] for c in self._all_cameras))
        self._filter_var.set("All Bars")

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

        self._camera_list_frame = tk.Frame(parent, bg="white")
        self._camera_list_frame.pack(fill="both", expand=True, padx=16, pady=(0, 14))

        self._render_camera_list()

    def _on_filter_change(self, value):
        self._render_camera_list()

    def _render_camera_list(self):
        for w in self._camera_list_frame.winfo_children():
            w.destroy()

        selected = self._filter_var.get()
        cameras = self._all_cameras if selected == "All Bars" else [
            c for c in self._all_cameras if c["bar_name"] == selected
        ]

        if not cameras:
            tk.Label(self._camera_list_frame, text="No cameras found.",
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
        stream_url = cam.get("stream_url", "")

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
                placeholder = "Live stream available" if stream_url else cam.get("image_ref", "")
                self._feed_placeholder(feed_frame, placeholder)
        else:
            placeholder = "Live stream available" if stream_url else cam.get("image_ref", "")
            self._feed_placeholder(feed_frame, placeholder)

        if is_active:
            hover_lbl = tk.Label(
                feed_frame,
                text="🎥  Click to view camera feed",
                fg="white", bg="#378ADD",
                font=("Helvetica", 10),
                padx=10, pady=4
            )

            def on_enter(e):
                hover_lbl.place(relx=0.5, rely=1.0, anchor="s", y=-8)

            def on_leave(e):
                hover_lbl.place_forget()

            def on_click(e, c=cam):
                self.open_camera_modal(
                    c["bar_name"],
                    c.get("image_blob"),
                    c.get("occupancy", "—"),
                    c.get("bar_id"),
                    c.get("sensor_id"),
                    c.get("stream_url", ""),
                )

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

        status_text = "Status: Live" if is_active else "Status: Offline"
        status_color = "#48bb78" if is_active else "#e53e3e"
        detail_row = tk.Frame(left, bg="white")
        detail_row.pack(anchor="w")
        tk.Label(detail_row,
                 text=f"Camera {cam['sensor_id']} • {cam.get('location', '')} • ",
                 fg="#48bb78", bg="white",
                 font=("Helvetica", 10)).pack(side="left")
        tk.Label(detail_row, text=status_text, fg=status_color, bg="white",
                 font=("Helvetica", 10)).pack(side="left")

        tk.Label(left, text=f"Latest frame: {cam.get('latest_frame', '')}",
                 fg="#a0aec0", bg="white", font=("Helvetica", 9)).pack(anchor="w")

        take_btn = ctk.CTkButton(
            info_row,
            text=self._t("take_picture", default="Take Picture"),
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
            self._all_cameras = self.controller.get_police_all_cameras()
            self._render_camera_list()
            self._render_captures_list()
        else:
            messagebox.showerror("Error", result["message"])

    def _on_view_details(self):
        selected = self._filter_var.get()
        if selected == "All Bars":
            messagebox.showinfo(
                "Select a bar",
                "Please filter by a specific bar first, then click View Details."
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
            tk.Label(self._captures_list_frame, text="No recent captures.",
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

        tk.Label(inner, text=cap["bar_name"], fg="#2d3748", bg="#f8fafc",
                 font=("Helvetica", 11, "bold")).pack(anchor="w")

        meta = f"{cap['district_name']} • Camera {cap['sensor_id']} • {cap.get('location', '')}"
        tk.Label(inner, text=meta, fg="#718096", bg="#f8fafc",
                 font=("Helvetica", 9)).pack(anchor="w")

        tk.Label(inner, text=cap.get("image_ref", ""), fg="#4a5568", bg="#f8fafc",
                 font=("Helvetica", 10)).pack(anchor="w", pady=(2, 0))

        tk.Label(inner, text=f"Captured: {cap.get('timestamp', '')}", fg="#a0aec0", bg="#f8fafc",
                 font=("Helvetica", 9)).pack(anchor="w")

        preview_btn = ctk.CTkButton(
            inner,
            text=self._t("preview", default="Preview"),
            fg_color="#378ADD",
            hover_color="#2b6cb0",
            text_color="white",
            corner_radius=8,
            height=28,
            font=("Helvetica", 10),
            command=lambda c=cap: self.open_camera_modal(
                c["bar_name"],
                c.get("image_blob"),
                "—",
                None,
                c.get("sensor_id"),
                c.get("stream_url", ""),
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

        tk.Label(header, text=f"{cam['bar_name']} — Camera Details",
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
            ("Stream URL", cam.get("stream_url") or "Not configured"),
            ("Latest Frame", cam.get("latest_frame", "No frames yet")),
            ("Last Image Ref", cam.get("image_ref", "—")),
        ]

        for label, value in fields:
            field_row = tk.Frame(info, bg="white")
            field_row.pack(fill="x", pady=3)
            tk.Label(field_row, text=f"{label}:", fg="#718096", bg="white",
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
                cam["bar_name"],
                cam.get("image_blob"),
                "—",
                cam.get("bar_id"),
                cam.get("sensor_id"),
                cam.get("stream_url", ""),
            )
        ).pack(side="right", padx=(0, 8))

    def open_camera_modal(self, bar_name: str, image_blob, occupancy: str,
                          bar_id=None, sensor_id=None, camera_stream_url: str = ""):
        modal = tk.Toplevel(self)
        modal.title(f"{bar_name} — Camera Feed")
        modal.geometry("620x500")
        modal.resizable(False, False)
        modal.configure(bg="white")
        modal.grab_set()

        self.camera_running = True
        self.camera_latest_frame = None

        header = tk.Frame(modal, bg="white")
        header.pack(fill="x", padx=20, pady=(16, 0))

        tk.Label(header, text=f"{bar_name} — Live Camera Feed",
                 fg="#2d3748", bg="white",
                 font=("Helvetica", 13, "bold")).pack(side="left")

        def close_modal():
            self.camera_running = False
            modal.destroy()

        tk.Button(header, text="✕", fg="#718096", bg="white",
                  font=("Helvetica", 12), bd=0, cursor="hand2",
                  command=close_modal).pack(side="right")

        details = []
        if bar_id is not None:
            details.append(f"Bar ID {bar_id}")
        if sensor_id is not None:
            details.append(f"Camera {sensor_id}")
        subtitle = "ESP32-CAM live stream"
        if details:
            subtitle += " · " + " · ".join(str(d) for d in details)

        tk.Label(modal, text=subtitle, fg="#a0aec0", bg="white",
                 font=("Helvetica", 10)).pack(anchor="w", padx=20, pady=(2, 12))

        video_label = tk.Label(
            modal,
            bg="#1a1a2e",
            width=560,
            height=320,
            text="Connecting to camera..." if camera_stream_url else "No live stream configured",
            fg="#a0aec0",
            font=("Helvetica", 11)
        )
        video_label.pack(padx=20)

        if not camera_stream_url and image_blob:
            try:
                img = Image.open(io.BytesIO(image_blob))
                img.thumbnail((560, 320))
                photo = ImageTk.PhotoImage(img)
                video_label.config(image=photo, text="")
                video_label.image = photo
            except Exception as e:
                print(f"Error loading image blob: {e}")
                video_label.config(text="Could not load latest image")

        footer = tk.Frame(modal, bg="white")
        footer.pack(fill="x", padx=20, pady=(12, 16))

        status_label = tk.Label(
            footer,
            text="Feed loading..." if camera_stream_url else "No stream URL configured",
            fg="#718096",
            bg="white",
            font=("Helvetica", 10)
        )
        status_label.pack(side="left")

        def set_status(text: str):
            try:
                if modal.winfo_exists() and status_label.winfo_exists():
                    modal.after(0, lambda: status_label.config(text=text))
            except Exception:
                pass

        if occupancy and occupancy != "—":
            occ_colors = {
                "empty":    ("#27500A", "#EAF3DE"),
                "quiet":    ("#27500A", "#EAF3DE"),
                "moderate": ("#633806", "#FAEEDA"),
                "busy":     ("#791F1F", "#FCEBEB"),
                "packed":   ("#791F1F", "#FCEBEB"),
            }
            occ_fg, occ_bg = occ_colors.get(occupancy, ("#718096", "#f0f4f8"))
            tk.Label(footer, text=occupancy.title(),
                     fg=occ_fg, bg=occ_bg,
                     font=("Helvetica", 11, "bold"),
                     padx=8, pady=3).pack(side="right")

        def read_stream():
            if not camera_stream_url:
                self.camera_running = False
                return

            try:
                response = requests.get(
                    camera_stream_url,
                    stream=True,
                    timeout=(5, None)
                )

                if response.status_code != 200:
                    set_status(f"Camera error: HTTP {response.status_code}")
                    self.camera_running = False
                    return

                set_status("Feed active")
                bytes_data = b""

                for chunk in response.iter_content(chunk_size=4096):
                    if not self.camera_running:
                        break

                    if not chunk:
                        continue

                    bytes_data += chunk
                    start = bytes_data.find(b"\xff\xd8")
                    end = bytes_data.find(b"\xff\xd9")

                    if start != -1 and end != -1 and end > start:
                        jpg = bytes_data[start:end + 2]
                        bytes_data = bytes_data[end + 2:]

                        img_array = np.frombuffer(jpg, dtype=np.uint8)
                        frame = cv2.imdecode(img_array, cv2.IMREAD_COLOR)

                        if frame is not None:
                            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                            self.camera_latest_frame = frame

            except Exception:
                set_status("Camera connection failed")
                self.camera_running = False

        def update_video():
            if self.camera_running and self.camera_latest_frame is not None:
                frame = cv2.resize(self.camera_latest_frame, (560, 320))
                image = Image.fromarray(frame)
                photo = ImageTk.PhotoImage(image=image)

                video_label.config(image=photo, text="")
                video_label.image = photo

            if self.camera_running and modal.winfo_exists():
                modal.after(30, update_video)

        if camera_stream_url:
            self.camera_thread = threading.Thread(
                target=read_stream,
                daemon=True
            )
            self.camera_thread.start()
            update_video()

        modal.protocol("WM_DELETE_WINDOW", close_modal)

    def _translate_location(self, location: str) -> str:
        if not location:
            return ""
        return self._t(f"location_{location.strip().lower()}", default=location)
