import tkinter as tk
from police_model import SurveillanceModel
from police_view import SurveillanceView
from police_controller import SurveillanceController


def main():
    root = tk.Tk()

    # Create MVC components
    model = SurveillanceModel()
    view = SurveillanceView(root)
    controller = SurveillanceController(model, view)

    root.mainloop()


if __name__ == "__main__":
    main()