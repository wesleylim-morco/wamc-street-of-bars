# RegisterView.py
import tkinter as tk
from tkinter import messagebox, OptionMenu

class RegisterView(tk.Frame):
    def __init__(self, master: tk.Misc, controller):
        super().__init__(master, bg="white")
        self.controller = controller
        self.name_var = tk.StringVar()
        self.email_var = tk.StringVar()
        self.password_var = tk.StringVar()
        self.confirmPwd_var = tk.StringVar()
        self.role_var = tk.StringVar(value="Select Role")
        self._on_submit = None
        self._on_field_change = None
        self._return_bound = False
        self.build_ui()

    def build_ui(self) -> None:
        # Main container with scrolling capability
        main_container = tk.Frame(self, bg="white")
        main_container.pack(fill="both", expand=True)
        
        # Canvas for background
        canvas = tk.Canvas(main_container, highlightthickness=0, bd=0)
        canvas.pack(fill="both", expand=True)
        
        # Scrollbar
        scrollbar = tk.Scrollbar(main_container, orient="vertical", command=canvas.yview)
        scrollbar.pack(side="right", fill="y")
        canvas.configure(yscrollcommand=scrollbar.set)

        self._canvas = canvas
        
        # Scrollable frame
        scroll_frame = tk.Frame(canvas, bg="white", bd=0, highlightthickness=0)
        self._scroll_window = canvas.create_window(0, 0, window=scroll_frame, anchor="n")
        
        # Center container
        center_container = tk.Frame(scroll_frame, bg="white", bd=0, highlightthickness=0)
        center_container.pack(expand=True, pady=30)

        def _on_configure(e):
            # Draw background
            self.draw_split_background(canvas, e.width, e.height)
            # Center the scroll window horizontally
            canvas.itemconfig(self._scroll_window, width=e.width)
            # Update scroll region
            canvas.configure(scrollregion=canvas.bbox("all"))

        canvas.bind("<Configure>", _on_configure)
        scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        
        # Enable mousewheel scrolling
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(int(-1*(e.delta/120)), "units"))

        card = tk.Frame(center_container, bg="white", bd=0, highlightthickness=0, relief="flat")
        card.pack()

        inner_container = tk.Frame(card, bg="white", bd=0, highlightthickness=0)
        inner_container.pack(padx=40, pady=30)

        # Title
        title = tk.Label(
            inner_container,
            text="Create Account",
            font=("Arial", 26, "bold"),
            bg="white",
            fg="#2196F3"
        )
        title.pack(pady=(0, 8))

        subtitle = tk.Label(
            inner_container,
            text="Join us to discover the Best Bars",
            font=("Arial", 11),
            bg="white",
            fg="#78909C"
        )
        subtitle.pack(pady=(0, 20))

        def rounded_input(parent, label_text, variable, show=None):
            tk.Label(
                parent,
                text=label_text,
                font=("Arial", 10, "bold"),
                bg="white",
                fg="#37474F",
                anchor="w"
            ).pack(fill="x", pady=(0, 4))

            container = tk.Frame(parent, bg="white", bd=0, highlightthickness=0)
            container.pack(fill="x", pady=(0, 8))
            container.pack_propagate(False)
            container.configure(height=40)

            canvas_box = tk.Canvas(
                container,
                bg="white",
                highlightthickness=0,
                bd=0
            )
            canvas_box.pack(fill="both", expand=True)

            radius = 16

            def draw_rounded(event):
                canvas_box.delete("box")
                w = event.width
                h = 32
                r = radius
                y0 = (event.height - h) / 2
                y1 = y0 + h

                canvas_box.create_rectangle(
                    r, y0, w - r, y1,
                    fill="#F5F5F5", outline="", tags="box"
                )
                canvas_box.create_oval(
                    0, y0, 2 * r, y1,
                    fill="#F5F5F5", outline="", tags="box"
                )
                canvas_box.create_oval(
                    w - 2 * r, y0, w, y1,
                    fill="#F5F5F5", outline="", tags="box"
                )

            canvas_box.bind("<Configure>", draw_rounded)

            entry = tk.Entry(
                container,
                textvariable=variable,
                font=("Arial", 11),
                bg="#F5F5F5",
                fg="#263238",
                relief="flat",
                bd=0,
                show=show,
                highlightthickness=0,
                highlightbackground="#F5F5F5",
                highlightcolor="#F5F5F5",
                insertbackground="#2196F3"
            )
            entry.place(relx=0.06, rely=0.5, relwidth=0.88, anchor="w", height=20)

            return entry

        self.nameEntry = rounded_input(inner_container, "Username", self.name_var)
        self.name_error = tk.Label(inner_container, text="", fg="#f44336", bg="white", font=("Arial", 8))
        self.name_error.pack(fill="x", pady=(0, 6))

        self.emailEntry = rounded_input(inner_container, "Email", self.email_var)
        self.email_error = tk.Label(inner_container, text="", fg="#f44336", bg="white", font=("Arial", 8))
        self.email_error.pack(fill="x", pady=(0, 6))

        self.passwordEntry = rounded_input(inner_container, "Password", self.password_var, show="●")
        self.password_error = tk.Label(inner_container, text="", fg="#f44336", bg="white", font=("Arial", 8))
        self.password_error.pack(fill="x", pady=(0, 6))

        self.confirmPasswordEntry = rounded_input(inner_container, "Confirm Password", self.confirmPwd_var, show="●")
        self.confirm_error = tk.Label(inner_container, text="", fg="#f44336", bg="white", font=("Arial", 8))
        self.confirm_error.pack(fill="x", pady=(0, 6))

        role_label = tk.Label(
            inner_container,
            text="Role",
            font=("Arial", 10, "bold"),
            bg="white",
            fg="#37474F",
            anchor="w"
        )
        role_label.pack(fill="x", pady=(0, 4))

        role_frame = tk.Frame(
            inner_container,
            bg="#F5F5F5",
            bd=0,
            highlightthickness=0
        )
        role_frame.pack(fill="x", pady=(0, 8))

        self.roleChoice = OptionMenu(
            role_frame,
            self.role_var,
            "Customer",
            "Bar Owner",
            "Police Officer",
            "City Council"
        )
        self.roleChoice.config(
            font=("Arial", 11),
            bg="#F5F5F5",
            fg="#263238",
            activebackground="#E3F2FD",
            activeforeground="#1976D2",
            relief="flat",
            bd=0,
            highlightthickness=0,
            width=28,
            anchor="w"
        )
        self.roleChoice["menu"].config(
            font=("Arial", 10),
            bg="white",
            fg="#263238",
            activebackground="#E3F2FD",
            activeforeground="#1976D2"
        )
        self.roleChoice.pack(fill="x", padx=10, pady=6)

        self.message_label = tk.Label(
            inner_container,
            text="",
            fg="#f44336",
            bg="white",
            font=("Arial", 9, "bold")
        )
        self.message_label.pack(pady=(0, 8))

        self.createBtn = tk.Button(
            inner_container,
            text="Create Account",
            font=("Arial", 12, "bold"),
            bg="#2196F3",
            fg="white",
            activebackground="#1976D2",
            activeforeground="white",
            relief="flat",
            bd=0,
            cursor="hand2",
            command=self._on_submit_click
        )
        self.createBtn.pack(fill="x", ipady=10, pady=(8, 0))

        self.createBtn.bind("<Enter>", lambda e: self.createBtn.config(bg="#1E88E5"))
        self.createBtn.bind("<Leave>", lambda e: self.createBtn.config(bg="#2196F3"))

        self.loginBtn = tk.Button(
            inner_container,
            text="Login",
            font=("Arial", 12, "bold"),
            bg="#2196F3",
            fg="white",
            activebackground="#1976D2",
            activeforeground="white",
            relief="flat",
            bd=0,
            cursor="hand2",
            command=self._on_login_button_clicked
        )
        self.loginBtn.pack(fill="x", ipady=10, pady=(8, 0))

        self.loginBtn.bind("<Enter>", lambda e: self.loginBtn.config(bg="#1E88E5"))
        self.loginBtn.bind("<Leave>", lambda e: self.loginBtn.config(bg="#2196F3"))

        # Prevent stacking the Return binding
        if not self._return_bound:
            self.bind_all("<Return>", lambda _e: self._on_submit_click())
            self._return_bound = True

    def draw_split_background(self, canvas, width, height):
        canvas.delete("background")

        canvas.create_rectangle(
            0, 0, width, height,
            fill="white", outline="",
            tags="background"
        )

        circle_size = max(width, height) * 0.8

        canvas.create_oval(
            -circle_size * 0.5,
            -circle_size * 0.5,
            circle_size * 0.5,
            circle_size * 0.5,
            fill="#1565C0",
            outline="",
            tags="background"
        )

        canvas.create_oval(
            width - circle_size * 0.5,
            height - circle_size * 0.5,
            width + circle_size * 0.5,
            height + circle_size * 0.5,
            fill="#64B5F6",
            outline="",
            tags="background"
        )

        canvas.create_text(
            width * 0.18,
            height / 2,
            text="WA",
            font=("Arial", int(height * 0.38), "bold"),
            fill="#E3F2FD",
            tags="background"
        )

        canvas.create_text(
            width * 0.82,
            height / 2,
            text="MC",
            font=("Arial", int(height * 0.38), "bold"),
            fill="#E3F2FD",
            tags="background"
        )

        canvas.tag_lower("background")

    def set_handlers(self, on_submit, on_field_change):
        self._on_submit = on_submit
        self._on_field_change = on_field_change

    def on_show(self) -> None:
        self.refresh()

    def refresh(self) -> None:
        self.name_var.set("")
        self.email_var.set("")
        self.password_var.set("")
        self.confirmPwd_var.set("")
        self.role_var.set("Select Role")
        self.show_errors({}, None)

        try:
            self.nameEntry.bind("<KeyRelease>", self._on_any_field_change)
            self.emailEntry.bind("<KeyRelease>", self._on_any_field_change)
            self.passwordEntry.bind("<KeyRelease>", self._on_any_field_change)
            self.confirmPasswordEntry.bind("<KeyRelease>", self._on_any_field_change)
        except Exception:
            pass

        def _redraw():
            c = getattr(self, "_canvas", None)
            win = getattr(self, "_canvas_window", None)
            if not c or not win:
                return

            self.update_idletasks()
            w = c.winfo_width()
            h = c.winfo_height()
            if w <= 1 or h <= 1:
                self.after(10, _redraw)
                return

            self.draw_split_background(c, w, h)
            # Update scroll region
            c.configure(scrollregion=c.bbox("all"))

        self.after_idle(_redraw)

    def get_form_data(self):
        return {
            "name": self.name_var.get(),
            "email": self.email_var.get(),
            "password": self.password_var.get(),
            "confirm": self.confirmPwd_var.get(),
            "role": self.role_var.get()
        }

    def show_errors(self, field_errors: dict, form_error: str | None):
        self.email_error.config(text="")
        self.password_error.config(text="")
        self.confirm_error.config(text="")
        self.name_error.config(text="")
        self.message_label.config(text="")

        if "email" in field_errors:
            self.email_error.config(text=field_errors["email"])
        if "password" in field_errors:
            self.password_error.config(text=field_errors["password"])
        if "confirm" in field_errors:
            self.confirm_error.config(text=field_errors["confirm"])

        extra = []
        if "name" in field_errors:
            self.name_error.config(text=field_errors["name"])
        if "role" in field_errors:
            extra.append(field_errors["role"])
        if extra:
            self.message_label.config(text="; ".join(extra), fg="#f44336")
        if form_error:
            self.message_label.config(text=form_error, fg="#f44336")

    def _on_submit_click(self):
        if self._on_submit:
            self._on_submit()

    def _on_any_field_change(self, _event):
        if self._on_field_change:
            self._on_field_change()

    def _on_login_button_clicked(self) -> None:
        self.controller.go_to_login()