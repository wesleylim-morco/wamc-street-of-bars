from Model.user_model import UserModel

class UserController:
    @staticmethod
    def add_user(email, username, password, role, station_id=None,
                 approval_status="pending", created_at=None, approved_at=None):
        UserModel.create_user(email, username, password, role, station_id,
                              approval_status, created_at, approved_at)

    @staticmethod
    def show_all_users():
        return UserModel.get_all_users()

    @staticmethod
    def show_user(email):
        return UserModel.get_user_by_email(email)