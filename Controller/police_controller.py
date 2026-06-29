from Model.police_model import PoliceModel


class PoliceController:


    def __init__(self, model: PoliceModel):
        self.model = model

    def get_cameras(self) -> list[dict]:
        return self.model.load_cameras()

    def take_picture(self, camera_id: str, frame_path: str) -> dict:
        return self.model.save_capture(camera_id, frame_path)

    def get_captures(self, limit: int = 20) -> list[dict]:
        return self.model.load_captures(limit)
