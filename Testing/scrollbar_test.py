from tkinter import *

root = Tk()
root.geometry("1300x800")
 
w = Label(root, text ='GeeksForGeeks',
          font = "50") 
w.pack()
 
scroll_bar = Scrollbar(root)

scroll_bar.pack(side = RIGHT,
                fill = Y )
 
mylist = Listbox(
    root,   
    yscrollcommand = scroll_bar.set)

info_box = Frame(
    root,
    bg="white",
    width=320,
    borderwidth=1
    )
info_box.pack(side="right", fill="y")

title = Label(
    info_box,
    text="Understanding the Data",
    fg="#2d3748",
    bg="white"
    )
title.pack(anchor="w", padx=20, pady=(25, 20))

# Info Item 1
item_1 = Frame(
    info_box,
    bg="white",
    )
item_1.pack(fill="x", padx=20, pady=(0, 20))

icon_label = Label(
    item_1,
    text="👥",
    bg="white"
    )
icon_label.pack(side="left", padx=(0, 10))

text_frame = Frame(
    item_1,
    bg="white",
)
text_frame.pack(side="left", fill="x", expand=True)

title_label = Label(
    text_frame,
    text="Traffic Flow",
    fg="#2d3748",
    bg="white",
)
title_label.pack(anchor="w")

desc_label = Label(
    text_frame,
    text="Distance proxy from sensors indicates \ncrowd density",
    fg="#a0aec0",
    bg="white",
    justify="left",
)
desc_label.pack(anchor="w")

# Info Item 2
item_2 = Frame(
    info_box,
    bg="white",
    )
item_2.pack(fill="x", padx=20, pady=(0, 20))

icon_label_2 = Label(
    item_2,
    text="🌿",
    bg="white"
    )
icon_label_2.pack(side="left", padx=(0, 10))

text_frame_2 = Frame(
    item_2,
    bg="white",
)
text_frame_2.pack(side="left", fill="x", expand=True)

title_label_2 = Label(
    text_frame_2,
    text="Air Quality Index",
    fg="#2d3748",
    bg="white",
)
title_label_2.pack(anchor="w")

desc_label_2 = Label(
    text_frame_2,
    text="0-50 Good, 51-100, Moderate, 100+ Poor",
    fg="#a0aec0",
    bg="white",
    justify="left",
)
desc_label_2.pack(anchor="w")
 
for line in range(1, 120):
    mylist.insert(END, "Geeks " + str(line))

mylist.pack( side = LEFT, fill = BOTH )

scroll_bar.config( command = mylist.yview )
 
root.mainloop()