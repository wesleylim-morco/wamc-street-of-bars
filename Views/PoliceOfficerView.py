from datetime import datetime
import os
import tkinter as tk
from tkinter import messagebox, simpledialog

import customtkinter as ctk
from PIL import Image, ImageOps

from Views.BaseView import BaseView


# Camera streams for each bar - implemented
# Take picture and save picture - implemented
# Show saved pictures - implemented


class WheelLockScrollableFrame(ctk.CTkScrollableFrame):
    def __init__(self, *args, **kwargs):
        self._wheel_locked = False
        self._wheel_lock_regions = []
        super().__init__(*args, **kwargs)

    def set_wheel_locked(self, locked: bool) -> None:
        self._wheel_locked = locked

    def add_wheel_lock_region(self, widget) -> None:
        if widget is not None and widget not in self._wheel_lock_regions:
            self._wheel_lock_regions.append(widget)

    def _mouse_wheel_all(self, event):
        if self._wheel_locked or self._event_inside_lock_region(event.widget):
            return
        super()._mouse_wheel_all(event)

    def _event_inside_lock_region(self, widget) -> bool:
        while widget is not None:
            if widget in self._wheel_lock_regions:
                return True
            widget = getattr(widget, "master", None)
        return False


class PoliceOfficerView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Police Officer Loaded")

        self.sub_role_label.config(text="Smart City")
        self.role_label.config(text="Police Surveillance")
        self.subtitle_label.config(
            text="Live camera monitoring and incident support for every bar in Street of Bars"
        )

        self._cameras: list[dict] = []
        self._captures: list[dict] = []
        self._incidents: list[dict] = []
        self._selected_bar = "All Bars"
        self._camera_list_frame: ctk.CTkFrame | None = None
        self._captures_list_frame: ctk.CTkFrame | None = None
        self._saved_count_label: ctk.CTkLabel | None = None
        self._filter_selector: ctk.CTkOptionMenu | None = None
        self._outer_scroll_frame: WheelLockScrollableFrame | None = None
        self._image_refs: list[ctk.CTkImage] = []

        self._load_police_data()
        self._build_dashboard()

    def on_show(self):
        super().on_show()
        self._load_police_data()
        self._selected_bar = "All Bars"
        self.clear_main()
        self._build_dashboard()

    def _load_police_data(self) -> None:
        try:
            self._cameras = self.controller.police.get_cameras()
        except Exception as error:
            print(f"Could not load police cameras: {error}")
            self._cameras = []

        try:
            self._captures = self.controller.police.get_captures()
        except Exception as error:
            print(f"Could not load saved police pictures: {error}")
            self._captures = []

        try:
            self._incidents = self.controller.get_police_incidents()
        except Exception as error:
            print(f"Could not load police incidents: {error}")
            self._incidents = []

    def _build_dashboard(self) -> None:
        self._image_refs = []

        content = WheelLockScrollableFrame(
            self.main_container,
            fg_color="#f0f4f8",
            corner_radius=0,
            scrollbar_button_color="#a0aec0",
            scrollbar_button_hover_color="#718096",
        )
        self._outer_scroll_frame = content
        content.pack(fill="both", expand=True)

        self._build_camera_summary(content)
        self._build_incident_panel(content)

        body = ctk.CTkFrame(
            content,
            fg_color="transparent",
            height=620,
        )
        body.pack(fill="x", expand=False)
        body.pack_propagate(False)
        body.grid_propagate(False)
        body.grid_columnconfigure(0, weight=4)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        self._build_camera_panel(body)
        self._build_saved_captures_panel(body)

    def _register_inner_scroll_lock(self, scrollable: ctk.CTkScrollableFrame) -> None:
        def lock(_event=None):
            if self._outer_scroll_frame is not None:
                self._outer_scroll_frame.set_wheel_locked(True)

        def unlock(_event=None):
            if self._outer_scroll_frame is not None:
                self._outer_scroll_frame.set_wheel_locked(False)

        widgets = [
            scrollable,
            getattr(scrollable, "_parent_canvas", None),
            getattr(scrollable, "_parent_frame", None),
        ]
        if self._outer_scroll_frame is not None:
            self._outer_scroll_frame.add_wheel_lock_region(
                getattr(scrollable, "_parent_canvas", None)
            )
            self._outer_scroll_frame.add_wheel_lock_region(scrollable)
        for widget in widgets:
            if widget is not None:
                widget.bind("<Enter>", lock, add="+")
                widget.bind("<Leave>", unlock, add="+")

    def _build_camera_summary(self, parent: ctk.CTkFrame) -> None:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=(0, 14))
        row.grid_columnconfigure((0, 1, 2, 3), weight=1)

        active_count = sum(
            camera.get("status", "").lower() == "live"
            for camera in self._cameras
        )

        cards = [
            ("Total Cameras", len(self._cameras)),
            ("Active Cameras", active_count),
            ("Saved Pictures", len(self._captures)),
            ("Active Incidents", len(self._incidents)),
        ]

        for column, (label, value) in enumerate(cards):
            card = ctk.CTkFrame(
                row,
                fg_color="white",
                corner_radius=12,
                border_width=1,
                border_color="#e2e8f0",
            )
            card.grid(
                row=0,
                column=column,
                sticky="nsew",
                padx=(0, 7) if column == 0 else ((7, 7) if column < len(cards) - 1 else (7, 0)),
            )

            ctk.CTkLabel(
                card,
                text=label,
                text_color="#718096",
                font=("Helvetica", 11),
                anchor="w",
            ).pack(fill="x", padx=18, pady=(14, 0))

            value_label = ctk.CTkLabel(
                card,
                text=str(value),
                text_color="#378ADD",
                font=("Helvetica", 24, "bold"),
                anchor="w",
            )
            value_label.pack(fill="x", padx=18, pady=(0, 14))

            if label == "Saved Pictures":
                self._saved_count_label = value_label

    def _build_incident_panel(self, parent: ctk.CTkFrame) -> None:
        panel = ctk.CTkFrame(
            parent,
            fg_color="white",
            corner_radius=12,
            border_width=1,
            border_color="#e2e8f0",
            height=210,
        )
        panel.pack(fill="x", pady=(0, 14))
        panel.pack_propagate(False)

        header = ctk.CTkFrame(panel, fg_color="transparent")
        header.pack(fill="x", padx=18, pady=(10, 0))

        ctk.CTkLabel(
            header,
            text="Incident Support",
            text_color="#2d3748",
            font=("Helvetica", 14, "bold"),
            anchor="w",
        ).pack(side="left")

        ctk.CTkLabel(
            header,
            text=f"{len(self._incidents)} active",
            text_color="#7c3aed" if self._incidents else "#38a169",
            font=("Helvetica", 11, "bold"),
        ).pack(side="right")

        ctk.CTkLabel(
            panel,
            text="Review incidents, add police notes, and attach saved camera pictures as evidence.",
            text_color="#a0aec0",
            font=("Helvetica", 10),
            anchor="w",
        ).pack(fill="x", padx=18, pady=(0, 6))

        list_frame = ctk.CTkScrollableFrame(
            panel,
            fg_color="transparent",
            corner_radius=0,
            height=125,
            scrollbar_button_color="#a0aec0",
            scrollbar_button_hover_color="#718096",
        )
        self._register_inner_scroll_lock(list_frame)
        list_frame.pack(fill="both", expand=True, padx=18, pady=(0, 8))

        if not self._incidents:
            ctk.CTkLabel(
                list_frame,
                text="No active incidents need police support.",
                text_color="#38a169",
                fg_color="#f0fff4",
                corner_radius=8,
                font=("Helvetica", 10, "bold"),
            ).pack(fill="x", pady=(0, 4), ipady=8)
            return

        for incident in self._incidents:
            self._build_incident_card(list_frame, incident)

    def _build_incident_card(self, parent: ctk.CTkFrame, incident: dict) -> None:
        card = ctk.CTkFrame(
            parent,
            fg_color="#f8fafc",
            corner_radius=10,
            border_width=1,
            border_color="#e2e8f0",
        )
        card.pack(fill="x", pady=(0, 6))

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=(7, 0))

        ctk.CTkLabel(
            row,
            text=f"#{incident.get('id')}  {incident.get('bar_name', 'Unknown Bar')}",
            text_color="#2d3748",
            font=("Helvetica", 11, "bold"),
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

        status = incident.get("status", "Open")
        status_fg, status_bg = self._incident_status_colors(status)
        ctk.CTkLabel(
            row,
            text=status,
            text_color=status_fg,
            fg_color=status_bg,
            corner_radius=6,
            font=("Helvetica", 8, "bold"),
        ).pack(side="right", ipadx=8, ipady=3)

        capture_count = len(incident.get("capture_ids", [])) if isinstance(incident.get("capture_ids"), list) else 0
        ctk.CTkLabel(
            card,
            text=(
                f"{incident.get('type', 'General')}  •  {incident.get('severity', 'Medium')}  •  "
                f"{incident.get('district', '')}  •  Evidence: {capture_count}"
            ),
            text_color="#718096",
            font=("Helvetica", 9),
            anchor="w",
        ).pack(fill="x", padx=12, pady=(0, 4))

        notes = incident.get("notes") if isinstance(incident.get("notes"), list) else []
        latest_note = "No notes yet."
        if notes:
            note = notes[-1]
            latest_note = f"{note.get('author_role', 'User')}: {note.get('text', '')}"

        ctk.CTkLabel(
            card,
            text=latest_note,
            text_color="#4a5568",
            font=("Helvetica", 9),
            anchor="w",
            justify="left",
            wraplength=850,
        ).pack(fill="x", padx=12, pady=(0, 6))

        actions = ctk.CTkFrame(card, fg_color="transparent")
        actions.pack(fill="x", padx=12, pady=(0, 8))

        ctk.CTkButton(
            actions,
            text="Add Police Note",
            command=lambda current=incident: self._add_police_note(current),
            fg_color="#378ADD",
            hover_color="#2b6cb0",
            text_color="white",
            corner_radius=8,
            height=28,
            width=116,
            font=("Helvetica", 9),
        ).pack(side="left")

        ctk.CTkButton(
            actions,
            text="Attach Capture",
            command=lambda current=incident: self._open_attach_capture_dialog(current),
            fg_color="#7c3aed",
            hover_color="#6d28d9",
            text_color="white",
            corner_radius=8,
            height=28,
            width=110,
            font=("Helvetica", 9),
        ).pack(side="left", padx=(8, 0))

        if str(status).lower() != "in progress":
            ctk.CTkButton(
                actions,
                text="Police In Progress",
                command=lambda current=incident: self._mark_police_in_progress(current),
                fg_color="#d69e2e",
                hover_color="#b7791f",
                text_color="white",
                corner_radius=8,
                height=28,
                width=130,
                font=("Helvetica", 9),
            ).pack(side="left", padx=(8, 0))

    def _add_police_note(self, incident: dict) -> None:
        note = simpledialog.askstring(
            "Add Police Note",
            f"Add a police note for incident #{incident.get('id')}:",
            parent=self,
        )
        if note is None:
            return

        if self.controller.add_incident_note(incident.get("id"), note, "Police"):
            messagebox.showinfo("Note Saved", "The police note was added.")
            self._refresh_dashboard()
        else:
            messagebox.showerror("Note Error", "Could not save the note.")

    def _mark_police_in_progress(self, incident: dict) -> None:
        if self.controller.update_incident_status(incident.get("id"), "In Progress"):
            self.controller.add_incident_note(
                incident.get("id"),
                "Police support started.",
                "Police",
            )
            messagebox.showinfo("Incident Updated", "Incident marked as in progress.")
            self._refresh_dashboard()
        else:
            messagebox.showerror("Incident Error", "Could not update the incident.")

    def _open_attach_capture_dialog(self, incident: dict) -> None:
        captures = [
            capture for capture in self._captures
            if str(capture.get("bar_id")) == str(incident.get("bar_id"))
        ]
        if not captures:
            messagebox.showinfo(
                "No Captures",
                "There are no saved camera pictures for this venue yet.",
            )
            return

        win = ctk.CTkToplevel(self)
        win.title("Attach Capture")
        win.geometry("560x420")
        win.resizable(False, False)
        win.configure(fg_color="white")
        win.grab_set()

        ctk.CTkLabel(
            win,
            text=f"Attach evidence to incident #{incident.get('id')}",
            text_color="#2d3748",
            font=("Helvetica", 14, "bold"),
            anchor="w",
        ).pack(fill="x", padx=18, pady=(16, 0))

        ctk.CTkLabel(
            win,
            text=incident.get("bar_name", "Unknown Bar"),
            text_color="#718096",
            font=("Helvetica", 10),
            anchor="w",
        ).pack(fill="x", padx=18, pady=(2, 10))

        list_frame = ctk.CTkScrollableFrame(
            win,
            fg_color="#f8fafc",
            corner_radius=10,
            scrollbar_button_color="#a0aec0",
            scrollbar_button_hover_color="#718096",
        )
        self._register_inner_scroll_lock(list_frame)
        list_frame.pack(fill="both", expand=True, padx=18, pady=(0, 12))

        for capture in captures:
            self._build_attach_capture_row(list_frame, incident, capture, win)

        ctk.CTkButton(
            win,
            text="Close",
            command=win.destroy,
            fg_color="#378ADD",
            hover_color="#2b6cb0",
            text_color="white",
            corner_radius=8,
            height=34,
            width=90,
        ).pack(anchor="e", padx=18, pady=(0, 16))

    def _build_attach_capture_row(
        self,
        parent: ctk.CTkFrame,
        incident: dict,
        capture: dict,
        dialog: ctk.CTkToplevel,
    ) -> None:
        row = ctk.CTkFrame(
            parent,
            fg_color="white",
            corner_radius=8,
            border_width=1,
            border_color="#e2e8f0",
        )
        row.pack(fill="x", pady=(0, 8))

        details = ctk.CTkFrame(row, fg_color="transparent")
        details.pack(side="left", fill="x", expand=True, padx=12, pady=10)

        ctk.CTkLabel(
            details,
            text=capture.get("capture_id", "Unknown capture"),
            text_color="#2d3748",
            font=("Helvetica", 10, "bold"),
            anchor="w",
        ).pack(fill="x")

        ctk.CTkLabel(
            details,
            text=f"{capture.get('camera_id', '')}  •  {capture.get('timestamp', '')}",
            text_color="#718096",
            font=("Helvetica", 9),
            anchor="w",
        ).pack(fill="x")

        attached = capture.get("capture_id") in (incident.get("capture_ids") or [])
        ctk.CTkButton(
            row,
            text="Attached" if attached else "Attach",
            state="disabled" if attached else "normal",
            command=lambda: self._attach_capture(incident, capture, dialog),
            fg_color="#a0aec0" if attached else "#22c55e",
            hover_color="#a0aec0" if attached else "#16a34a",
            text_color="white",
            corner_radius=8,
            height=30,
            width=90,
            font=("Helvetica", 10),
        ).pack(side="right", padx=12, pady=10)

    def _attach_capture(self, incident: dict, capture: dict, dialog: ctk.CTkToplevel) -> None:
        capture_id = capture.get("capture_id", "")
        if self.controller.attach_capture_to_incident(incident.get("id"), capture_id):
            self.controller.add_incident_note(
                incident.get("id"),
                f"Attached camera capture {capture_id}.",
                "Police",
            )
            messagebox.showinfo("Capture Attached", "The camera capture was attached to the incident.")
            dialog.destroy()
            self._refresh_dashboard()
        else:
            messagebox.showerror("Attach Error", "Could not attach the camera capture.")

    def _refresh_dashboard(self) -> None:
        self._load_police_data()
        self.clear_main()
        self._build_dashboard()

    def _incident_status_colors(self, status):
        status_key = str(status).strip().lower()
        colors = {
            "open": ("#c53030", "#fed7d7"),
            "acknowledged": ("#d69e2e", "#fef3c7"),
            "in progress": ("#2b6cb0", "#ebf8ff"),
            "resolved": ("#276749", "#c6f6d5"),
            "escalated": ("#7c2d12", "#ffedd5"),
        }
        return colors.get(status_key, ("#4a5568", "#edf2f7"))

    def _build_camera_panel(self, parent: ctk.CTkFrame) -> None:
        panel = ctk.CTkFrame(
            parent,
            fg_color="white",
            corner_radius=12,
            border_width=1,
            border_color="#e2e8f0",
        )
        panel.grid(row=0, column=0, sticky="nsew", padx=(0, 7))

        ctk.CTkLabel(
            panel,
            text="Camera Streams",
            text_color="#2d3748",
            font=("Helvetica", 14, "bold"),
            anchor="w",
        ).pack(fill="x", padx=18, pady=(16, 0))

        ctk.CTkLabel(
            panel,
            text="Live camera feeds for monitored bars.",
            text_color="#a0aec0",
            font=("Helvetica", 10),
            anchor="w",
        ).pack(fill="x", padx=18, pady=(0, 8))

        filter_row = ctk.CTkFrame(panel, fg_color="transparent")
        filter_row.pack(fill="x", padx=18, pady=(0, 10))

        ctk.CTkLabel(
            filter_row,
            text="Filter by bar",
            text_color="#4a5568",
            font=("Helvetica", 10),
        ).pack(side="left", padx=(0, 8))

        bar_names = ["All Bars"] + sorted(
            camera["bar_name"] for camera in self._cameras
        )
        self._filter_selector = ctk.CTkOptionMenu(
            filter_row,
            values=bar_names,
            command=self._on_filter_change,
            fg_color="white",
            button_color="#e2e8f0",
            button_hover_color="#cbd5e0",
            text_color="#2d3748",
            dropdown_fg_color="white",
            dropdown_text_color="#2d3748",
            dropdown_hover_color="#f0f4f8",
            corner_radius=8,
            width=210,
        )
        self._filter_selector.set(self._selected_bar)
        self._filter_selector.pack(side="left")

        divider = ctk.CTkFrame(panel, fg_color="#e2e8f0", height=1)
        divider.pack(fill="x", padx=18, pady=(0, 8))

        self._camera_list_frame = ctk.CTkScrollableFrame(
            panel,
            fg_color="transparent",
            corner_radius=0,
            scrollbar_button_color="#a0aec0",
            scrollbar_button_hover_color="#718096",
        )
        self._register_inner_scroll_lock(self._camera_list_frame)
        self._camera_list_frame.pack(
            fill="both",
            expand=True,
            padx=18,
            pady=(0, 6),
        )

        self._render_camera_list()

    def _on_filter_change(self, selected_bar: str) -> None:
        self._selected_bar = selected_bar
        self._render_camera_list()

    def _render_camera_list(self) -> None:
        if self._camera_list_frame is None:
            return

        for widget in self._camera_list_frame.winfo_children():
            widget.destroy()

        cameras = self._cameras
        if self._selected_bar != "All Bars":
            cameras = [
                camera
                for camera in self._cameras
                if camera["bar_name"] == self._selected_bar
            ]

        if not cameras:
            ctk.CTkLabel(
                self._camera_list_frame,
                text="No cameras found for this bar.",
                text_color="#a0aec0",
                font=("Helvetica", 11),
            ).pack(pady=30)
            return

        for camera in cameras:
            self._build_camera_card(self._camera_list_frame, camera)

    def _build_camera_card(self, parent: ctk.CTkFrame, camera: dict) -> None:
        card = ctk.CTkFrame(
            parent,
            fg_color="#f8fafc",
            corner_radius=10,
            border_width=1,
            border_color="#e2e8f0",
        )
        card.pack(fill="x", pady=(0, 12))

        frames = camera.get("frames", [])

        preview = ctk.CTkFrame(
            card,
            fg_color="#131722",
            corner_radius=8,
            height=170,
        )
        preview.pack(fill="x", padx=12, pady=(12, 0))
        preview.pack_propagate(False)

        ctk.CTkLabel(
            preview,
            text="●  Camera Active",
            text_color="#68d391",
            font=("Helvetica", 14, "bold"),
        ).pack(fill="both", expand=True)

        details = ctk.CTkFrame(card, fg_color="transparent")
        details.pack(fill="x", padx=14, pady=12)

        ctk.CTkLabel(
            details,
            text=f"{camera['bar_name']}  •  {camera['district']}",
            text_color="#2d3748",
            font=("Helvetica", 12, "bold"),
            anchor="w",
            justify="left",
            wraplength=650,
        ).pack(anchor="w", fill="x")

        ctk.CTkLabel(
            details,
            text=camera["address"],
            text_color="#718096",
            font=("Helvetica", 10),
            anchor="w",
            justify="left",
            wraplength=650,
        ).pack(anchor="w", fill="x")

        status_color = "#38a169"
        ctk.CTkLabel(
            details,
            text=(
                f"{camera['camera_id']}  •  {camera['location']}  •  "
                f"{camera['status']}"
            ),
            text_color=status_color,
            font=("Helvetica", 10),
            anchor="w",
        ).pack(anchor="w", fill="x", pady=(4, 0))

        actions = ctk.CTkFrame(details, fg_color="transparent")
        actions.pack(anchor="e", pady=(10, 0))

        ctk.CTkButton(
            actions,
            text="View Camera",
            state="normal" if frames else "disabled",
            command=lambda current=camera: self.open_camera_modal(current),
            fg_color="#378ADD" if frames else "#a0aec0",
            hover_color="#2b6cb0" if frames else "#a0aec0",
            text_color="white",
            corner_radius=8,
            height=32,
            width=120,
            font=("Helvetica", 11),
        ).pack(side="left")

    def _build_saved_captures_panel(
        self,
        parent: ctk.CTkFrame,
    ) -> None:
        panel = ctk.CTkFrame(
            parent,
            fg_color="white",
            corner_radius=12,
            border_width=1,
            border_color="#e2e8f0",
        )
        panel.grid(row=0, column=1, sticky="nsew", padx=(7, 0))

        ctk.CTkLabel(
            panel,
            text="Saved Pictures",
            text_color="#2d3748",
            font=("Helvetica", 14, "bold"),
            anchor="w",
        ).pack(fill="x", padx=18, pady=(16, 0))

        ctk.CTkLabel(
            panel,
            text="Pictures captured from camera feeds.",
            text_color="#a0aec0",
            font=("Helvetica", 10),
            anchor="w",
        ).pack(fill="x", padx=18, pady=(0, 8))

        divider = ctk.CTkFrame(panel, fg_color="#e2e8f0", height=1)
        divider.pack(fill="x", padx=18, pady=(0, 8))

        self._captures_list_frame = ctk.CTkScrollableFrame(
            panel,
            fg_color="transparent",
            corner_radius=0,
            scrollbar_button_color="#a0aec0",
            scrollbar_button_hover_color="#718096",
        )
        self._register_inner_scroll_lock(self._captures_list_frame)
        self._captures_list_frame.pack(
            fill="both",
            expand=True,
            padx=18,
            pady=(0, 8),
        )
        self._render_captures_list()

    def _render_captures_list(self) -> None:
        if self._captures_list_frame is None:
            return

        for widget in self._captures_list_frame.winfo_children():
            widget.destroy()

        if not self._captures:
            ctk.CTkLabel(
                self._captures_list_frame,
                text="No saved pictures yet. Open a camera and take a picture.",
                text_color="#a0aec0",
                font=("Helvetica", 11),
            ).pack(pady=24)
            return

        for capture in self._captures:
            self._build_capture_row(self._captures_list_frame, capture)

    def _build_capture_row(self, parent: ctk.CTkFrame, capture: dict) -> None:
        row = ctk.CTkFrame(
            parent,
            fg_color="#f8fafc",
            corner_radius=10,
            border_width=1,
            border_color="#e2e8f0",
        )
        row.pack(fill="x", pady=(0, 8))

        details = ctk.CTkFrame(row, fg_color="transparent")
        details.pack(side="left", fill="both", expand=True, padx=14, pady=10)

        ctk.CTkLabel(
            details,
            text=f"{capture['bar_name']}  •  {capture['district']}",
            text_color="#2d3748",
            font=("Helvetica", 11, "bold"),
            anchor="w",
        ).pack(fill="x")

        ctk.CTkLabel(
            details,
            text=f"{capture['camera_id']}  •  {capture['location']}",
            text_color="#718096",
            font=("Helvetica", 10),
            anchor="w",
        ).pack(fill="x")

        ctk.CTkLabel(
            details,
            text=f"Captured: {capture['timestamp']}",
            text_color="#a0aec0",
            font=("Helvetica", 9),
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

        image_exists = capture.get("image_exists", False)
        ctk.CTkButton(
            row,
            text="Preview",
            state="normal" if image_exists else "disabled",
            command=lambda current=capture: self.open_capture_modal(current),
            fg_color="#378ADD" if image_exists else "#a0aec0",
            hover_color="#2b6cb0" if image_exists else "#a0aec0",
            text_color="white",
            corner_radius=8,
            height=32,
            width=100,
            font=("Helvetica", 10),
        ).pack(side="right", padx=14, pady=10)

    def open_camera_modal(self, camera: dict) -> None:
        frame_paths = camera.get("frames", [])
        modal_frames = []
        for path in frame_paths:
            image = self._create_ctk_image(path, size=(700, 430))
            if image is not None:
                modal_frames.append({"path": path, "image": image})

        if not modal_frames:
            return

        modal = ctk.CTkToplevel(self)
        modal.title(f"{camera['bar_name']} - Camera Feed")
        modal.geometry("760x590")
        modal.resizable(False, False)
        modal.configure(fg_color="white")
        modal.grab_set()

        animation = {
            "running": True,
            "index": 0,
            "current_path": modal_frames[0]["path"],
            "after_id": None,
        }

        header = ctk.CTkFrame(modal, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(16, 0))

        ctk.CTkLabel(
            header,
            text=f"{camera['bar_name']} — Camera Feed",
            text_color="#2d3748",
            font=("Helvetica", 14, "bold"),
        ).pack(side="left")

        ctk.CTkLabel(
            header,
            text="LIVE FEED",
            text_color="#276749",
            fg_color="#c6f6d5",
            corner_radius=6,
            font=("Helvetica", 9, "bold"),
        ).pack(side="right", ipadx=8, ipady=3)

        ctk.CTkLabel(
            modal,
            text=(
                f"{camera['camera_id']}  •  {camera['location']}  •  "
                f"{camera['district']}"
            ),
            text_color="#718096",
            font=("Helvetica", 10),
            anchor="w",
        ).pack(fill="x", padx=20, pady=(3, 12))

        frame_label = ctk.CTkLabel(
            modal,
            text="",
            image=modal_frames[0]["image"],
            fg_color="#131722",
            width=700,
            height=430,
        )
        frame_label.pack(padx=20)

        feed_meta = ctk.CTkFrame(modal, fg_color="transparent")
        feed_meta.pack(fill="x", padx=20, pady=(8, 14))

        timestamp_label = ctk.CTkLabel(
            feed_meta,
            text="",
            text_color="#718096",
            font=("Helvetica", 10),
        )
        timestamp_label.pack(side="left")

        capture_status = ctk.CTkLabel(
            feed_meta,
            text="",
            text_color="#38a169",
            font=("Helvetica", 10, "bold"),
        )
        capture_status.pack(side="left", padx=(14, 0))

        def close_modal() -> None:
            animation["running"] = False
            if animation["after_id"] is not None:
                try:
                    modal.after_cancel(animation["after_id"])
                except Exception:
                    pass
            modal.destroy()

        def take_picture() -> None:
            result = self.controller.police.take_picture(
                camera["camera_id"],
                animation["current_path"],
            )
            capture_status.configure(
                text=result.get("message", "Could not save picture."),
                text_color="#38a169" if result.get("ok") else "#e53e3e",
            )
            if result.get("ok"):
                self._captures = self.controller.police.get_captures()
                self._render_captures_list()
                if self._saved_count_label is not None:
                    self._saved_count_label.configure(text=str(len(self._captures)))

        ctk.CTkButton(
            feed_meta,
            text="Close",
            command=close_modal,
            fg_color="#378ADD",
            hover_color="#2b6cb0",
            text_color="white",
            corner_radius=8,
            height=32,
            width=90,
            font=("Helvetica", 11),
        ).pack(side="right")

        ctk.CTkButton(
            feed_meta,
            text="Take Picture",
            command=take_picture,
            fg_color="#38a169",
            hover_color="#2f855a",
            text_color="white",
            corner_radius=8,
            height=32,
            width=115,
            font=("Helvetica", 11),
        ).pack(side="right", padx=(0, 8))

        ctk.CTkLabel(
            feed_meta,
            text="● REC",
            text_color="#e53e3e",
            font=("Helvetica", 10, "bold"),
        ).pack(side="right", padx=(0, 12))

        def update_feed() -> None:
            if not animation["running"] or not modal.winfo_exists():
                return

            current_frame = modal_frames[animation["index"]]
            frame_label.configure(image=current_frame["image"])
            animation["current_path"] = current_frame["path"]
            timestamp_label.configure(
                text=datetime.now().strftime("%Y-%m-%d  %H:%M:%S")
            )
            animation["index"] = (animation["index"] + 1) % len(modal_frames)
            animation["after_id"] = modal.after(1400, update_feed)

        modal.protocol("WM_DELETE_WINDOW", close_modal)
        update_feed()

    def open_capture_modal(self, capture: dict) -> None:
        capture_image = self._create_ctk_image(
            capture.get("image_path", ""),
            size=(700, 430),
        )
        if capture_image is None:
            return

        modal = ctk.CTkToplevel(self)
        modal.title(f"{capture['bar_name']} - Saved Picture")
        modal.geometry("760x560")
        modal.resizable(False, False)
        modal.configure(fg_color="white")
        modal.grab_set()

        ctk.CTkLabel(
            modal,
            text=f"{capture['bar_name']} — Saved Picture",
            text_color="#2d3748",
            font=("Helvetica", 14, "bold"),
            anchor="w",
        ).pack(fill="x", padx=20, pady=(16, 0))

        ctk.CTkLabel(
            modal,
            text=(
                f"{capture['camera_id']}  •  {capture['location']}  •  "
                f"{capture['district']}"
            ),
            text_color="#718096",
            font=("Helvetica", 10),
            anchor="w",
        ).pack(fill="x", padx=20, pady=(3, 12))

        ctk.CTkLabel(
            modal,
            text="",
            image=capture_image,
            fg_color="#131722",
            width=700,
            height=430,
        ).pack(padx=20)

        footer = ctk.CTkFrame(modal, fg_color="transparent")
        footer.pack(fill="x", padx=20, pady=(8, 14))

        ctk.CTkLabel(
            footer,
            text=f"Captured: {capture['timestamp']}",
            text_color="#718096",
            font=("Helvetica", 10),
        ).pack(side="left")

        ctk.CTkButton(
            footer,
            text="Close",
            command=modal.destroy,
            fg_color="#378ADD",
            hover_color="#2b6cb0",
            text_color="white",
            corner_radius=8,
            height=32,
            width=90,
            font=("Helvetica", 11),
        ).pack(side="right")

    def _create_ctk_image(
        self,
        image_path: str,
        size: tuple[int, int],
    ) -> ctk.CTkImage | None:
        if not image_path or not os.path.isfile(image_path):
            return None

        try:
            with Image.open(image_path) as source:
                prepared = ImageOps.pad(
                    source.convert("RGB"),
                    size,
                    method=Image.Resampling.LANCZOS,
                    color="#131722",
                    centering=(0.5, 0.5),
                )

            ctk_image = ctk.CTkImage(
                light_image=prepared,
                dark_image=prepared,
                size=size,
            )
            self._image_refs.append(ctk_image)
            return ctk_image
        except OSError as error:
            print(f"Could not load camera image '{image_path}': {error}")
            return None
