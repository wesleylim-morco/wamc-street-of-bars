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

    def test_density():
        controller.update_crowd_density("Main Entrance", 90)

    root.after(200, test_density)

    root.mainloop()


if __name__ == "__main__":
    main()