import tkinter as tk
from model import SurveillanceModel
from view import SurveillanceView
from controller import SurveillanceController


def main():
    root = tk.Tk()

    # Create MVC components
    model = SurveillanceModel()
    view = SurveillanceView(root)
    controller = SurveillanceController(model, view)

    root.mainloop()


if __name__ == "__main__":
    main()