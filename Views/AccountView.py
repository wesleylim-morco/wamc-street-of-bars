# Base template for registration and login pages
import tkinter as tk
from tkinter import *
from PIL import Image, ImageTk

class AccountView(tk.Frame):
    def __init__(self, parent, controller):

        super().__init__(parent, bg="white")
        self.controller = controller

        self.build_background()
        # self.split_background()
        self.build_ovals()
        self.build_main_area()

        self.hide_password_image = ImageTk.PhotoImage(Image.open("Images/hide_password.png").resize((30, 30)))
        self.show_password_image = ImageTk.PhotoImage(Image.open("Images/show_password.png").resize((30, 30)))

    def build_background(self):
        self.main_frame = tk.Frame(self, bg="#ffffff")
        self.main_frame.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(
            self.main_frame,
            bg="white",
            highlightthickness=0
        )
        self.canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self.after(100, self.draw_background)

        self.main_frame.bind("<Configure>", lambda e: self.draw_background())

        
    def draw_background(self):
        self.canvas.delete("all")

        w = self.main_frame.winfo_width()
        h = self.main_frame.winfo_height()

        if w < 10 or h < 10:
            self.after(50, self.draw_background)
            return
        
        self.canvas.create_oval(
            -300, -300,
            400, 400,
            fill="#1565C0",
            outline=""
        )
        self.canvas.create_oval(
            w - 400, h - 400,
            w + 200, h + 200,
            fill="#64B5f6",
            outline=""
        )

        # "WA" text on the left side
        self.canvas.create_text(
        w * 0.26,  
        h * 0.5,   
        text="WA",
        fill="#D6ECFF",
        font=("Helvetica", 180, "bold"),
        anchor="center"
    )
    
        # "MC" text on the right side
        self.canvas.create_text(
            w * 0.73,  
            h * 0.5,   
            text="MC",
            fill="#D6ECFF",
            font=("Helvetica", 180, "bold"),
            anchor="center"
        )

    def build_main_area(self):
        self.center_container = tk.Frame(
            self.main_frame,
            bg="#FFFFFF",
            width= 600,
            height=500,
            relief="solid",
            borderwidth=1
        )
        self.center_container.place(relx=0.5, rely=0.50, anchor="center")
       

        self.title_label = tk.Label(
            self.center_container,
            bg="#ffffff",
            fg="#2196f3",
            font=("Helvetica", 18, "bold")
            )
        self.title_label.pack(pady=(0, 10))

        self.subtitle_label = tk.Label(
            self.center_container,
            bg="white",
            fg="#78909C",
            font=("Helvetica", 20, "bold")
        )
        self.subtitle_label.pack(pady=(0, 30))

# Container for Text Fields and Labels
        self.inner_container = tk.Frame(self.center_container, bg="white")
        self.inner_container.pack(pady=(0, 10))

# Both Buttons
        self.primaryButton = tk.Button(
            self.center_container,
            text="test",
            font=("Times New Roman", 14, "bold"),
            bg="#2196F3",
            fg="#ffffff",
            activebackground="#1976D2",
            activeforeground="#ffffff",
            relief="flat",
            bd=0,
            cursor="hand2",
        )
        self.primaryButton.pack(fill="x", ipady=12, pady=(10, 0))

        self.secondaryButton = tk.Button(
            self.center_container,
            text="test",
            font=("Times New Roman", 14, "bold"),
            bg="#2196F3",
            fg="#ffffff",
            activebackground="#1976D2",
            activeforeground="#ffffff",
            relief="flat",
            bd=0,
            cursor="hand2",
        )
        self.secondaryButton.pack(fill="x", ipady=12, pady=(10, 0))
        
    def clear_inner(self):
        for w in self.inner_container.winfo_children():
            w.destroy()

    def toggle_password(self):
        if self.password_entry.cget("show") == "*":
            self.password_entry.config(show="")

            try:
                self.confirm_password_entry.config(show="")
            except AttributeError:
                pass
            self.toggle_button.config(text="Hide Password", image=self.hide_password_image)
            
        else:
            self.password_entry.config(show="*")
            try: 
                self.confirm_password_entry.config(show="*")
            except AttributeError:
                pass
            self.toggle_button.config(text="Show Password", image=self.show_password_image)
            
    def split_background(self):
        pass

    def build_ovals(self):
        pass