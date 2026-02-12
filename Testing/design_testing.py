from tkinter import *

root = Tk()
root.title("DESIGN")
root.geometry("1300x800")

left_side = Canvas(
    root,
    width=650,
    height=800,
    bg="white"
    )
left_side.pack(side="left")

# Draw a blue oval with a red outline
left_side.create_oval(0, 0, 500, 500, outline="", fill="#1565C0", width=3)

right_side = Canvas(
    root,
    height=800,
    width=650,
    bg="#000000"
)
right_side.pack(side="right")

right_side.create_oval(650, 650, 300, 300, outline="", fill="#1565C0", width=3)

root.mainloop()   