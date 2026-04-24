from Model.user_model import UserModel
from Model.bar_model import BarModel


class Model:
    def __init__(self):
        self.user_model = UserModel()
        self.bar_model = BarModel()

    @property
    def current_user(self):
        return self.user_model.current_user

    @property
    def bars(self):
        return self.bar_model.bars

    def authenticate(self, email: str, password: str):
        return self.user_model.authenticate(email, password)

    def create_account(self, username: str, email: str, password: str, confirm: str, role: str):
        return self.user_model.create_account(username, email, password, confirm, role)

    def load_bars(self):
        return self.bar_model.load_bars()

    def get_all_districts(self):
        return self.bar_model.get_all_districts()

    def get_report_rows(self, district: str, days: int):
        return self.bar_model.get_report_rows(district, days)

    def get_all_sensors(self):
        return self.bar_model.get_all_sensors()

    def get_bar_sensor_data(self, bar_id):
        return self.bar_model.get_bar_sensor_data(bar_id)

    def get_bar_by_owner(self, email: str):
        return self.bar_model.get_bar_by_owner(email)

    def get_bars_for_map(self):
        return self.bar_model.get_bars_for_map()

    def get_police_stats(self, districts=None) -> dict:
        return self.bar_model.get_police_stats(districts)

    def get_police_cameras(self, districts=None) -> list[dict]:
        return self.bar_model.get_police_cameras(districts)

    def get_active_alerts(self, districts=None) -> list[dict]:
        return self.bar_model.get_active_alerts(districts)
