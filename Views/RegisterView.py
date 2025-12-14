import tkinter as tk
from tkinter import messagebox, StringVar, OptionMenu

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
        self.build_ui()
    
    def build_ui(self) -> None:
        # Canvas background
        canvas = tk.Canvas(self, highlightthickness=0, bd=0)
        canvas.pack(fill="both", expand=True)
        canvas.bind("<Configure>", lambda e: self.draw_split_background(canvas, e.width, e.height))
        
        # Center container
        center_container = tk.Frame(canvas, bg="white", bd=0, highlightthickness=0)
        canvas_window = canvas.create_window(0, 0, window=center_container, anchor="center")
        
        def update_window_position(event):
            canvas.coords(canvas_window, event.width / 2, event.height / 2)
        canvas.bind("<Configure>", lambda e: [self.draw_split_background(canvas, e.width, e.height), update_window_position(e)])
        
        card = tk.Frame(center_container, bg="white", bd=0, highlightthickness=0, relief="flat")
        card.pack()
        
        inner_container = tk.Frame(card, bg="white", bd=0, highlightthickness=0)
        inner_container.pack(padx=50, pady=40)
        
        # Title
        title = tk.Label(
            inner_container,
            text="Create Account",
            font=("Arial", 32, "bold"),
            bg="white",
            fg="#2196F3"
        )
        title.pack(pady=(0, 10))
        
        subtitle = tk.Label(
            inner_container,
            text="Join us to discover the Best Bars",
            font=("Arial", 12),
            bg="white",
            fg="#78909C"
        )
        subtitle.pack(pady=(0, 30))

        def rounded_input(parent, label_text, variable, show=None):
            # Label
            tk.Label(
                parent,
                text=label_text,
                font=("Arial", 11, "bold"),
                bg="white",
                fg="#37474F",
                anchor="w"
            ).pack(fill="x", pady=(0, 5))

            # Container
            container = tk.Frame(parent, bg="white", bd=0, highlightthickness=0)
            container.pack(fill="x", pady=(0, 15))
            container.pack_propagate(False)
            container.configure(height=48)

            canvas_box = tk.Canvas(
                container,
                bg="white",
                highlightthickness=0,
                bd=0
            )
            canvas_box.pack(fill="both", expand=True)

            radius = 18

            def draw_rounded(event):
                canvas_box.delete("box")
                w = event.width
                h = 36
                r = radius
                y0 = (event.height - h) / 2
                y1 = y0 + h
                # center rectangle
                canvas_box.create_rectangle(
                    r, y0, w - r, y1,
                    fill="#F5F5F5", outline="", tags="box"
                )
                # left circle
                canvas_box.create_oval(
                    0, y0, 2 * r, y1,
                    fill="#F5F5F5", outline="", tags="box"
                )
                # right circle
                canvas_box.create_oval(
                    w - 2 * r, y0, w, y1,
                    fill="#F5F5F5", outline="", tags="box"
                )

            canvas_box.bind("<Configure>", draw_rounded)

           
            entry = tk.Entry(
                container,
                textvariable=variable,
                font=("Arial", 13),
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
            # place slightly inside to look nice
            entry.place(relx=0.06, rely=0.5, relwidth=0.88, anchor="w", height=22)

            return entry

        
        self.nameEntry = rounded_input(inner_container, "Username", self.name_var)
        self.name_error = tk.Label(inner_container, text="", fg="#f44336", bg="white", font=("Arial", 9))
        self.name_error.pack(fill="x", pady=(0, 10))

        
        self.emailEntry = rounded_input(inner_container, "Email", self.email_var)
        self.email_error = tk.Label(inner_container, text="", fg="#f44336", bg="white", font=("Arial", 9))
        self.email_error.pack(fill="x", pady=(0, 10))

        
        self.passwordEntry = rounded_input(inner_container, "Password", self.password_var, show="●")
        self.password_error = tk.Label(inner_container, text="", fg="#f44336", bg="white", font=("Arial", 9))
        self.password_error.pack(fill="x", pady=(0, 10))

        
        self.confirmPasswordEntry = rounded_input(inner_container, "Confirm Password", self.confirmPwd_var, show="●")
        self.confirm_error = tk.Label(inner_container, text="", fg="#f44336", bg="white", font=("Arial", 9))
        self.confirm_error.pack(fill="x", pady=(0, 10))
        
        role_label = tk.Label(
            inner_container, 
            text="Role", 
            font=("Arial", 11, "bold"),
            bg="white",
            fg="#37474F",
            anchor="w"
        )
        role_label.pack(fill="x", pady=(0, 5))
        
        role_frame = tk.Frame(
            inner_container,
            bg="#F5F5F5",
            bd=0,
            highlightthickness=0
        )
        role_frame.pack(fill="x", pady=(0, 15))
        
        self.roleChoice = OptionMenu(
            role_frame,
            self.role_var,
            "Customer",
            "Bar Owner",
            "Police Officer",
            "City Council"
        )
        self.roleChoice.config(
            font=("Arial", 12),
            bg="#F5F5F5",
            fg="#263238",
            activebackground="#E3F2FD",
            activeforeground="#1976D2",
            relief="flat",
            bd=0,
            highlightthickness=0,
            width=30,
            anchor="w"
        )
        self.roleChoice["menu"].config(
            font=("Arial", 11),
            bg="white",
            fg="#263238",
            activebackground="#E3F2FD",
            activeforeground="#1976D2"
        )
        self.roleChoice.pack(fill="x", padx=14, pady=10)
        
        # Form-level error message
        self.message_label = tk.Label(
            inner_container, 
            text="", 
            fg="#f44336", 
            bg="white",
            font=("Arial", 10, "bold")
        )
        self.message_label.pack(pady=(0, 15))
        
        # Create Account Button
        self.createBtn = tk.Button(
            inner_container,
            text="Create Account",
            font=("Arial", 14, "bold"),
            bg="#2196F3",
            fg="white",
            activebackground="#1976D2",
            activeforeground="white",
            relief="flat",
            bd=0,
            cursor="hand2",
            command=self._on_submit_click
        )
        self.createBtn.pack(fill="x", ipady=12, pady=(10, 0))

        self.createBtn.bind("<Enter>", lambda e: self.createBtn.config(bg="#1E88E5"))
        self.createBtn.bind("<Leave>", lambda e: self.createBtn.config(bg="#2196F3"))

        # Login Button
        self.loginBtn = tk.Button(
            inner_container,
            text="Login",
            font=("Arial", 14, "bold"),
            bg="#2196F3",
            fg="white",
            activebackground="#1976D2",
            activeforeground="white",
            relief="flat",
            bd=0,
            cursor="hand2",
            command=self._on_login_button_clicked
        )
        self.loginBtn.pack(fill="x", ipady=12, pady=(10, 0))

        self.loginBtn.bind("<Enter>", lambda e: self.loginBtn.config(bg="#1E88E5"))
        self.loginBtn.bind("<Leave>", lambda e: self.loginBtn.config(bg="#2196F3"))
        
        self.bind_all("<Return>", lambda _e: self._on_submit_click())
    
    def draw_split_background(self, canvas, width, height):
        canvas.delete("background")

        # Base white
        canvas.create_rectangle(
            0, 0, width, height,
            fill="white", outline="",
            tags="background"
        )

        circle_size = max(width, height) * 0.8

        # Left dark blue circle
        canvas.create_oval(
            -circle_size * 0.5,
            -circle_size * 0.5,
            circle_size * 0.5,
            circle_size * 0.5,
            fill="#1565C0",
            outline="",
            tags="background"
        )

        # Right light blue circle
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

        
    def _on_register_clicked(self) -> None:
        self._on_submit_click()
        
    def set_handlers(self, on_submit, on_field_change):
        self._on_submit = on_submit
        self._on_field_change = on_field_change

    def refresh(self) -> None:
        self.name_var.set("")
        self.email_var.set("")
        self.password_var.set("")
        self.confirmPwd_var.set("")
        self.role_var.set("Select Role")
        self.show_errors({}, None)

        # Bind change handlers so controller can validate live
        try:
            self.nameEntry.bind("<KeyRelease>", self._on_any_field_change)
            self.emailEntry.bind("<KeyRelease>", self._on_any_field_change)
            self.passwordEntry.bind("<KeyRelease>", self._on_any_field_change)
            self.confirmPasswordEntry.bind("<KeyRelease>", self._on_any_field_change)
        except Exception:
            pass
    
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
        # name or role errors don't have dedicated labels so show them in the form message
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