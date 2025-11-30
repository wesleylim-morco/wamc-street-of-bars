from CrowdnessMap.mapModel import mapModel
from CrowdnessMap.mapView import MapView


class MapController:
    UPDATE_INTERVAL_MS = 120000

    def __init__(self, root):
        self.root = root
        self.model = mapModel()
        self.view = MapView(root, self.model)

        self.model.update_bars()
        self.view.update_last_update_label(self.model.last_update)
        self.view.refresh()
        self.root.after(self.UPDATE_INTERVAL_MS, self.update_crowdedness)

    def update_crowdedness(self):
        self.model.update_bars()
        self.view.update_last_update_label(self.model.last_update)
        self.view.refresh()
        self.root.after(self.UPDATE_INTERVAL_MS, self.update_crowdedness)