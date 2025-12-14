import json
import os
from datetime import datetime

# CHANGED: define a single absolute path to avoid duplicate JSON files
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "bars_all"".json")


class DataSaver:
    def __init__(self, filename=None):
        # CHANGED: always use the absolute DATA_FILE unless explicitly overridden
        self.filename = filename or DATA_FILE

        if not os.path.exists(self.filename):
            with open(self.filename, "w", encoding="utf-8") as f:
                json.dump([], f, indent=4)

    def save(self, data: dict):
        entry = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            **data
        }

        try:
            with open(self.filename, "r", encoding="utf-8") as f:
                logs = json.load(f)
        except Exception:
            logs = []

        logs.append(entry)

        with open(self.filename, "w", encoding="utf-8") as f:
            json.dump(logs, f, indent=4)
