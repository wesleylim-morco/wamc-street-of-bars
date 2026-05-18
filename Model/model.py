from Model.user_model import UserModel
from Model.bar_model import BarModel
from Model.language_model import LanguageModel
from Model.requests_model import RequestsModel


class Model:
    def __init__(self):
        self.user_model = UserModel()
        self.bar_model = BarModel()
        self.language_model = LanguageModel()
        self.requests_model = RequestsModel()

    @property
    def current_user(self):
        return self.user_model.current_user

    @property
    def bars(self):
        return self.bar_model.bars

    # ─────────────────────────────────────────────
    # User
    # ─────────────────────────────────────────────

    def authenticate(self, email: str, password: str):
        return self.user_model.authenticate(email, password)

    def create_account(
        self,
        username: str,
        email: str,
        password: str,
        confirm: str,
        role: str
    ):
        return self.user_model.create_account(
            username,
            email,
            password,
            confirm,
            role
        )

    def get_city_council_choices(self) -> list[dict]:
        return self.user_model.get_city_council_choices()

    def create_city_council_account(
        self,
        username: str,
        email: str,
        password: str,
        confirm: str,
        council_ids,
    ) -> dict:
        return self.user_model.create_city_council_account(
            username,
            email,
            password,
            confirm,
            council_ids,
        )

    # ─────────────────────────────────────────────
    # Bars
    # ─────────────────────────────────────────────

    def load_bars(self):
        return self.bar_model.load_bars()

    def get_all_districts(self):
        return self.bar_model.get_all_districts()

    def get_district_id_by_name(self, district_name: str):
        return self.bar_model.get_district_id_by_name(district_name)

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

    # ─────────────────────────────────────────────
    # Language / Translations
    # ─────────────────────────────────────────────

    def get_translation(
        self,
        lang: str,
        section: str,
        key: str,
        default: str = "",
        area: str | None = None
    ) -> str:
        return self.language_model.get(
            lang,
            section,
            key,
            default=default,
            area=area
        )

    def get_translations_section(
        self,
        lang: str,
        section: str,
        area: str | None = None
    ) -> dict:
        return self.language_model.get_section(
            lang,
            section,
            area
        )

    # ─────────────────────────────────────────────
    # Requests
    # ─────────────────────────────────────────────

    def create_bar_request(
        self,
        customer_email: str,
        bar_name: str,
        bar_address: str,
        license_type: str,
        district_id: str,
        sensors=None
    ):
        return self.requests_model.create_bar_request(
            customer_email,
            bar_name,
            bar_address,
            license_type,
            district_id,
            sensors,
        )

    def get_pending_bar_requests(self, council_email):
        return self.requests_model.get_pending_bar_requests(council_email)

    def approve_bar_request(self, request_id, reviewed_by):
        return self.requests_model.approve_bar_request(
            request_id,
            reviewed_by
        )

    def reject_bar_request(self, request_id, reviewed_by):
        return self.requests_model.reject_bar_request(
            request_id,
            reviewed_by
        )

    def create_transfer_request(
        self,
        current_owner_email,
        new_owner_email
    ):
        return self.requests_model.create_transfer_request(
            current_owner_email,
            new_owner_email
        )

    def get_pending_transfer_requests(self, council_email):
        return self.requests_model.get_pending_transfer_requests(
            council_email
        )

    def approve_transfer_request(self, transfer_id, reviewed_by):
        return self.requests_model.approve_transfer_request(
            transfer_id,
            reviewed_by
        )

    def reject_transfer_request(self, transfer_id, reviewed_by):
        return self.requests_model.reject_transfer_request(
            transfer_id,
            reviewed_by
        )

    def create_update_request(self, owner_email, bar_id=None, new_name=None, new_address=None,
                            new_capacity=None, reason=None,
                            license_type=None, sensors_to_add=None, sensors_to_remove=None):
        return self.requests_model.create_update_request(
            owner_email=owner_email,
            bar_id=bar_id,
            new_name=new_name,
            new_address=new_address,
            new_capacity=new_capacity,
            reason=reason,
            license_type=license_type,
            sensors_to_add=sensors_to_add or [],
            sensors_to_remove=sensors_to_remove or [],
        )

    def get_pending_update_requests(self, council_email):
        return self.requests_model.get_pending_update_requests(
            council_email
        )

    def approve_update_request(self, update_id, reviewed_by):
        return self.requests_model.approve_update_request(
            update_id,
            reviewed_by
        )

    def reject_update_request(self, update_id, reviewed_by):
        return self.requests_model.reject_update_request(
            update_id,
            reviewed_by
        )

    def get_owned_bars_for_delete(self, owner_email):
        return self.requests_model.get_owned_bars_for_delete(owner_email)

    def create_delete_request(self, owner_email, bar_id, reason):
        return self.requests_model.create_delete_request(owner_email, bar_id, reason)

    def get_pending_delete_requests(self, council_email):
        return self.requests_model.get_pending_delete_requests(council_email)

    def approve_delete_request(self, delete_id, reviewed_by):
        return self.requests_model.approve_delete_request(delete_id, reviewed_by)

    def reject_delete_request(self, delete_id, reviewed_by):
        return self.requests_model.reject_delete_request(delete_id, reviewed_by)

    def create_sensor_add_request(self, owner_email, sensors):
        return self.requests_model.create_sensor_add_request(
            owner_email,
            sensors
        )

    def get_pending_sensor_add_requests(self, council_email):
        return self.requests_model.get_pending_sensor_add_requests(
            council_email
        )

    def approve_sensor_add_request(
        self,
        sensor_request_id,
        reviewed_by
    ):
        return self.requests_model.approve_sensor_add_request(
            sensor_request_id,
            reviewed_by
        )

    def reject_sensor_add_request(self, sensor_request_id, reviewed_by):
        return self.requests_model.reject_sensor_add_request(sensor_request_id, reviewed_by)

    def get_report_rows(self, district: str, days: int):
        return self.bar_model.get_report_rows(district, days)

    def get_sensors_by_bar(self, bar_id: int):
        return self.bar_model.get_sensors_by_bar(bar_id)

    def get_all_sensors(self):
        return self.bar_model.get_all_sensors()

    def get_bar_sensor_data(self, bar_id):
        return self.bar_model.get_bar_sensor_data(bar_id)

    def get_police_transfer_choices(self, officer_email):
        return self.requests_model.get_police_transfer_choices(officer_email)

    def create_police_transfer_request(
        self,
        officer_email,
        source_station_id,
        target_station_id,
        reason,
    ):
        return self.requests_model.create_police_transfer_request(
            officer_email,
            source_station_id,
            target_station_id,
            reason,
        )

    def get_pending_police_transfer_requests(self, council_email):
        return self.requests_model.get_pending_police_transfer_requests(
            council_email
        )

    def approve_police_transfer_request(self, police_transfer_id, reviewed_by):
        return self.requests_model.approve_police_transfer_request(
            police_transfer_id,
            reviewed_by,
        )

    def reject_police_transfer_request(self, police_transfer_id, reviewed_by):
        return self.requests_model.reject_police_transfer_request(
            police_transfer_id,
            reviewed_by,
        )

    # ─────────────────────────────────────────────
    # Police
    # ─────────────────────────────────────────────

    def get_police_stats(self) -> dict:
        return self.bar_model.get_police_stats()

    def get_police_cameras(self) -> list[dict]:
        return self.bar_model.get_police_cameras()

    def get_active_alerts(self) -> list[dict]:
        return self.bar_model.get_active_alerts()
