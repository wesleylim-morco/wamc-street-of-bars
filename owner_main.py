import os
import sys
import tkinter as tk

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from owner_model import OwnerModel
from owner_view import OwnerView
from owner_controller import OwnerController


def main():
    root = tk.Tk()
    model = OwnerModel()
    view = OwnerView(root)
    OwnerController(model, view)
    root.mainloop()


if __name__ == "__main__":
    main()
