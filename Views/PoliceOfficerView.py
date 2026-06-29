from datetime import datetime
import os

import customtkinter as ctk
from PIL import Image, ImageOps

from Views.BaseView import BaseView


# Camera streams for each bar - implemented with local fake images
# Take picture and save picture to db
# Show saved pictures from db


class PoliceOfficerView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("Police Officer Loaded")

        self.sub_role_label.config(text="Smart City")
        self.role_label.config(text="Police Surveillance")
        self.subtitle_label.config(
            text="Simulated camera monitoring for every bar in Street of Bars"
        )

        self._cameras: list[dict] = []
        self._selected_bar = "All Bars"
        self._camera_list_frame: ctk.CTkFrame | None = None
        self._filter_selector: ctk.CTkOptionMenu | None = None
        self._image_refs: list[ctk.CTkImage] = []

        self._load_cameras()
        self._build_dashboard()

    def on_show(self):
        super().on_show()
        self._load_cameras()
        self._selected_bar = "All Bars"
        self.clear_main()
        self._build_dashboard()

    def _load_cameras(self) -> None:
        try:
            self._cameras = self.controller.police.get_cameras()
        except Exception as error:
            print(f"Could not load fake police cameras: {error}")
            self._cameras = []

    def _build_dashboard(self) -> None:
        self._image_refs = []

        content = ctk.CTkScrollableFrame(
            self.main_container,
            fg_color="#f0f4f8",
            corner_radius=0,
            scrollbar_button_color="#a0aec0",
            scrollbar_button_hover_color="#718096",
        )
        content.pack(fill="both", expand=True)

        self._build_camera_summary(content)
        self._build_camera_panel(content)

    def _build_camera_summary(self, parent: ctk.CTkScrollableFrame) -> None:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=(0, 14))
        row.grid_columnconfigure((0, 1), weight=1)

        active_count = sum(
            camera.get("status", "").lower() == "live"
            for camera in self._cameras
        )

        cards = [
            ("Total Cameras", len(self._cameras)),
            ("Active Cameras", active_count),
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
                padx=(0, 7) if column == 0 else (7, 0),
            )

            ctk.CTkLabel(
                card,
                text=label,
                text_color="#718096",
                font=("Helvetica", 11),
                anchor="w",
            ).pack(fill="x", padx=18, pady=(14, 0))

            ctk.CTkLabel(
                card,
                text=str(value),
                text_color="#378ADD",
                font=("Helvetica", 24, "bold"),
                anchor="w",
            ).pack(fill="x", padx=18, pady=(0, 14))

    def _build_camera_panel(self, parent: ctk.CTkScrollableFrame) -> None:
        panel = ctk.CTkFrame(
            parent,
            fg_color="white",
            corner_radius=12,
            border_width=1,
            border_color="#e2e8f0",
        )
        panel.pack(fill="both", expand=True)

        ctk.CTkLabel(
            panel,
            text="Camera Streams",
            text_color="#2d3748",
            font=("Helvetica", 14, "bold"),
            anchor="w",
        ).pack(fill="x", padx=18, pady=(16, 0))

        ctk.CTkLabel(
            panel,
            text="Local image feeds — no sensors or network connection required.",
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

        self._camera_list_frame = ctk.CTkFrame(
            panel,
            fg_color="transparent",
            corner_radius=0,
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
            height=300,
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
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            actions,
            text="Take Picture",
            state="disabled",
            fg_color="#a0aec0",
            hover_color="#a0aec0",
            text_color="white",
            corner_radius=8,
            height=32,
            width=120,
            font=("Helvetica", 11),
        ).pack(side="left")

    def open_camera_modal(self, camera: dict) -> None:
        frame_paths = camera.get("frames", [])
        modal_images = [
            image
            for path in frame_paths
            if (image := self._create_ctk_image(path, size=(700, 430))) is not None
        ]
        if not modal_images:
            return

        modal = ctk.CTkToplevel(self)
        modal.title(f"{camera['bar_name']} - Fake Camera Feed")
        modal.geometry("760x590")
        modal.resizable(False, False)
        modal.configure(fg_color="white")
        modal.grab_set()

        animation = {
            "running": True,
            "index": 0,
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
            text="SIMULATED LOCAL FEED",
            text_color="#975a16",
            fg_color="#fefcbf",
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
            image=modal_images[0],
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

        def close_modal() -> None:
            animation["running"] = False
            if animation["after_id"] is not None:
                try:
                    modal.after_cancel(animation["after_id"])
                except Exception:
                    pass
            modal.destroy()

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

        ctk.CTkLabel(
            feed_meta,
            text="● REC",
            text_color="#e53e3e",
            font=("Helvetica", 10, "bold"),
        ).pack(side="right", padx=(0, 12))

        def update_feed() -> None:
            if not animation["running"] or not modal.winfo_exists():
                return

            frame_label.configure(image=modal_images[animation["index"]])
            timestamp_label.configure(
                text=datetime.now().strftime("%Y-%m-%d  %H:%M:%S")
            )
            animation["index"] = (animation["index"] + 1) % len(modal_images)
            animation["after_id"] = modal.after(1400, update_feed)

        modal.protocol("WM_DELETE_WINDOW", close_modal)
        update_feed()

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
