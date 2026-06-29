from Model.police_model import PoliceModel


class PoliceController:
    """Controller operations used by the Police dashboard."""

    def __init__(self, model: PoliceModel):
        self.model = model

    def get_cameras(self) -> list[dict]:
        return self.model.load_cameras()
