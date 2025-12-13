import tkinter as tk

from Controller.app_controller import AppController


def main() -> None:
    root = tk.Tk()
    root.title("WAMC Application")
    root.geometry("1300x800")

    controller = AppController(root)
    controller.start()

    root.mainloop()


if __name__ == "__main__":
    main()
