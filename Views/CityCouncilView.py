import tkinter as tk
import customtkinter as ctk
from tkinter import messagebox
from Views.BaseView import BaseView


class CityCouncilView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("City Council Loaded")

        self.sub_role_label.config(text="Smart City")
        self.role_label.config(text="City Council")
        self.subtitle_label.config(text="Review customer bar requests")

        self.clear_main()
        self.build_dashboard()

    def build_dashboard(self):
        self.dashboard_wrap = tk.Frame(self.main_container, bg="#f7fafc")
        self.dashboard_wrap.pack(fill="both", expand=True, padx=20, pady=20)

        title_row = tk.Frame(self.dashboard_wrap, bg="#f7fafc")
        title_row.pack(fill="x", pady=(0, 20))

        tk.Label(
            title_row,
            text="City Council Dashboard",
            fg="#2d3748",
            bg="#f7fafc",
            font=("Helvetica", 20, "bold")
        ).pack(anchor="w")

        tk.Label(
            title_row,
            text="Monitor the city and review incoming customer requests.",
            fg="#718096",
            bg="#f7fafc",
            font=("Helvetica", 11)
        ).pack(anchor="w", pady=(4, 0))

        ctk.CTkButton(
            self.dashboard_wrap,
            text="View Incoming Requests",
            width=220,
            height=42,
            fg_color="#4da6ff",
            hover_color="#3d96ef",
            command=self.open_requests_popup
        ).pack(anchor="w", pady=(10, 0))

    def open_requests_popup(self):
        self.requests_popup = ctk.CTkToplevel(self.winfo_toplevel())
        self.requests_popup.title("Incoming Requests")
        self.requests_popup.geometry("900x600")
        self.requests_popup.transient(self.winfo_toplevel())
        self.requests_popup.grab_set()

        self.popup_wrap = tk.Frame(self.requests_popup, bg="#f7fafc")
        self.popup_wrap.pack(fill="both", expand=True, padx=20, pady=20)

        header_row = tk.Frame(self.popup_wrap, bg="#f7fafc")
        header_row.pack(fill="x", pady=(0, 12))

        tk.Label(
            header_row,
            text="Incoming Requests",
            fg="#2d3748",
            bg="#f7fafc",
            font=("Helvetica", 18, "bold")
        ).pack(side="left")

        ctk.CTkButton(
            header_row,
            text="Refresh",
            width=100,
            height=36,
            command=self.load_requests
        ).pack(side="right")

        self.count_label = tk.Label(
            self.popup_wrap,
            text="",
            fg="#718096",
            bg="#f7fafc",
            font=("Helvetica", 10)
        )
        self.count_label.pack(anchor="w", pady=(0, 8))

        self.canvas = tk.Canvas(self.popup_wrap, bg="#f7fafc", highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True)

        self.scrollbar = tk.Scrollbar(self.popup_wrap, orient="vertical", command=self.canvas.yview)
        self.scrollbar.pack(side="right", fill="y")

        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.cards_container = tk.Frame(self.canvas, bg="#f7fafc")
        self.cards_window = self.canvas.create_window((0, 0), window=self.cards_container, anchor="nw")

        self.cards_container.bind("<Configure>", self._on_cards_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        self.load_requests()

    def _on_cards_configure(self, _event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self.canvas.itemconfig(self.cards_window, width=event.width)

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def load_requests(self):
        for widget in self.cards_container.winfo_children():
            widget.destroy()

        bar_requests = self.controller.get_pending_bar_requests()
        transfer_requests = self.controller.get_pending_transfer_requests()
        update_requests = self.controller.get_pending_update_requests()

        total_count = len(bar_requests) + len(transfer_requests) + len(update_requests)
        self.count_label.config(
            text=f"{total_count} pending request{'s' if total_count != 1 else ''}"
        )

        if not bar_requests and not transfer_requests and not update_requests:
            tk.Label(
                self.cards_container,
                text="No pending requests.",
                fg="#718096",
                bg="#f7fafc",
                font=("Helvetica", 11)
            ).pack(anchor="w", pady=(20, 0))
            return

        if bar_requests:
            tk.Label(
                self.cards_container,
                text="Bar Creation Requests",
                fg="#2d3748",
                bg="#f7fafc",
                font=("Helvetica", 14, "bold")
            ).pack(anchor="w", pady=(0, 10))

            for request in bar_requests:
                self.build_request_card(request)

        if transfer_requests:
            tk.Label(
                self.cards_container,
                text="Bar Transfer Requests",
                fg="#2d3748",
                bg="#f7fafc",
                font=("Helvetica", 14, "bold")
            ).pack(anchor="w", pady=(16, 10))

            for request in transfer_requests:
                self.build_transfer_request_card(request)

        if update_requests:
            tk.Label(
                self.cards_container,
                text="Bar Update Requests",
                fg="#2d3748",
                bg="#f7fafc",
                font=("Helvetica", 14, "bold")
            ).pack(anchor="w", pady=(16, 10))

            for request in update_requests:
                self.build_update_request_card(request)

    def build_request_card(self, request):
        card = ctk.CTkFrame(
            self.cards_container,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0"
        )
        card.pack(fill="x", pady=(0, 12))

        top_row = tk.Frame(card, bg="white")
        top_row.pack(fill="x", padx=20, pady=(16, 8))

        tk.Label(
            top_row,
            text=request["bar_name"],
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 14, "bold")
        ).pack(side="left")

        tk.Label(
            top_row,
            text="Pending",
            fg="#975a16",
            bg="#fefcbf",
            font=("Helvetica", 10),
            padx=8,
            pady=3
        ).pack(side="right")

        tk.Label(
            card,
            text=f"Customer Email: {request['customer_email']}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"Bar Address: {request['bar_address']}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"License Type: {request['license_type']}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"District: {request['district_name']}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=20, pady=(0, 10))

        button_row = tk.Frame(card, bg="white")
        button_row.pack(fill="x", padx=20, pady=(0, 16))

        ctk.CTkButton(
            button_row,
            text="Approve",
            fg_color="#38a169",
            hover_color="#2f855a",
            width=120,
            command=lambda r=request["request_id"]: self.approve_request(r)
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            button_row,
            text="Reject",
            fg_color="#e53e3e",
            hover_color="#c53030",
            width=120,
            command=lambda r=request["request_id"]: self.reject_request(r)
        ).pack(side="left")

    def build_transfer_request_card(self, request):
        card = ctk.CTkFrame(
            self.cards_container,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0"
        )
        card.pack(fill="x", pady=(0, 12))

        top_row = tk.Frame(card, bg="white")
        top_row.pack(fill="x", padx=20, pady=(16, 8))

        tk.Label(
            top_row,
            text=f"{request['bar_name']} ({request['bar_id']})",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 14, "bold")
        ).pack(side="left")

        tk.Label(
            top_row,
            text="Transfer Pending",
            fg="#975a16",
            bg="#fefcbf",
            font=("Helvetica", 10),
            padx=8,
            pady=3
        ).pack(side="right")

        tk.Label(
            card,
            text=f"Current Owner: {request['current_owner_name']} ({request['current_owner_email']})",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"New Owner: {request['new_owner_name']} ({request['new_owner_email']})",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"Requested At: {request['requested_at']}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=20, pady=(0, 10))

        button_row = tk.Frame(card, bg="white")
        button_row.pack(fill="x", padx=20, pady=(0, 16))

        ctk.CTkButton(
            button_row,
            text="Approve",
            fg_color="#38a169",
            hover_color="#2f855a",
            width=120,
            command=lambda r=request["transfer_id"]: self.approve_transfer_request(r)
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            button_row,
            text="Reject",
            fg_color="#e53e3e",
            hover_color="#c53030",
            width=120,
            command=lambda r=request["transfer_id"]: self.reject_transfer_request(r)
        ).pack(side="left")

    def build_update_request_card(self, request):
        card = ctk.CTkFrame(
            self.cards_container,
            fg_color="white",
            corner_radius=14,
            border_width=1,
            border_color="#e2e8f0"
        )
        card.pack(fill="x", pady=(0, 12))

        top_row = tk.Frame(card, bg="white")
        top_row.pack(fill="x", padx=20, pady=(16, 8))

        tk.Label(
            top_row,
            text=f"{request['current_bar_name']} ({request['bar_id']})",
            fg="#2d3748",
            bg="white",
            font=("Helvetica", 14, "bold")
        ).pack(side="left")

        tk.Label(
            top_row,
            text="Update Pending",
            fg="#975a16",
            bg="#fefcbf",
            font=("Helvetica", 10),
            padx=8,
            pady=3
        ).pack(side="right")

        tk.Label(
            card,
            text=f"Owner: {request['owner_name']} ({request['owner_email']})",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"New Name: {request['new_name'] or '-'}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"New Address: {request['new_address'] or '-'}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"New Capacity: {request['new_capacity'] if request['new_capacity'] is not None else '-'}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            card,
            text=f"Reason: {request['reason'] or '-'}",
            fg="#4a5568",
            bg="white",
            font=("Helvetica", 11)
        ).pack(anchor="w", padx=20, pady=(0, 10))

        button_row = tk.Frame(card, bg="white")
        button_row.pack(fill="x", padx=20, pady=(0, 16))

        ctk.CTkButton(
            button_row,
            text="Approve",
            fg_color="#38a169",
            hover_color="#2f855a",
            width=120,
            command=lambda r=request["update_id"]: self.approve_update_request(r)
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            button_row,
            text="Reject",
            fg_color="#e53e3e",
            hover_color="#c53030",
            width=120,
            command=lambda r=request["update_id"]: self.reject_update_request(r)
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