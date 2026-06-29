from datetime import datetime
import os

import customtkinter as ctk
from PIL import Image, ImageOps

from Views.BaseView import BaseView


# Camera streams for each bar - implemented
# Take picture and save picture - implemented
# Show saved pictures - implemented


class PoliceOfficerView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Police Officer Loaded")

        self.sub_role_label.config(text="Smart City")
        self.role_label.config(text="Police Surveillance")
        self.subtitle_label.config(
            text="Live camera monitoring for every bar in Street of Bars"
        )

        self._cameras: list[dict] = []
        self._captures: list[dict] = []
        self._selected_bar = "All Bars"
        self._camera_list_frame: ctk.CTkFrame | None = None
        self._captures_list_frame: ctk.CTkFrame | None = None
        self._saved_count_label: ctk.CTkLabel | None = None
        self._filter_selector: ctk.CTkOptionMenu | None = None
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

    def _build_dashboard(self) -> None:
        self._image_refs = []

        content = ctk.CTkFrame(
            self.main_container,
            fg_color="#f0f4f8",
            corner_radius=0,
        )
        content.pack(fill="both", expand=True)
        content.grid_rowconfigure(1, weight=1)
        content.grid_columnconfigure(0, weight=1)

        self._build_camera_summary(content)

        body = ctk.CTkFrame(content, fg_color="transparent")
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure(0, weight=4)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        self._build_camera_panel(body)
        self._build_saved_captures_panel(body)

    def _build_camera_summary(self, parent: ctk.CTkFrame) -> None:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=(0, 14))
        row.grid_columnconfigure((0, 1, 2), weight=1)

        active_count = sum(
            camera.get("status", "").lower() == "live"
            for camera in self._cameras
        )

        cards = [
            ("Total Cameras", len(self._cameras)),
            ("Active Cameras", active_count),
            ("Saved Pictures", len(self._captures)),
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
                padx=(0, 7) if column == 0 else ((7, 7) if column == 1 else (7, 0)),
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
