import json
from typing import List, Dict, Callable


class DashboardModel:
    """Model: Handles data and business logic"""

    def __init__(self, data_file='barsData.json'):
        self.data_file = data_file
        self.observers: List[Callable] = []
        self.data = self.load_data()
        self.error_message = None

    def load_data(self) -> Dict:
        """Load data from JSON file"""
        try:
            with open(self.data_file, 'r') as f:
                self.error_message = None
                data = json.load(f)

                # -------------------------------
                # ADD: default crowd density field
                # -------------------------------
                for bar in data.get("bars", []):
                    if "crowd_density" not in bar:
                        bar["crowd_density"] = 0

                return data

        except FileNotFoundError:
            error_msg = f"Error: {self.data_file} not found. Please ensure the data file exists."
            print(error_msg)  # Terminal message
            self.error_message = error_msg  # Will be shown in dashboard
            return {"bars": []}

        except json.JSONDecodeError as e:
            print(f"Error decoding JSON: {e}. Using default data.")
            return {"bars": []}

    def attach(self, observer: Callable):
        """Attach an observer to be notified of changes"""
        self.observers.append(observer)

    def notify(self):
        """Notify all observers of data change"""
        for observer in self.observers:
            observer()

    def refresh_data(self):
        """Reload data from file and notify observers"""
        self.data = self.load_data()
        self.notify()

    def get_bars(self, filter_status=None) -> List[Dict]:
        """Get all bars, optionally filtered by status"""
        bars = self.data.get('bars', [])
        if filter_status:
            return [b for b in bars if b.get('status') == filter_status]
        return bars

    def get_statistics(self) -> Dict:
        """Calculate statistics from current data"""
        bars = self.get_bars()
        return {
            'total': len(bars),
            'alerts': len([b for b in bars if b.get('status') == 'alert']),
            'warnings': len([b for b in bars if b.get('status') == 'warning']),
            'normal': len([b for b in bars if b.get('status') == 'normal'])
        }

    def get_light_level_category(self, level: int) -> str:
        """Categorize light level"""
        if level < 40:
            return "Low"
        elif level < 70:
            return "Medium"
        else:
            return "High"

    def get_distance_category(self, distance: float) -> str:
        """Categorize distance"""
        if distance < 2:
            return "Critical"
        elif distance < 4:
            return "Moderate"
        else:
            return "Safe"
