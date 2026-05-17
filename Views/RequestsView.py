import tkinter as tk
import customtkinter as ctk
from tkinter import messagebox

from compat import bind_request_mousewheel, request_scroll_delta


SENSOR_TYPES = ["distance", "camera", "air quality", "ldr"]


class RequestsView(tk.Toplevel):
    @classmethod
    def city_council(cls, parent, controller):
        return cls(parent, controller, mode="city_council")

    @classmethod
    def customer_bar_request(cls, parent, controller):
        return cls(parent, controller, mode="customer_bar_request")

    @classmethod
    def bar_owner_requests(cls, parent, controller):
        return cls(parent, controller, mode="bar_owner_requests")

    def __init__(self, parent, controller, mode="city_council"):
        super().__init__(parent)
        self.controller = controller

        if mode == "customer_bar_request":
            self._build_customer_bar_request_popup(parent)
            return

        if mode == "bar_owner_requests":
            self._build_bar_owner_requests_popup()
            return

        self._build_city_council_popup(parent)

    def _build_city_council_popup(self, parent):
        self.title("Incoming Requests")
        self.geometry("900x600")
        self.configure(bg="#f7fafc")
        self.transient(parent)
        self.grab_set()

        self._build_city_council_content()
        self.load_requests()

    def _build_city_council_content(self):
        popup_wrap = tk.Frame(self, bg="#f7fafc")
        popup_wrap.pack(fill="both", expand=True, padx=20, pady=20)

        header_row = tk.Frame(popup_wrap, bg="#f7fafc")
        header_row.pack(fill="x", pady=(0, 12))

        tk.Label(
            header_row,
            text="Incoming Requests",
            fg="#2d3748",
            bg="#f7fafc",
            font=("Helvetica", 18, "bold"),
        ).pack(side="left")

        ctk.CTkButton(
            header_row,
            text="Refresh",
            width=100,
            height=36,
            command=self.load_requests,
        ).pack(side="right")

        self.requests_count_label = tk.Label(
            popup_wrap,
            text="",
            fg="#718096",
            bg="#f7fafc",
            font=("Helvetica", 10),
        )
        self.requests_count_label.pack(anchor="w", pady=(0, 8))

        self.requests_canvas = tk.Canvas(popup_wrap, bg="#f7fafc", highlightthickness=0)
        self.requests_canvas.pack(side="left", fill="both", expand=True)

        requests_scrollbar = tk.Scrollbar(
            popup_wrap,
            orient="vertical",
            command=self.requests_canvas.yview,
        )
        requests_scrollbar.pack(side="right", fill="y")

        self.requests_canvas.configure(yscrollcommand=requests_scrollbar.set)

        self.requests_cards_container = tk.Frame(self.requests_canvas, bg="#f7fafc")
        self.requests_cards_window = self.requests_canvas.create_window(
            (0, 0),
            window=self.requests_cards_container,
            anchor="nw",
        )

        self.requests_cards_container.bind("<Configure>", self._on_cards_configure)
        self.requests_canvas.bind("<Configure>", self._on_canvas_configure)
        self._bind_request_scroll()

    def _build_customer_bar_request_popup(self, parent):
        self.title("Request to Open a Bar")
        self.geometry("460x680")
        self.configure(bg="#f0f0f0")
        self.transient(parent)
        self.grab_set()

        ctk.CTkLabel(
            self,
            text="Open a Bar Request",
            font=("Helvetica", 20, "bold"),
        ).pack(pady=(20, 10))

        ctk.CTkLabel(
            self,
            text="Submit your request for city council review",
            font=("Helvetica", 11),
            text_color="#718096",
        ).pack(pady=(0, 20))

        self.req_bar_name = ctk.CTkEntry(
            self,
            placeholder_text="Bar Name",
            width=320,
        )
        self.req_bar_name.pack(pady=10)

        self.req_bar_address = ctk.CTkEntry(
            self,
            placeholder_text="Bar Address",
            width=320,
        )
        self.req_bar_address.pack(pady=10)

        self.req_license_type = ctk.CTkComboBox(
            self,
            values=["Alcohol", "Music", "Outdoor Seating", "Late Night", "VIP Service"],
            width=320,
        )
        self.req_license_type.pack(pady=10)
        self.req_license_type.set("Alcohol")

        district_names = [
            district
            for district in self.controller.get_all_districts()
            if district not in {"All Districts", "All"}
        ]

        self.req_district = ctk.CTkComboBox(
            self,
            values=district_names if district_names else ["Downtown"],
            width=320,
        )
        self.req_district.pack(pady=10)
        self.req_district.set(district_names[0] if district_names else "Downtown")

        tk.Label(
            self,
            text="Sensors",
            font=("Helvetica", 12, "bold"),
            bg="#f0f0f0",
            fg="#2d3748",
        ).pack(anchor="w", padx=70, pady=(8, 4))

        self.customer_sensor_rows = []
        self.customer_sensors_frame = tk.Frame(self, bg="#f0f0f0")
        self.customer_sensors_frame.pack(fill="x", padx=70, pady=(0, 8))
        self._add_sensor_row(self.customer_sensors_frame, self.customer_sensor_rows)

        ctk.CTkButton(
            self,
            text="Add Sensor",
            width=120,
            height=30,
            command=lambda: self._add_sensor_row(
                self.customer_sensors_frame,
                self.customer_sensor_rows,
            ),
        ).pack(anchor="w", padx=70, pady=(0, 10))

        ctk.CTkButton(
            self,
            text="Submit Request",
            fg_color="#4da6ff",
            hover_color="#3d96ef",
            height=40,
            width=320,
            command=self.submit_customer_bar_request,
        ).pack(pady=(25, 10))

        self.request_status_label = ctk.CTkLabel(
            self,
            text="",
            font=("Helvetica", 11),
        )
        self.request_status_label.pack(pady=(5, 10))

    def _build_bar_owner_requests_popup(self):
        self.title("Requests")
        self.geometry("560x540")
        self.configure(bg="#f0f4f8")
        self.resizable(False, False)

        tk.Label(
            self,
            text="Bar Owner Requests",
            font=("Helvetica", 14, "bold"),
            bg="#f0f4f8",
            fg="#2d3748",
        ).pack(anchor="w", padx=20, pady=(20, 8))

        tk.Label(
            self,
            text="Choose the type of request you want to send to City Council.",
            font=("Helvetica", 10),
            bg="#f0f4f8",
            fg="#4a5568",
        ).pack(anchor="w", padx=20, pady=(0, 12))

        button_row = tk.Frame(self, bg="#f0f4f8")
        button_row.pack(fill="x", padx=20, pady=(0, 12))

        self.owner_request_content_frame = tk.Frame(self, bg="#f0f4f8")
        self.owner_request_content_frame.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=(0, 20),
        )

        ctk.CTkButton(
            button_row,
            text="Transfer Bar",
            command=self.show_owner_transfer_form,
            width=120,
            height=36,
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            button_row,
            text="Modify Bar Data",
            command=self.show_owner_update_form,
            width=120,
            height=36,
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            button_row,
            text="Add Sensors",
            command=self.show_owner_sensor_form,
            width=120,
            height=36,
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            button_row,
            text="Delete Bar",
            command=self.show_owner_delete_form,
            fg_color="#e53e3e",
            hover_color="#c53030",
            width=120,
            height=36,
        ).pack(side="left")

        self.show_owner_transfer_form()

    def _clear_owner_request_content(self):
        for widget in self.owner_request_content_frame.winfo_children():
            widget.destroy()

    def show_owner_transfer_form(self):
        self._clear_owner_request_content()

        tk.Label(
            self.owner_request_content_frame,
            text="Request Bar Transfer",
            font=("Helvetica", 13, "bold"),
            bg="#f0f4f8",
            fg="#2d3748",
        ).pack(anchor="w", pady=(0, 8))

        tk.Label(
            self.owner_request_content_frame,
            text="Enter the email of the customer you want to transfer the bar to.",
            font=("Helvetica", 10),
            bg="#f0f4f8",
            fg="#4a5568",
            wraplength=440,
            justify="left",
        ).pack(anchor="w", pady=(0, 10))

        self.owner_transfer_email_entry = ctk.CTkEntry(
            self.owner_request_content_frame,
            width=440,
            placeholder_text="customer@email.com",
        )
        self.owner_transfer_email_entry.pack(pady=(0, 16))

        ctk.CTkButton(
            self.owner_request_content_frame,
            text="Send Transfer Request",
            command=self.submit_owner_transfer_request,
            width=180,
            height=36,
        ).pack(pady=(0, 10))

    def show_owner_update_form(self):
        self._clear_owner_request_content()

        tk.Label(
            self.owner_request_content_frame,
            text="Modify Bar Data",
            font=("Helvetica", 13, "bold"),
            bg="#f0f4f8",
            fg="#2d3748",
        ).pack(anchor="w", pady=(0, 8))

        tk.Label(
            self.owner_request_content_frame,
            text="Fill in only the fields you want to change.",
            font=("Helvetica", 10),
            bg="#f0f4f8",
            fg="#4a5568",
        ).pack(anchor="w", pady=(0, 10))

        self.owner_update_name_entry = ctk.CTkEntry(
            self.owner_request_content_frame,
            width=440,
            placeholder_text="New bar name",
        )
        self.owner_update_name_entry.pack(pady=(0, 10))

        self.owner_update_address_entry = ctk.CTkEntry(
            self.owner_request_content_frame,
            width=440,
            placeholder_text="New bar address",
        )
        self.owner_update_address_entry.pack(pady=(0, 10))

        self.owner_update_capacity_entry = ctk.CTkEntry(
            self.owner_request_content_frame,
            width=440,
            placeholder_text="New capacity",
        )
        self.owner_update_capacity_entry.pack(pady=(0, 10))

        self.owner_update_reason_entry = ctk.CTkEntry(
            self.owner_request_content_frame,
            width=440,
            placeholder_text="Reason for change (optional)",
        )
        self.owner_update_reason_entry.pack(pady=(0, 16))

        ctk.CTkButton(
            self.owner_request_content_frame,
            text="Send Update Request",
            command=self.submit_owner_update_request,
            width=180,
            height=36,
        ).pack(pady=(0, 10))

    def show_owner_sensor_form(self):
        self._clear_owner_request_content()

        tk.Label(
            self.owner_request_content_frame,
            text="Add Sensors",
            font=("Helvetica", 13, "bold"),
            bg="#f0f4f8",
            fg="#2d3748",
        ).pack(anchor="w", pady=(0, 8))

        self.owner_sensor_rows = []
        self.owner_sensors_frame = tk.Frame(self.owner_request_content_frame, bg="#f0f4f8")
        self.owner_sensors_frame.pack(fill="x", pady=(0, 10))
        self._add_sensor_row(self.owner_sensors_frame, self.owner_sensor_rows)

        action_row = tk.Frame(self.owner_request_content_frame, bg="#f0f4f8")
        action_row.pack(fill="x", pady=(0, 16))

        ctk.CTkButton(
            action_row,
            text="Add Sensor",
            command=lambda: self._add_sensor_row(
                self.owner_sensors_frame,
                self.owner_sensor_rows,
            ),
            width=130,
            height=34,
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            action_row,
            text="Send Sensor Request",
            command=self.submit_owner_sensor_request,
            width=180,
            height=34,
        ).pack(side="left")

    def show_owner_delete_form(self):
        self._clear_owner_request_content()

        tk.Label(
            self.owner_request_content_frame,
            text="Delete Bar",
            font=("Helvetica", 13, "bold"),
            bg="#f0f4f8",
            fg="#2d3748",
        ).pack(anchor="w", pady=(0, 8))

        tk.Label(
            self.owner_request_content_frame,
            text="Choose the bar you want City Council to review for deletion.",
            font=("Helvetica", 10),
            bg="#f0f4f8",
            fg="#4a5568",
            wraplength=440,
            justify="left",
        ).pack(anchor="w", pady=(0, 10))

        self.owner_delete_bars = self.controller.get_owned_bars_for_delete()
        self.owner_delete_bar_by_label = {}

        if not self.owner_delete_bars:
            tk.Label(
                self.owner_request_content_frame,
                text="No bars available for deletion.",
                font=("Helvetica", 11),
                bg="#f0f4f8",
                fg="#718096",
            ).pack(anchor="w", pady=(0, 16))
            return

        labels = []
        for bar in self.owner_delete_bars:
            label = f"{bar['name']} ({bar['bar_id']}) - {bar['district_name']}"
            labels.append(label)
            self.owner_delete_bar_by_label[label] = bar

        self.owner_delete_bar_box = ctk.CTkComboBox(
            self.owner_request_content_frame,
            values=labels,
            width=440,
        )
        self.owner_delete_bar_box.pack(pady=(0, 10))
        self.owner_delete_bar_box.set(labels[0])

        self.owner_delete_reason_entry = ctk.CTkEntry(
            self.owner_request_content_frame,
            width=440,
            placeholder_text="Reason for deletion (optional)",
        )
        self.owner_delete_reason_entry.pack(pady=(0, 16))

        ctk.CTkButton(
            self.owner_request_content_frame,
            text="Send Delete Request",
            command=self.submit_owner_delete_request,
            fg_color="#e53e3e",
            hover_color="#c53030",
            width=180,
            height=36,
        ).pack(pady=(0, 10))

    def _add_sensor_row(self, parent, rows):
        row_frame = tk.Frame(parent, bg=parent.cget("bg"))
        row_frame.pack(fill="x", pady=(0, 8))

        type_box = ctk.CTkComboBox(
            row_frame,
            values=SENSOR_TYPES,
            width=135,
        )
        type_box.pack(side="left", padx=(0, 8))
        type_box.set(SENSOR_TYPES[0])

        location_entry = ctk.CTkEntry(
            row_frame,
            width=210,
            placeholder_text="Sensor location",
        )
        location_entry.pack(side="left", padx=(0, 8))

        row_data = {
            "frame": row_frame,
            "type": type_box,
            "location": location_entry,
        }

        def remove_row():
            if row_data in rows:
                rows.remove(row_data)
            row_frame.destroy()

        ctk.CTkButton(
            row_frame,
            text="Remove",
            width=80,
            height=28,
            fg_color="#e53e3e",
            hover_color="#c53030",
            command=remove_row,
        ).pack(side="left")

        rows.append(row_data)

    def _collect_sensor_rows(self, rows):
        return [
            {
                "sensor_type": row["type"].get().strip(),
                "location": row["location"].get().strip(),
            }
            for row in rows
            if row["frame"].winfo_exists()
        ]

    def _bind_request_scroll(self):
        bind_request_mousewheel(self, self._on_mousewheel)

    def _on_cards_configure(self, _event):
        self.requests_canvas.configure(scrollregion=self.requests_canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self.requests_canvas.itemconfig(self.requests_cards_window, width=event.width)

    def _on_mousewheel(self, event):
        direction = request_scroll_delta(event)
        if direction:
            self.requests_canvas.yview_scroll(direction, "units")

    def submit_customer_bar_request(self):
        data = {
            "bar_name": self.req_bar_name.get().strip(),
            "bar_address": self.req_bar_address.get().strip(),
            "license_type": self.req_license_type.get().strip(),
            "district": self.req_district.get().strip(),
            "sensors": self._collect_sensor_rows(self.customer_sensor_rows),
        }

        success, message = self.controller.submit_bar_request(data)

        self.request_status_label.configure(
            text=message,
            text_color="green" if success else "red",
        )

        if success:
            self.after(1200, self.destroy)

    def submit_owner_transfer_request(self):
        new_owner_email = self.owner_transfer_email_entry.get().strip()
        success, message = self.controller.submit_bar_transfer_request(new_owner_email)

        if success:
            messagebox.showinfo("Success", message)
            self.destroy()
        else:
            messagebox.showerror("Request Error", message)

    def submit_owner_update_request(self):
        success, message = self.controller.submit_update_request(
            self.owner_update_name_entry.get().strip(),
            self.owner_update_address_entry.get().strip(),
            self.owner_update_capacity_entry.get().strip(),
            self.owner_update_reason_entry.get().strip(),
        )

        if success:
            messagebox.showinfo("Success", message)
            self.destroy()
        else:
            messagebox.showerror("Request Error", message)

    def submit_owner_sensor_request(self):
        success, message = self.controller.submit_sensor_add_request(
            self._collect_sensor_rows(self.owner_sensor_rows),
        )

        if success:
            messagebox.showinfo("Success", message)
            self.destroy()
        else:
            messagebox.showerror("Request Error", message)

    def submit_owner_delete_request(self):
        selected_label = self.owner_delete_bar_box.get().strip()
        selected_bar = self.owner_delete_bar_by_label.get(selected_label)
        bar_id = selected_bar["bar_id"] if selected_bar else None

        success, message = self.controller.submit_delete_request(
            bar_id,
            self.owner_delete_reason_entry.get().strip(),
        )

        if success:
            messagebox.showinfo("Success", message)
            self.destroy()
        else:
            messagebox.showerror("Request Error", message)

    def load_requests(self):
        for widget in self.requests_cards_container.winfo_children():
            widget.destroy()

        bar_requests = self.controller.get_pending_bar_requests()
        transfer_requests = self.controller.get_pending_transfer_requests()
        update_requests = self.controller.get_pending_update_requests()
        delete_requests = self.controller.get_pending_delete_requests()
        sensor_requests = self.controller.get_pending_sensor_add_requests()
        police_transfer_requests = self.controller.get_pending_police_transfer_requests()

        total_count = (
            len(bar_requests)
            + len(transfer_requests)
            + len(update_requests)
            + len(delete_requests)
            + len(sensor_requests)
            + len(police_transfer_requests)
        )
        self.requests_count_label.config(
            text=f"{total_count} pending request{'s' if total_count != 1 else ''}"
        )

        if (
            not bar_requests
            and not transfer_requests
            and not update_requests
            and not delete_requests
            and not sensor_requests
            and not police_transfer_requests
        ):
            tk.Label(
                self.requests_cards_container,
                text="No pending requests.",
                fg="#718096",
                bg="#f7fafc",
                font=("Helvetica", 11),
            ).pack(anchor="w", pady=(20, 0))
            self._bind_request_scroll()
            return

        if bar_requests:
            tk.Label(
                self.requests_cards_container,
                text="Bar Creation Requests",
                fg="#2d3748",
                bg="#f7fafc",
                font=("Helvetica", 14, "bold"),
            ).pack(anchor="w", pady=(0, 10))

            for request in bar_requests:
                self.build_request_card(request)

        if transfer_requests:
            tk.Label(
                self.requests_cards_container,
                text="Bar Transfer Requests",
                fg="#2d3748",
                bg="#f7fafc",
                font=("Helvetica", 14, "bold"),
            ).pack(anchor="w", pady=(16, 10))

            for request in transfer_requests:
                self.build_transfer_request_card(request)

        if update_requests:
            tk.Label(
                self.requests_cards_container,
                text="Bar Update Requests",
                fg="#2d3748",
                bg="#f7fafc",
                font=("Helvetica", 14, "bold"),
            ).pack(anchor="w", pady=(16, 10))

            for request in update_requests:
                self.build_update_request_card(request)

        if delete_requests:
            tk.Label(
                self.requests_cards_container,
                text="Bar Delete Requests",
                fg="#2d3748",
                bg="#f7fafc",
                font=("Helvetica", 14, "bold"),
            ).pack(anchor="w", pady=(16, 10))

            for request in delete_requests:
                self.build_delete_request_card(request)

        if sensor_requests:
            tk.Label(
                self.requests_cards_container,
                text="Sensor Addition Requests",
                fg="#2d3748",
                bg="#f7fafc",
                font=("Helvetica", 14, "bold"),
            ).pack(anchor="w", pady=(16, 10))

            for request in sensor_requests:
                self.build_sensor_request_card(request)

        if police_transfer_requests:
            tk.Label(
                self.requests_cards_container,
                text="Police Transfer Requests",
                fg="#2d3748",
                bg="#f7fafc",
                font=("Helvetica", 14, "bold"),
            ).pack(anchor="w", pady=(16, 10))

            for request in police_transfer_requests:
                self.build_police_transfer_request_card(request)

        self._bind_request_scroll()

    def _pack_sensor_list(self, card, sensors):
        tk.Label(
            card,
            text="Requested Sensors:",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 11, "bold"),
        ).pack(anchor="w", padx=20, pady=(4, 4))

        if not sensors:
            tk.Label(
                card,
                text="-",
                fg="#4a5568",
                bg="white",
                font=("Helvetica", 11),
            ).pack(anchor="w", padx=30, pady=(0, 8))
            return

        for sensor in sensors:
            tk.Label(
                card,
                text=f"{sensor['sensor_type']} - {sensor['location']}",
                fg="#4a5568",
                bg="white",
                font=("Helvetica", 11),
            ).pack(anchor="w", padx=30, pady=(0, 3))

    def build_request_card(self, request):
        card = ctk.CTkFrame(
            self.requests_cards_container,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0",
        )
        card.pack(fill="x", pady=(0, 12))

        top_row = tk.Frame(card, bg="white")
        top_row.pack(fill="x", padx=20, pady=(16, 8))

        tk.Label(
            top_row,
            text=request["bar_name"],
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 14, "bold"),
        ).pack(side="left")

        tk.Label(
            top_row,
            text="Pending",
            fg="#975a16",
            bg="#fefcbf",
            font=("Helvetica", 10),
            padx=8,
            pady=3,
        ).pack(side="right")

        tk.Label(
            card,
            text=f"Customer Email: {request['customer_email']}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11),
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"Bar Address: {request['bar_address']}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11),
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"License Type: {request['license_type']}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11),
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"District: {request['district_name']}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11),
        ).pack(anchor="w", padx=20, pady=(0, 4))

        self._pack_sensor_list(card, request.get("sensors", []))

        button_row = tk.Frame(card, bg="white")
        button_row.pack(fill="x", padx=20, pady=(0, 16))

        ctk.CTkButton(
            button_row,
            text="Approve",
            fg_color="#38a169",
            hover_color="#2f855a",
            width=120,
            command=lambda r=request["request_id"]: self.approve_request(r),
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            button_row,
            text="Reject",
            fg_color="#e53e3e",
            hover_color="#c53030",
            width=120,
            command=lambda r=request["request_id"]: self.reject_request(r),
        ).pack(side="left")

    def build_transfer_request_card(self, request):
        card = ctk.CTkFrame(
            self.requests_cards_container,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0",
        )
        card.pack(fill="x", pady=(0, 12))

        top_row = tk.Frame(card, bg="white")
        top_row.pack(fill="x", padx=20, pady=(16, 8))

        tk.Label(
            top_row,
            text=f"{request['bar_name']} ({request['bar_id']})",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 14, "bold"),
        ).pack(side="left")

        tk.Label(
            top_row,
            text="Transfer Pending",
            fg="#975a16",
            bg="#fefcbf",
            font=("Helvetica", 10),
            padx=8,
            pady=3,
        ).pack(side="right")

        tk.Label(
            card,
            text=f"Current Owner: {request['current_owner_name']} ({request['current_owner_email']})",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11),
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"New Owner: {request['new_owner_name']} ({request['new_owner_email']})",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11),
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"Requested At: {request['requested_at']}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11),
        ).pack(anchor="w", padx=20, pady=(0, 10))

        button_row = tk.Frame(card, bg="white")
        button_row.pack(fill="x", padx=20, pady=(0, 16))

        ctk.CTkButton(
            button_row,
            text="Approve",
            fg_color="#38a169",
            hover_color="#2f855a",
            width=120,
            command=lambda r=request["transfer_id"]: self.approve_transfer_request(r),
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            button_row,
            text="Reject",
            fg_color="#e53e3e",
            hover_color="#c53030",
            width=120,
            command=lambda r=request["transfer_id"]: self.reject_transfer_request(r),
        ).pack(side="left")

    def build_update_request_card(self, request):
        card = ctk.CTkFrame(
            self.requests_cards_container,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0",
        )
        card.pack(fill="x", pady=(0, 12))

        top_row = tk.Frame(card, bg="white")
        top_row.pack(fill="x", padx=20, pady=(16, 8))

        tk.Label(
            top_row,
            text=f"{request['current_bar_name']} ({request['bar_id']})",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 14, "bold"),
        ).pack(side="left")

        tk.Label(
            top_row,
            text="Update Pending",
            fg="#975a16",
            bg="#fefcbf",
            font=("Helvetica", 10),
            padx=8,
            pady=3,
        ).pack(side="right")

        tk.Label(
            card,
            text=f"Owner: {request['owner_name']} ({request['owner_email']})",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11),
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"New Name: {request['new_name'] or '-'}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11),
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"New Address: {request['new_address'] or '-'}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11),
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"New Capacity: {request['new_capacity'] if request['new_capacity'] is not None else '-'}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11),
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"Reason: {request['reason'] or '-'}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11),
        ).pack(anchor="w", padx=20, pady=(0, 10))

        button_row = tk.Frame(card, bg="white")
        button_row.pack(fill="x", padx=20, pady=(0, 16))

        ctk.CTkButton(
            button_row,
            text="Approve",
            fg_color="#38a169",
            hover_color="#2f855a",
            width=120,
            command=lambda r=request["update_id"]: self.approve_update_request(r),
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            button_row,
            text="Reject",
            fg_color="#e53e3e",
            hover_color="#c53030",
            width=120,
            command=lambda r=request["update_id"]: self.reject_update_request(r),
        ).pack(side="left")

    def build_delete_request_card(self, request):
        card = ctk.CTkFrame(
            self.requests_cards_container,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0",
        )
        card.pack(fill="x", pady=(0, 12))

        top_row = tk.Frame(card, bg="white")
        top_row.pack(fill="x", padx=20, pady=(16, 8))

        tk.Label(
            top_row,
            text=f"{request['bar_name']} ({request['bar_id']})",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 14, "bold"),
        ).pack(side="left")

        tk.Label(
            top_row,
            text="Delete Pending",
            fg="#742a2a",
            bg="#fed7d7",
            font=("Helvetica", 10),
            padx=8,
            pady=3,
        ).pack(side="right")

        tk.Label(
            card,
            text=f"Owner: {request['owner_name']} ({request['owner_email']})",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11),
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"Address: {request['bar_address'] or '-'}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11),
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"District: {request['district_name']}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11),
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"Reason: {request['reason'] or '-'}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11),
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"Requested At: {request['requested_at']}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11),
        ).pack(anchor="w", padx=20, pady=(0, 10))

        button_row = tk.Frame(card, bg="white")
        button_row.pack(fill="x", padx=20, pady=(0, 16))

        ctk.CTkButton(
            button_row,
            text="Approve",
            fg_color="#38a169",
            hover_color="#2f855a",
            width=120,
            command=lambda r=request["delete_id"]: self.approve_delete_request(r),
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            button_row,
            text="Reject",
            fg_color="#e53e3e",
            hover_color="#c53030",
            width=120,
            command=lambda r=request["delete_id"]: self.reject_delete_request(r),
        ).pack(side="left")

    def build_sensor_request_card(self, request):
        card = ctk.CTkFrame(
            self.requests_cards_container,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0",
        )
        card.pack(fill="x", pady=(0, 12))

        top_row = tk.Frame(card, bg="white")
        top_row.pack(fill="x", padx=20, pady=(16, 8))

        tk.Label(
            top_row,
            text=f"{request['bar_name']} ({request['bar_id']})",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 14, "bold"),
        ).pack(side="left")

        tk.Label(
            top_row,
            text="Sensors Pending",
            fg="#975a16",
            bg="#fefcbf",
            font=("Helvetica", 10),
            padx=8,
            pady=3,
        ).pack(side="right")

        tk.Label(
            card,
            text=f"Owner: {request['owner_name']} ({request['owner_email']})",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11),
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"Requested At: {request['requested_at']}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11),
        ).pack(anchor="w", padx=20, pady=(0, 4))

        self._pack_sensor_list(card, request.get("sensors", []))

        button_row = tk.Frame(card, bg="white")
        button_row.pack(fill="x", padx=20, pady=(0, 16))

        ctk.CTkButton(
            button_row,
            text="Approve",
            fg_color="#38a169",
            hover_color="#2f855a",
            width=120,
            command=lambda r=request["sensor_request_id"]: self.approve_sensor_request(r),
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            button_row,
            text="Reject",
            fg_color="#e53e3e",
            hover_color="#c53030",
            width=120,
            command=lambda r=request["sensor_request_id"]: self.reject_sensor_request(r),
        ).pack(side="left")

    def build_police_transfer_request_card(self, request):
        card = ctk.CTkFrame(
            self.requests_cards_container,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0",
        )
        card.pack(fill="x", pady=(0, 12))

        top_row = tk.Frame(card, bg="white")
        top_row.pack(fill="x", padx=20, pady=(16, 8))

        tk.Label(
            top_row,
            text=f"{request['officer_name']} ({request['officer_email']})",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 14, "bold"),
        ).pack(side="left")

        tk.Label(
            top_row,
            text="Transfer Pending",
            fg="#975a16",
            bg="#fefcbf",
            font=("Helvetica", 10),
            padx=8,
            pady=3,
        ).pack(side="right")

        tk.Label(
            card,
            text=f"From: {request['source_district_name']} - {request['source_station_name']}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11),
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"To: {request['target_district_name']} - {request['target_station_name']}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11),
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"Reason: {request['reason'] or '-'}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11),
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"Requested At: {request['requested_at']}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11),
        ).pack(anchor="w", padx=20, pady=(0, 10))

        button_row = tk.Frame(card, bg="white")
        button_row.pack(fill="x", padx=20, pady=(0, 16))

        ctk.CTkButton(
            button_row,
            text="Approve",
            fg_color="#38a169",
            hover_color="#2f855a",
            width=120,
            command=lambda r=request["police_transfer_id"]: self.approve_police_transfer_request(r),
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            button_row,
            text="Reject",
            fg_color="#e53e3e",
            hover_color="#c53030",
            width=120,
            command=lambda r=request["police_transfer_id"]: self.reject_police_transfer_request(r),
        ).pack(side="left")

    def approve_request(self, request_id):
        success, message = self.controller.approve_bar_request(request_id)
        if success:
            messagebox.showinfo("Success", message)
            self.load_requests()
        else:
            messagebox.showerror("Error", message)

    def reject_request(self, request_id):
        success, message = self.controller.reject_bar_request(request_id)
        if success:
            messagebox.showinfo("Success", message)
            self.load_requests()
        else:
            messagebox.showerror("Error", message)

    def approve_transfer_request(self, transfer_id):
        success, message = self.controller.approve_transfer_request(transfer_id)
        if success:
            messagebox.showinfo("Success", message)
            self.load_requests()
        else:
            messagebox.showerror("Error", message)

    def reject_transfer_request(self, transfer_id):
        success, message = self.controller.reject_transfer_request(transfer_id)
        if success:
            messagebox.showinfo("Success", message)
            self.load_requests()
        else:
            messagebox.showerror("Error", message)

    def approve_update_request(self, update_id):
        success, message = self.controller.approve_update_request(update_id)
        if success:
            messagebox.showinfo("Success", message)
            self.load_requests()
        else:
            messagebox.showerror("Error", message)

    def reject_update_request(self, update_id):
        success, message = self.controller.reject_update_request(update_id)
        if success:
            messagebox.showinfo("Success", message)
            self.load_requests()
        else:
            messagebox.showerror("Error", message)

    def approve_delete_request(self, delete_id):
        confirmed = messagebox.askyesno(
            "Approve Delete Request",
            "This will permanently delete the bar and its related sensor data. Continue?",
        )
        if not confirmed:
            return

        success, message = self.controller.approve_delete_request(delete_id)
        if success:
            messagebox.showinfo("Success", message)
            self.load_requests()
        else:
            messagebox.showerror("Error", message)

    def reject_delete_request(self, delete_id):
        success, message = self.controller.reject_delete_request(delete_id)
        if success:
            messagebox.showinfo("Success", message)
            self.load_requests()
        else:
            messagebox.showerror("Error", message)

    def approve_sensor_request(self, sensor_request_id):
        success, message = self.controller.approve_sensor_add_request(sensor_request_id)
        if success:
            messagebox.showinfo("Success", message)
            self.load_requests()
        else:
            messagebox.showerror("Error", message)

    def reject_sensor_request(self, sensor_request_id):
        success, message = self.controller.reject_sensor_add_request(sensor_request_id)
        if success:
            messagebox.showinfo("Success", message)
            self.load_requests()
        else:
            messagebox.showerror("Error", message)

    def approve_police_transfer_request(self, police_transfer_id):
        success, message = self.controller.approve_police_transfer_request(police_transfer_id)
        if success:
            messagebox.showinfo("Success", message)
            self.load_requests()
        else:
            messagebox.showerror("Error", message)

    def reject_police_transfer_request(self, police_transfer_id):
        success, message = self.controller.reject_police_transfer_request(police_transfer_id)
        if success:
            messagebox.showinfo("Success", message)
            self.load_requests()
        else:
            messagebox.showerror("Error", message)
