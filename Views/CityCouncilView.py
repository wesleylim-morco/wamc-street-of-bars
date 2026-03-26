import tkinter as tk
from Views.BaseView import BaseView

class CityCouncilView(BaseView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)

        print("City Council Loaded")

        self.sub_role_label.config(text="Smart City")
        self.role_label.config(text="City Council")
        self.subtitle_label.config(text="Monitor occupancy and lighting levels across all registered venues")

        self.clear_main()

        self.build_top_actions()

        #Crating button for requests

    def build_top_actions(self):
        actions_frame = tk.Frame(self.main_container, bg="#f7fafc")
        actions_frame.pack(fill="x", pady=(10, 0), padx=20)

        right_frame = tk.Frame(actions_frame, bg="#f7fafc")
        right_frame.pack(side="right")

        requests_btn = tk.Button(
            right_frame,
            text="Incoming Requests",
            bg="#4A90E2",
            fg="white",
            font=("Helvetica", 11, "bold"),
            relief="flat",
            padx=14,
            pady=8,
            command=self.open_requests_popup
        )
        requests_btn.pack(side="left", padx=(0, 10))

    #Pop up for requets button
    def open_requests_popup(self):
        popup = tk.Toplevel(self)
        popup.title("Incoming Requests")
        popup.geometry("800x500")
        popup.configure(bg="white")

        tk.Label(
            popup,
            text="Incoming Bar Creation Requests",
            bg="white",
            fg="#2d3748",
            font=("Helvetica", 15, "bold")
        ).pack(anchor="w", padx=20, pady=(20, 10))

        requests = self.controller.model.load_bar_requests()

        if not requests:
            tk.Label(
                popup,
                text="No incoming requests found.",
                bg="white",
                fg="#718096",
                font=("Helvetica", 11)
            ).pack(anchor="w", padx=20, pady=20)
            return

        canvas = tk.Canvas(popup, bg="white", highlightthickness=0)
        scrollbar = tk.Scrollbar(popup, orient="vertical", command=canvas.yview)
        scroll_frame = tk.Frame(canvas, bg="white")

        scroll_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True, padx=(20, 0), pady=(0, 20))
        scrollbar.pack(side="right", fill="y", padx=(0, 20), pady=(0, 20))

        for request in requests:
            self.build_request_card(scroll_frame, request)

    #Build Requests

    def build_request_card(self, parent, request):
        card = tk.Frame(
            parent,
            bg="white",
            relief="solid",
            borderwidth=1
        )
        card.pack(fill="x", padx=10, pady=10)

        tk.Label(
            card,
            text=request.get("bar_name", "Unnamed Bar"),
            bg="white",
            fg="#2d3748",
            font=("Helvetica", 13, "bold")
        ).pack(anchor="w", padx=15, pady=(12, 4))

        tk.Label(
            card,
            text=f"District: {request.get('district', '')}",
            bg="white",
            fg="#4a5568",
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=15)

        tk.Label(
            card,
            text=f"Requested By: {request.get('requested_by', '')}",
            bg="white",
            fg="#4a5568",
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=15)

        tk.Label(
            card,
            text=f"Status: {request.get('status', '')}",
            bg="white",
            fg="#4a5568",
            font=("Helvetica", 10, "bold")
        ).pack(anchor="w", padx=15, pady=(0, 6))

        tk.Label(
            card,
            text=f"Description: {request.get('description', '')}",
            bg="white",
            fg="#718096",
            justify="left",
            wraplength=700,
            font=("Helvetica", 10)
        ).pack(anchor="w", padx=15, pady=(0, 12))

        buttons_frame = tk.Frame(card, bg="white")
        buttons_frame.pack(anchor="e", padx=15, pady=(0, 12))

        approve_btn = tk.Button(
            buttons_frame,
            text="Approve",
            bg="#38a169",
            fg="white",
            font=("Helvetica", 10, "bold"),
            relief="flat",
            padx=12,
            pady=6,
            command=lambda r=request: self.approve_request(r)
        )
        approve_btn.pack(side="left", padx=(0, 8))

        reject_btn = tk.Button(
            buttons_frame,
            text="Reject",
            bg="#e53e3e",
            fg="white",
            font=("Helvetica", 10, "bold"),
            relief="flat",
            padx=12,
            pady=6,
            command=lambda r=request: self.reject_request(r)
        )
        reject_btn.pack(side="left")

    def approve_request(self, request):
        request_id = request.get("id")

        success_status = self.controller.model.update_request_status(request_id, "Approved")
        success_bar = self.controller.model.add_bar_from_request(request)

        if success_status and success_bar:
            print("Approved successfully")
        else:
            print("Error approving request")

    def reject_request(self, request):
        request_id = request.get("id")

        success = self.controller.model.update_request_status(request_id, "Rejected")

        if success:
            print("Rejected successfully")
        else:
            print("Error rejecting request")