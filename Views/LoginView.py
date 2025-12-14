# LoginView.py
import tkinter as tk
from tkinter import messagebox

class LoginView(tk.Frame):
    def __init__(self, master: tk.Misc, controller):
        super().__init__(master, bg="white")
        self.controller = controller

        self.email_var = tk.StringVar()
        self.password_var = tk.StringVar()

        self._return_bound = False
        self._build_ui()

    def _build_ui(self) -> None:
        # Canvas & background
        canvas = tk.Canvas(self, highlightthickness=0, bd=0)
        canvas.pack(fill="both", expand=True)

        self._canvas = canvas
        center_container = tk.Frame(canvas, bg="white", bd=0, highlightthickness=0)
        self._canvas_window = canvas.create_window(0, 0, window=center_container, anchor="center")

        def _on_configure(e):
            self._draw_background(canvas, e.width, e.height)
            canvas.coords(self._canvas_window, e.width / 2, e.height / 2)

        canvas.bind("<Configure>", _on_configure)

        # Card
        card = tk.Frame(
            center_container,
            bg="white",
            bd=0,
            highlightbackground="#E5E7EB",
            highlightthickness=1
        )
        card.pack(padx=10, pady=10)

        inner = tk.Frame(card, bg="white")
        inner.pack(padx=50, pady=40)

        # Title
        tk.Label(
            inner,
            text="Welcome Back",
            font=("Arial", 32, "bold"),
            bg="white",
            fg="#2196F3"
        ).pack(pady=(0, 10))

        tk.Label(
            inner,
            text="Log in to continue",
            font=("Arial", 12),
            bg="white",
            fg="#78909C"
        ).pack(pady=(0, 30))

        # Rounded input helper
        def rounded_input(parent, label, variable, show=None):
            tk.Label(
                parent,
                text=label,
                font=("Arial", 11, "bold"),
                bg="white",
                fg="#37474F",
                anchor="w"
            ).pack(fill="x", pady=(0, 5))

            container = tk.Frame(parent, bg="white", bd=0)
            container.pack(fill="x", pady=(0, 16))
            container.pack_propagate(False)
            container.configure(height=48)

            box = tk.Canvas(container, bg="white", highlightthickness=0, bd=0)
            box.pack(fill="both", expand=True)

            radius = 18

            def draw(event):
                box.delete("box")
                w = event.width
                h = 36
                y0 = (event.height - h) / 2
                y1 = y0 + h

                box.create_rectangle(
                    radius, y0, w - radius, y1,
                    fill="#F5F5F5", outline="", tags="box"
                )
                box.create_oval(
                    0, y0, 2 * radius, y1,
                    fill="#F5F5F5", outline="", tags="box"
                )
                box.create_oval(
                    w - 2 * radius, y0, w, y1,
                    fill="#F5F5F5", outline="", tags="box"
                )

            box.bind("<Configure>", draw)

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
                insertbackground="#2196F3"
            )
            entry.place(relx=0.06, rely=0.5, relwidth=0.88, anchor="w", height=22)

            return entry

        # Inputs
        self.email_entry = rounded_input(inner, "Email", self.email_var)
        self.password_entry = rounded_input(inner, "Password", self.password_var, show="●")

        # Login button
        login_button = tk.Button(
            inner,
            text="Login",
            font=("Arial", 14, "bold"),
            bg="#2196F3",
            fg="white",
            activebackground="#1976D2",
            relief="flat",
            bd=0,
            cursor="hand2",
            command=self._on_login_clicked
        )
        login_button.pack(fill="x", ipady=12, pady=(10, 15))

        login_button.bind("<Enter>", lambda e: login_button.config(bg="#1E88E5"))
        login_button.bind("<Leave>", lambda e: login_button.config(bg="#2196F3"))

        # Create account
        create_account_button = tk.Button(
            inner,
            text="Create Account",
            font=("Arial", 14, "bold"),
            bg="#2196F3",
            fg="white",
            activebackground="#1976D2",
            relief="flat",
            bd=0,
            cursor="hand2",
            command=self._on_create_button_clicked
        )
        create_account_button.pack(fill="x", ipady=12)

        create_account_button.bind("<Enter>", lambda e: create_account_button.config(bg="#1E88E5"))
        create_account_button.bind("<Leave>", lambda e: create_account_button.config(bg="#2196F3"))

        # Prevent stacking the Return binding
        if not self._return_bound:
            self.bind_all("<Return>", lambda _e: self._on_login_clicked())
            self._return_bound = True

    # Background
    def _draw_background(self, canvas, width, height):
        canvas.delete("background")

        canvas.create_rectangle(0, 0, width, height, fill="white", outline="", tags="background")

        size = max(width, height) * 0.8

        canvas.create_oval(
            -size * 0.5, -size * 0.5,
            size * 0.5, size * 0.5,
            fill="#1565C0", outline="", tags="background"
        )

        canvas.create_oval(
            width - size * 0.5, height - size * 0.5,
            width + size * 0.5, height + size * 0.5,
            fill="#64B5F6", outline="", tags="background"
        )

        canvas.create_text(
            width * 0.2, height / 2,
            text="WA",
            font=("Arial", int(height * 0.35), "bold"),
            fill="#E3F2FD",
            tags="background"
        )

        canvas.create_text(
            width * 0.8, height / 2,
            text="MC",
            font=("Arial", int(height * 0.35), "bold"),
            fill="#E3F2FD",
            tags="background"
        )

        canvas.tag_lower("background")

    # Controller hooks
    def _on_login_clicked(self) -> None:
        self.controller.login(
            self.email_var.get(),
            self.password_var.get()
        )

    def _on_create_button_clicked(self) -> None:
        self.controller.go_to_register()

    def show_error(self, message: str) -> None:
        messagebox.showerror("Login error", message)

    # Called by controller after view becomes visible
    def on_show(self) -> None:
        self.refresh()

    def refresh(self) -> None:
        self.email_var.set("")
        self.password_var.set("")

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

            self._draw_background(c, w, h)
            c.coords(win, w / 2, h / 2)

        self.after_idle(_redraw)
