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
from compat import scroll_delta, CURSOR_HAND

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


class PoliceOfficerView(BaseView):
    auto_refresh_interval_ms = 30_000

    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Police Officer Loaded")

        self._apply_static_translations()

        self._scroll_canvas = None
        self._scroll_frame = None
        self._scrollbar = None

        # State
        self._all_cameras = []
        self._filter_var = tk.StringVar(value=self._t("all_bars", default="All Bars"))
        self._camera_list_frame = None
        self._captures_list_frame = None
        self.camera_running = False
        self.camera_thread = None
        self.camera_latest_frame = None
        self._new_officer_vars = {}

    def _t(self, key: str, default: str = "", area: str | None = None) -> str:
        try:
            return self.controller.t("police", key, default=default, area=area)
        except Exception:
            return default

    def _apply_static_translations(self) -> None:
        self.sub_role_label.config(text=self._t("sub_role", default="Smart City", area="header"))
        self.role_label.config(text=self._t("role", default="Police Surveillance", area="header"))
        self.subtitle_label.config(
            text=self._t(
                "subtitle",
                default="Live camera inventory, alert triage, and quick actions for Street of Bars",
                area="main",
            )
        )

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
                self._scroll_canvas.yview_scroll(scroll_delta(e), "units")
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
        self._apply_static_translations()
        self.update_district_badge()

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
            text=self._t("officer_accounts", default="Officer Accounts"),
            fg="#718096",
            bg="white",
            font=("Helvetica", 11),
        ).pack(anchor="w")

        ctk.CTkButton(
            action_inner,
            text=self._t("create_officer", default="Create Officer"),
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

    def open_create_officer_modal(self):
        district = self.controller.get_current_user_district() or "your district"

        modal = tk.Toplevel(self)
        modal.title(self._t("create_officer_account", default="Create Officer Account"))
        modal.geometry("460x620")
        modal.resizable(False, False)
        modal.configure(bg="white")
        modal.grab_set()

        header = tk.Frame(modal, bg="white")
        header.pack(fill="x", padx=20, pady=(18, 0))

        tk.Label(
            header,
            text=self._t("create_officer_account", default="Create Officer Account"),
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
            cursor=CURSOR_HAND,
            command=modal.destroy,
        ).pack(side="right")

        body = tk.Frame(modal, bg="white")
        body.pack(fill="x", padx=20, pady=(8, 0))

        tk.Label(
            body,
            text=self._t(
                "new_officer_district",
                default="The new officer will be assigned to {district}.",
            ).format(district=district),
            fg="#718096",
            bg="white",
            font=("Helvetica", 10),
        ).pack(anchor="w", pady=(0, 16))

        form = tk.Frame(body, bg="white")
        form.pack(fill="x")

        footer = tk.Frame(modal, bg="white")
        footer.pack(fill="x", padx=20, pady=(8, 18))

        self._new_officer_status = tk.Label(
            footer,
            text="",
            fg="#718096",
            bg="white",
            font=("Helvetica", 10),
            wraplength=380,
            justify="left",
        )
        self._new_officer_status.pack(anchor="w", fill="x", pady=(0, 8))

        button_row = tk.Frame(footer, bg="white")
        button_row.pack(fill="x")

        ctk.CTkButton(
            button_row,
            text=self._t("cancel", default="Cancel"),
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
            button_row,
            text=self._t("create_account", default="Create Account"),
            fg_color="#378ADD",
            hover_color="#2b6cb0",
            text_color="white",
            corner_radius=8,
            height=36,
            font=("Helvetica", 11),
            command=lambda: self._submit_new_officer(modal),
        ).pack(side="right")

        fields = [
            (self._t("field_name", default="Name"), "username", ""),
            (self._t("field_email", default="Email"), "email", ""),
            (self._t("field_password", default="Password"), "password", "*"),
            (self._t("field_confirm_password", default="Confirm Password"), "confirm", "*"),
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