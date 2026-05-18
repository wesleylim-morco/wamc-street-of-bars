import tkinter as tk
import customtkinter as ctk
from tkinter import messagebox

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

ROLE_LABELS = {
    "officer":      "Officer",
    "bar_owner":    "Bar Owner",
    "city_council": "City Council",
    "customer":     "Customer",
}

ROLE_COLORS = {
    "officer":      ("#0C447C", "#E6F1FB"),
    "bar_owner":    ("#633806", "#FAEEDA"),
    "city_council": ("#27500A", "#EAF3DE"),
    "customer":     ("#4a5568", "#f0f4f8"),
}


class MessageView(tk.Frame):
    """
    A self-contained messaging panel designed to be embedded inside
    any role dashboard's main_container.

    Usage:
        panel = MessageView(parent, controller=self.controller, on_close=self.rebuild_dashboard)
        panel.pack(fill="both", expand=True)
    """

    def __init__(self, parent, controller, on_close=None):
        super().__init__(parent, bg="#f0f4f8")
        self.controller = controller
        self.on_close = on_close

        self._current_tab = "inbox"
        self._selected_msg = None
        self._inbox: list[dict] = []
        self._sent: list[dict] = []

        self._build()
        self._load_messages()

    def _t(self, key: str, default: str = "") -> str:
        try:
            return self.controller.t("messages", key, default=default)
        except Exception:
            return default

    def _role_label(self, role: str) -> str:
        key = f"role_{(role or '').strip().lower()}"
        default = ROLE_LABELS.get(role, role.replace("_", " ").title())
        return self._t(key, default=default)

    # --------------------------------------------------
    # Layout
    # --------------------------------------------------

    def _build(self):
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)

        self._build_sidebar()
        self._build_detail_area()

    def _build_sidebar(self):
        sidebar = ctk.CTkFrame(
            self,
            fg_color="white",
            corner_radius=12,
            border_width=1,
            border_color="#e2e8f0",
            width=260
        )
        sidebar.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        sidebar.grid_propagate(False)
        sidebar.grid_rowconfigure(2, weight=1)
        sidebar.grid_columnconfigure(0, weight=1)

        # Header row
        hdr = tk.Frame(sidebar, bg="white")
        hdr.grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 8))

        tk.Label(
            hdr, text=self._t("title", default="Messages"),
            fg="#2d3748", bg="white",
            font=("Helvetica", 13, "bold")
        ).pack(side="left")

        ctk.CTkButton(
            hdr,
            text=self._t("compose", default="+ Compose"),
            fg_color="#378ADD",
            hover_color="#2b6cb0",
            text_color="white",
            corner_radius=8,
            height=30,
            font=("Helvetica", 11),
            command=self._show_compose
        ).pack(side="right")

        # Tab row
        tab_row = tk.Frame(sidebar, bg="white")
        tab_row.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 6))

        self._tab_inbox_btn = ctk.CTkButton(
            tab_row,
            text=self._t("inbox_tab", default="Inbox"),
            fg_color="#4da6ff",
            hover_color="#3d96ef",
            text_color="white",
            corner_radius=20,
            height=28,
            width=90,
            border_width=1,
            border_color="#4da6ff",
            font=("Helvetica", 11),
            command=lambda: self._switch_tab("inbox")
        )
        self._tab_inbox_btn.pack(side="left", padx=(0, 6))

        self._tab_sent_btn = ctk.CTkButton(
            tab_row,
            text=self._t("sent_tab", default="Sent"),
            fg_color="#f0f4f8",
            hover_color="#e2e8f0",
            text_color="#718096",
            corner_radius=20,
            height=28,
            width=90,
            border_width=1,
            border_color="#cbd5e0",
            font=("Helvetica", 11),
            command=lambda: self._switch_tab("sent")
        )
        self._tab_sent_btn.pack(side="left")

        # Scrollable message list
        list_wrap = tk.Frame(sidebar, bg="white")
        list_wrap.grid(row=2, column=0, sticky="nsew")
        list_wrap.grid_rowconfigure(0, weight=1)
        list_wrap.grid_columnconfigure(0, weight=1)

        list_canvas = tk.Canvas(list_wrap, bg="white", highlightthickness=0)
        list_canvas.grid(row=0, column=0, sticky="nsew")

        list_scroll = tk.Scrollbar(list_wrap, orient="vertical", command=list_canvas.yview)
        list_scroll.grid(row=0, column=1, sticky="ns")
        list_canvas.configure(yscrollcommand=list_scroll.set)

        self._msg_list_frame = tk.Frame(list_canvas, bg="white")
        _win = list_canvas.create_window((0, 0), window=self._msg_list_frame, anchor="nw")

        def _on_list_configure(e):
            list_canvas.configure(scrollregion=list_canvas.bbox("all"))

        def _on_canvas_configure(e):
            list_canvas.itemconfig(_win, width=e.width)

        self._msg_list_frame.bind("<Configure>", _on_list_configure)
        list_canvas.bind("<Configure>", _on_canvas_configure)

        # Back button
        footer = tk.Frame(sidebar, bg="white")
        footer.grid(row=3, column=0, sticky="ew", padx=14, pady=(6, 14))

        ctk.CTkButton(
            footer,
            text=self._t("back_to_dashboard", default="← Back to Dashboard"),
            fg_color="#f0f4f8",
            hover_color="#e2e8f0",
            text_color="#4a5568",
            corner_radius=8,
            height=30,
            border_width=1,
            border_color="#e2e8f0",
            font=("Helvetica", 11),
            command=self._close
        ).pack(fill="x")

    def _build_detail_area(self):
        self._detail_frame = ctk.CTkFrame(
            self,
            fg_color="white",
            corner_radius=12,
            border_width=1,
            border_color="#e2e8f0"
        )
        self._detail_frame.grid(row=0, column=1, sticky="nsew")
        self._detail_frame.grid_rowconfigure(0, weight=1)
        self._detail_frame.grid_columnconfigure(0, weight=1)

        self._show_empty_detail()

    # --------------------------------------------------
    # Data loading
    # --------------------------------------------------

    def _load_messages(self):
        self._inbox = self.controller.get_inbox()
        self._sent = self.controller.get_sent_messages()
        self._render_list()

    # --------------------------------------------------
    # Tab switching
    # --------------------------------------------------

    def _switch_tab(self, tab: str):
        self._current_tab = tab
        self._selected_msg = None

        if tab == "inbox":
            self._tab_inbox_btn.configure(
                fg_color="#4da6ff", text_color="white", border_color="#4da6ff"
            )
            self._tab_sent_btn.configure(
                fg_color="#f0f4f8", text_color="#718096", border_color="#cbd5e0"
            )
        else:
            self._tab_sent_btn.configure(
                fg_color="#4da6ff", text_color="white", border_color="#4da6ff"
            )
            self._tab_inbox_btn.configure(
                fg_color="#f0f4f8", text_color="#718096", border_color="#cbd5e0"
            )

        self._render_list()
        self._show_empty_detail()

    # --------------------------------------------------
    # Message list rendering
    # --------------------------------------------------

    def _render_list(self):
        for w in self._msg_list_frame.winfo_children():
            w.destroy()

        messages = self._inbox if self._current_tab == "inbox" else self._sent

        if not messages:
            tk.Label(
                self._msg_list_frame,
                text=self._t("no_messages", default="No messages yet."),
                fg="#a0aec0", bg="white",
                font=("Helvetica", 11)
            ).pack(pady=20, padx=14)
            return

        for msg in messages:
            self._build_msg_row(msg)

    def _build_msg_row(self, msg: dict):
        is_unread = not msg["is_read"] and self._current_tab == "inbox"
        is_selected = (
            self._selected_msg is not None
            and self._selected_msg["message_id"] == msg["message_id"]
        )

        bg = "#E6F1FB" if is_selected else "white"

        row = tk.Frame(self._msg_list_frame, bg=bg, cursor="hand2")
        row.pack(fill="x")

        # Unread indicator bar
        indicator = tk.Frame(row, bg="#378ADD" if is_unread else bg, width=3)
        indicator.pack(side="left", fill="y")

        inner = tk.Frame(row, bg=bg)
        inner.pack(side="left", fill="both", expand=True, padx=10, pady=10)

        # Top row: role badge + time + delete button
        top = tk.Frame(inner, bg=bg)
        top.pack(fill="x")

        role = msg.get("counterpart_role", "")
        role_label = self._role_label(role)
        role_fg, role_bg = ROLE_COLORS.get(role, ("#4a5568", "#f0f4f8"))

        tk.Label(
            top, text=role_label,
            fg=role_fg, bg=role_bg,
            font=("Helvetica", 9),
            padx=6, pady=1
        ).pack(side="left")

        # Delete button — small ✕ on the right of each row
        delete_btn = tk.Label(
            top,
            text="✕",
            fg="#a0aec0",
            bg=bg,
            font=("Helvetica", 10),
            cursor="hand2"
        )
        delete_btn.pack(side="right", padx=(4, 0))
        delete_btn.bind("<Button-1>", lambda e, m=msg: self._confirm_delete(m))

        tk.Label(
            top,
            text=msg.get("timestamp", "")[-5:],
            fg="#a0aec0", bg=bg,
            font=("Helvetica", 9)
        ).pack(side="right")

        # Sender/receiver name
        name_weight = "bold" if is_unread else "normal"
        tk.Label(
            inner,
            text=msg.get("counterpart_name", msg.get("counterpart_email", "")),
            fg="#2d3748", bg=bg,
            font=("Helvetica", 11, name_weight)
        ).pack(anchor="w", pady=(3, 0))

        # Subject
        tk.Label(
            inner,
            text=msg.get("subject", ""),
            fg="#4a5568" if is_unread else "#718096",
            bg=bg,
            font=("Helvetica", 10, "bold" if is_unread else "normal")
        ).pack(anchor="w")

        # Preview
        preview = msg.get("body", "").replace("\n", " ")[:55] + "…"
        tk.Label(
            inner,
            text=preview,
            fg="#a0aec0", bg=bg,
            font=("Helvetica", 9)
        ).pack(anchor="w")

        tk.Frame(self._msg_list_frame, bg="#e2e8f0", height=1).pack(fill="x")

        # Bind click to open — exclude delete button
        for widget in [row, inner, indicator] + inner.winfo_children() + top.winfo_children():
            if widget is not delete_btn:
                widget.bind("<Button-1>", lambda e, m=msg: self._open_message(m))

    # --------------------------------------------------
    # Delete
    # --------------------------------------------------

    def _confirm_delete(self, msg: dict):
        subject = msg.get("subject", "this message")
        confirmed = messagebox.askyesno(
            self._t("delete_message_title", default="Delete Message"),
            self._t(
                "delete_message_confirm",
                default="Are you sure you want to delete:\n\"{subject}\"?\n\nThis cannot be undone.",
            ).format(subject=subject)
        )
        if confirmed:
            self._delete_message(msg)

    def _delete_message(self, msg: dict):
        result = self.controller.delete_message(msg["message_id"])

        if result.get("ok"):
            # If the deleted message is currently open, clear the detail panel
            if (self._selected_msg is not None
                    and self._selected_msg["message_id"] == msg["message_id"]):
                self._selected_msg = None
                self._show_empty_detail()

            self._load_messages()
            self.controller.update_inbox_badge() if hasattr(self.controller, "update_inbox_badge") else None
        else:
            messagebox.showerror(
                self._t("error_title", default="Error"),
                self._t("could_not_delete", default="Could not delete: {error}").format(
                    error=result.get("error", self._t("unknown_error", default="Unknown error"))
                )
            )

    # --------------------------------------------------
    # Detail panel
    # --------------------------------------------------

    def _show_empty_detail(self):
        for w in self._detail_frame.winfo_children():
            w.destroy()

        tk.Label(
            self._detail_frame,
            text=self._t("select_message", default="Select a message to read"),
            fg="#a0aec0", bg="white",
            font=("Helvetica", 12)
        ).place(relx=0.5, rely=0.5, anchor="center")

    def _open_message(self, msg: dict):
        self._selected_msg = msg

        if not msg["is_read"] and self._current_tab == "inbox":
            self.controller.mark_message_read(msg["message_id"])
            msg["is_read"] = True

        self._render_list()
        self._show_message_detail(msg)

    def _show_message_detail(self, msg: dict):
        for w in self._detail_frame.winfo_children():
            w.destroy()

        self._detail_frame.grid_rowconfigure(0, weight=1)
        self._detail_frame.grid_rowconfigure(1, weight=0)
        self._detail_frame.grid_columnconfigure(0, weight=1)

        # --- Scrollable message body ---
        body_wrap = tk.Frame(self._detail_frame, bg="white")
        body_wrap.grid(row=0, column=0, sticky="nsew")
        body_wrap.grid_rowconfigure(0, weight=1)
        body_wrap.grid_columnconfigure(0, weight=1)

        body_canvas = tk.Canvas(body_wrap, bg="white", highlightthickness=0)
        body_canvas.grid(row=0, column=0, sticky="nsew")

        body_scroll = tk.Scrollbar(body_wrap, orient="vertical", command=body_canvas.yview)
        body_scroll.grid(row=0, column=1, sticky="ns")
        body_canvas.configure(yscrollcommand=body_scroll.set)

        body_inner = tk.Frame(body_canvas, bg="white")
        _bwin = body_canvas.create_window((0, 0), window=body_inner, anchor="nw")

        def _bconfigure(e):
            body_canvas.configure(scrollregion=body_canvas.bbox("all"))

        def _bcanvas(e):
            body_canvas.itemconfig(_bwin, width=e.width)

        body_inner.bind("<Configure>", _bconfigure)
        body_canvas.bind("<Configure>", _bcanvas)

        # Subject + delete button in header
        subj_row = tk.Frame(body_inner, bg="white")
        subj_row.pack(fill="x", padx=20, pady=(18, 4))

        tk.Label(
            subj_row,
            text=msg.get("subject", ""),
            fg="#2d3748", bg="white",
            font=("Helvetica", 14, "bold"),
            wraplength=360,
            justify="left"
        ).pack(side="left", anchor="w")

        ctk.CTkButton(
            subj_row,
            text=self._t("delete", default="🗑  Delete"),
            fg_color="#fff0f0",
            hover_color="#fecaca",
            text_color="#e53e3e",
            corner_radius=8,
            height=28,
            border_width=1,
            border_color="#fecaca",
            font=("Helvetica", 10),
            command=lambda: self._confirm_delete(msg)
        ).pack(side="right", anchor="n")

        # Meta
        role = msg.get("counterpart_role", "")
        role_label = self._role_label(role)
        role_fg, role_bg = ROLE_COLORS.get(role, ("#4a5568", "#f0f4f8"))
        direction = self._t("to_label", default="To") if self._current_tab == "sent" else self._t("from_label", default="From")

        meta_row = tk.Frame(body_inner, bg="white")
        meta_row.pack(anchor="w", padx=20, pady=(0, 4))

        tk.Label(
            meta_row,
            text=f"{direction}: {msg.get('counterpart_name', msg.get('counterpart_email', ''))}",
            fg="#718096", bg="white",
            font=("Helvetica", 10)
        ).pack(side="left")

        tk.Label(
            meta_row,
            text=f"  [{role_label}]",
            fg=role_fg, bg=role_bg,
            font=("Helvetica", 9),
            padx=5
        ).pack(side="left", padx=(6, 0))

        tk.Label(
            body_inner,
            text=msg.get("timestamp", ""),
            fg="#a0aec0", bg="white",
            font=("Helvetica", 9)
        ).pack(anchor="w", padx=20, pady=(0, 10))

        tk.Frame(body_inner, bg="#e2e8f0", height=1).pack(fill="x", padx=20, pady=(0, 14))

        tk.Label(
            body_inner,
            text=msg.get("body", ""),
            fg="#2d3748", bg="white",
            font=("Helvetica", 11),
            wraplength=420,
            justify="left"
        ).pack(anchor="w", padx=20, pady=(0, 20))

        # --- Reply box (inbox only) ---
        if self._current_tab == "inbox":
            self._build_reply_box(msg)

    def _build_reply_box(self, original_msg: dict):
        reply_frame = tk.Frame(self._detail_frame, bg="white")
        reply_frame.grid(row=1, column=0, sticky="ew")

        tk.Frame(reply_frame, bg="#e2e8f0", height=1).pack(fill="x")

        inner = tk.Frame(reply_frame, bg="white")
        inner.pack(fill="x", padx=20, pady=12)

        tk.Label(
            inner,
            text=self._t("reply_to", default="Reply to {name}").format(name=original_msg.get('counterpart_name', '')),
            fg="#718096", bg="white",
            font=("Helvetica", 10)
        ).pack(anchor="w", pady=(0, 6))

        reply_text = tk.Text(
            inner,
            height=4,
            font=("Helvetica", 11),
            fg="#2d3748",
            bg="#f8fafc",
            relief="solid",
            borderwidth=1,
            padx=10,
            pady=8,
            wrap="word"
        )
        reply_text.pack(fill="x")

        btn_row = tk.Frame(inner, bg="white")
        btn_row.pack(fill="x", pady=(8, 0))

        ctk.CTkButton(
            btn_row,
            text=self._t("send_reply", default="Send Reply"),
            fg_color="#378ADD",
            hover_color="#2b6cb0",
            text_color="white",
            corner_radius=8,
            height=32,
            font=("Helvetica", 11),
            command=lambda: self._send_reply(original_msg, reply_text)
        ).pack(side="right")

    def _send_reply(self, original_msg: dict, reply_text: tk.Text):
        body = reply_text.get("1.0", "end").strip()
        if not body:
            messagebox.showwarning(
                self._t("empty_reply_title", default="Empty reply"),
                self._t("empty_reply_message", default="Please write a message before sending.")
            )
            return

        subject = original_msg.get("subject", "")
        if not subject.startswith("RE: "):
            subject = f"RE: {subject}"

        result = self.controller.send_message(
            receiver_email=original_msg["counterpart_email"],
            subject=subject,
            body=body
        )

        if result.get("ok"):
            reply_text.delete("1.0", "end")
            messagebox.showinfo(
                self._t("sent_title", default="Sent"),
                self._t("reply_sent", default="Reply sent successfully.")
            )
            self._load_messages()
        else:
            messagebox.showerror(
                self._t("error_title", default="Error"),
                self._t("could_not_send", default="Could not send: {error}").format(
                    error=result.get("error", self._t("unknown_error", default="Unknown error"))
                )
            )

    # --------------------------------------------------
    # Compose
    # --------------------------------------------------

    def _show_compose(self):
        self._selected_msg = None
        self._render_list()

        for w in self._detail_frame.winfo_children():
            w.destroy()

        self._detail_frame.grid_rowconfigure(0, weight=1)
        self._detail_frame.grid_columnconfigure(0, weight=1)

        compose_canvas = tk.Canvas(self._detail_frame, bg="white", highlightthickness=0)
        compose_canvas.grid(row=0, column=0, sticky="nsew")

        compose_scroll = tk.Scrollbar(
            self._detail_frame,
            orient="vertical",
            command=compose_canvas.yview,
        )
        compose_scroll.grid(row=0, column=1, sticky="ns")
        compose_canvas.configure(yscrollcommand=compose_scroll.set)

        compose_outer = tk.Frame(compose_canvas, bg="white")
        compose_window = compose_canvas.create_window((0, 0), window=compose_outer, anchor="nw")

        compose_outer.bind(
            "<Configure>",
            lambda e: compose_canvas.configure(scrollregion=compose_canvas.bbox("all")),
        )
        compose_canvas.bind(
            "<Configure>",
            lambda e: compose_canvas.itemconfig(compose_window, width=e.width),
        )

        compose_wrap = tk.Frame(compose_outer, bg="white")
        compose_wrap.pack(fill="both", expand=True, padx=20, pady=16)
        compose_wrap.grid_columnconfigure(1, weight=1)

        tk.Label(
            compose_wrap,
            text=self._t("new_message", default="New Message"),
            fg="#2d3748", bg="white",
            font=("Helvetica", 13, "bold")
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 14))

        # To dropdown
        tk.Label(
            compose_wrap,
            text=self._t("to_label", default="To"),
            fg="#718096", bg="white",
            font=("Helvetica", 11)
        ).grid(row=1, column=0, sticky="w", padx=(0, 12), pady=(0, 10))

        recipients = self.controller.get_message_recipients()

        if not recipients:
            tk.Label(
                compose_wrap,
                text=self._t("no_recipients", default="No eligible recipients available."),
                fg="#a0aec0", bg="white",
                font=("Helvetica", 11)
            ).grid(row=1, column=1, sticky="w")
            return

        recipient_labels = [r["label"] for r in recipients]
        recipient_emails = [r["email"] for r in recipients]

        to_var = tk.StringVar(value=recipient_labels[0])

        to_dropdown = ctk.CTkOptionMenu(
            compose_wrap,
            variable=to_var,
            values=recipient_labels,
            fg_color="white",
            button_color="#e2e8f0",
            button_hover_color="#cbd5e0",
            text_color="#2d3748",
            dropdown_fg_color="white",
            dropdown_text_color="#2d3748",
            dropdown_hover_color="#f0f4f8",
            corner_radius=8,
            width=320
        )
        to_dropdown.grid(row=1, column=1, sticky="w", pady=(0, 10))

        # Subject
        tk.Label(
            compose_wrap,
            text=self._t("subject_label", default="Subject"),
            fg="#718096", bg="white",
            font=("Helvetica", 11)
        ).grid(row=2, column=0, sticky="w", padx=(0, 12), pady=(0, 10))

        subject_var = tk.StringVar()
        subject_entry = ctk.CTkEntry(
            compose_wrap,
            textvariable=subject_var,
            placeholder_text=self._t("subject_placeholder", default="e.g. Overcrowding alert - BAR01"),
            fg_color="white",
            border_color="#e2e8f0",
            text_color="#2d3748",
            width=320,
            height=36
        )
        subject_entry.grid(row=2, column=1, sticky="w", pady=(0, 10))

        # Message body
        tk.Label(
            compose_wrap,
            text=self._t("message_label", default="Message"),
            fg="#718096", bg="white",
            font=("Helvetica", 11)
        ).grid(row=3, column=0, sticky="nw", padx=(0, 12), pady=(4, 0))

        body_text = tk.Text(
            compose_wrap,
            height=7,
            font=("Helvetica", 11),
            fg="#2d3748",
            bg="#f8fafc",
            relief="solid",
            borderwidth=1,
            padx=10,
            pady=8,
            wrap="word"
        )
        body_text.grid(row=3, column=1, sticky="ew", pady=(0, 14))

        # Buttons
        btn_row = tk.Frame(compose_wrap, bg="white")
        btn_row.grid(row=4, column=0, columnspan=2, sticky="e")

        ctk.CTkButton(
            btn_row,
            text=self._t("cancel", default="Cancel"),
            fg_color="#f0f4f8",
            hover_color="#e2e8f0",
            text_color="#4a5568",
            corner_radius=8,
            height=32,
            border_width=1,
            border_color="#e2e8f0",
            font=("Helvetica", 11),
            command=self._show_empty_detail
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            btn_row,
            text=self._t("send_message", default="Send Message"),
            fg_color="#378ADD",
            hover_color="#2b6cb0",
            text_color="white",
            corner_radius=8,
            height=32,
            font=("Helvetica", 11),
            command=lambda: self._send_new_message(
                recipient_emails[recipient_labels.index(to_var.get())],
                subject_var.get(),
                body_text
            )
        ).pack(side="left")

    def _send_new_message(self, receiver_email: str, subject: str, body_text: tk.Text):
        subject = subject.strip()
        body = body_text.get("1.0", "end").strip()

        if not subject:
            messagebox.showwarning(
                self._t("missing_subject_title", default="Missing subject"),
                self._t("missing_subject_message", default="Please add a subject.")
            )
            return
        if not body:
            messagebox.showwarning(
                self._t("empty_message_title", default="Empty message"),
                self._t("empty_message_message", default="Please write a message.")
            )
            return

        result = self.controller.send_message(receiver_email, subject, body)

        if result.get("ok"):
            messagebox.showinfo(
                self._t("sent_title", default="Sent"),
                self._t("message_sent", default="Message sent successfully.")
            )
            self._load_messages()
            self._show_empty_detail()
        else:
            messagebox.showerror(
                self._t("error_title", default="Error"),
                self._t("could_not_send", default="Could not send: {error}").format(
                    error=result.get("error", self._t("unknown_error", default="Unknown error"))
                )
            )

    def _close(self):
        if self.on_close:
            self.on_close()
