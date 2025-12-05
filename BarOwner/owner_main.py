import tkinter as tk
import os
import sys

# Ensure project root is on sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from BarOwner.owner_model import OwnerModel
from BarOwner.owner_view import OwnerView
from BarOwner.owner_controller import OwnerController


def main():
    root = tk.Tk()

    model = OwnerModel()
    view = OwnerView(root)
    controller = OwnerController(model, view)

    root.mainloop()


if __name__ == "__main__":
    main()
