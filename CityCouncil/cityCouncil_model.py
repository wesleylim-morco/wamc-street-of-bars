import json, os
from typing import List, Dict, Callable


class DashboardModel:
    """Model: Handles data and business logic"""

    def _json_base_dir(self):
        here = os.path.dirname(os.path.abspath(__file__))
        return os.path.abspath(os.path.join(here, "..", "Json Data"))
    
    def __init__(self, data_file='barsData.json'):
        self.data_file = data_file
        self.observers: List[Callable] = []
        self.data = self.load_data()        # load a dict with 'bars' key
        self.error_message = None

    def load_data(self) -> Dict:
        """Load JSON file and always return a dict containing 'bars' key."""
        try:
            json_dir = self._json_base_dir()
            json_path = os.path.join(json_dir, "CC_barsData.json")

            with open(json_path, 'r', encoding='utf-8') as file:
                data = json.load(file)

            # Ensure we always return a dict with 'bars'
            if isinstance(data, dict):
                return {"bars": data.get("bars", [])} if "bars" in data else {"bars": [] if not data else data}
            # If file contains a list of bars, wrap it
            if isinstance(data, list):
                return {"bars": data}

            return {"bars": []}
        except FileNotFoundError:
            error_msg = f"JSON file not found: {json_path}"
            print(error_msg)
            self.error_message = error_msg
            return {"bars": []}
        except json.JSONDecodeError as e:
            error_msg = f"Error decoding JSON: {e}"
            print(error_msg)
            self.error_message = error_msg
            return {"bars": []}
        except Exception as e:
            error_msg = f"Unexpected error loading JSON: {e}"
            print(error_msg)
            self.error_message = error_msg
            return {"bars": []}
    
    def load_bars_data_from_json(self):
        """Backward-compatible helper: return the list of bars."""
        return self.data.get('bars', [])
    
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