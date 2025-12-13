import json
import os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "sensor_log.json")


class DataSaver:
    def __init__(self, filename="sensor_log.json"):
        
        self.filename = filename or DATA_FILE

        # Create file if it does not exist
        if not os.path.exists(self.filename):
            with open(self.filename, "w") as f:
                json.dump([], f, indent=4)

    def save(self, data: dict):
        """Append new sensor data to the JSON log file."""
        # Add timestamp
        entry = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            **data
        }

        # Load existing log
        try:
            with open(self.filename, "r") as f:
                logs = json.load(f)
        except Exception:
            logs = []

        # Add new entry
        logs.append(entry)

        # Save new log
        with open(self.filename, "w") as f:
            json.dump(logs, f, indent=4)
