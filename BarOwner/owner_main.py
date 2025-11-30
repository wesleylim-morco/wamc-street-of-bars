import os, sys, inspect, tkinter as tk

# --- Force imports from same folder ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from BarOwner.owner_model import OwnerModel
from BarOwner.owner_view import OwnerView
from BarOwner.owner_controller import OwnerController


def main():
    # Root window
    root = tk.Tk()

    # MVC components
    model = OwnerModel()
    view = OwnerView(root)

    # Diagnostics (helps find wrong imports)
    import owner_controller, owner_view
    print("\n=== Diagnostics ===")
    print("owner_view from      :", owner_view.__file__)
    print("owner_controller from:", owner_controller.__file__)
    print("OwnerController sig  :", inspect.signature(OwnerController.__init__))
    print("====================\n")

    # Controller → ONLY model + view (no SensorHub anymore)
    controller = OwnerController(model, view)

    # ---- START GUI ----
    root.mainloop()


if __name__ == "__main__":
    main()
