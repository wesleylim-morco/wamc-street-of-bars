# app.py

from loginModel import AuthModel
from loginController import LoginController
from loginView import AppView

def main():
    view = AppView()
    model = AuthModel()
    LoginController(model, view)
    if hasattr(view, "run"):
        view.run()

if __name__ == "__main__":
    main()
