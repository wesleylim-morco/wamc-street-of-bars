import tkinter as tk

from registerModel import AppModel
from registerController import AppController
from registerView import AppView

def main():

    window = tk.Tk()
    model = AppModel()
    view = AppView(window)
    controller = AppController(model, view)
    window.mainloop()

if __name__ == "__main__":
    main()