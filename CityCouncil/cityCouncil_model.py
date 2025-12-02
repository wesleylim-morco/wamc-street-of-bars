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
        """
        Load data from JSON file.

        This version is resilient to:
        - Different working directories (uses a base "Json Data" folder).
        - Files that contain either:
          * {"bars": [...]}  or
          * a bare list of bars  [...]
        """
        try:
            base_dir = self._json_base_dir()
            json_path = os.path.join(base_dir, self.data_file)

            with open(json_path, 'r') as f:
                data = json.load(f)

            # Normalize structure:
            # If file already has a top-level "bars" key, use it.
            if isinstance(data, dict):
                # If 'bars' key exists, ensure it's a list
                if "bars" in data and not isinstance(data["bars"], list):
                    # Attempt to correct: wrap single item or invalid data into list
                    return {"bars": data.get("bars", [])}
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
    
    def get_occupancy_category(self, occupancy: float) -> str:
        """Categorize occupancy level"""
        if occupancy < 0.4:
            return "Low"
        elif occupancy < 0.7:
            return "Medium"
        else:
            return "High"
    
    def get_noise_level_category(self, noise_level: float) -> str:
        """Categorize noise level"""
        if noise_level < 40:
            return "Low"
        elif noise_level < 70:
            return "Medium"
        else:
            return "High"
    
    def get_light_level_category(self, light_level: float) -> str:
        """Categorize light level"""
        if light_level < 40:
            return "Low"
        elif light_level < 70:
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

    def check_for_alerts(self, data):
        """
        Checks the given data for any readings that exceed safe thresholds.
        
        :param data: The list of sensor readings (e.g., from CC_barsData.json).
        :return: A list of alert dictionaries, or an empty list if none.
        """
        ALERTS_THRESHOLD = {
            "noise": 85,  # dB
            "temperature": 30 # Celsius
        }
        
        alerts = []
        for record in data:
            bar_id = record.get('id')
            bar_name = record.get('name', 'Unknown Location')
            noise = record.get('noise_level', 0)
            temp = record.get('temperature', 0)

            if noise > ALERTS_THRESHOLD["noise"]:
                alerts.append({
                    "id": f"{bar_id}_noise",
                    "location": bar_name,
                    "type": "Noise Violation",
                    "value": f"{noise} dB (>{ALERTS_THRESHOLD['noise']} dB)",
                    "acknowledged": False
                })

            if temp > ALERTS_THRESHOLD["temperature"]:
                alerts.append({
                    "id": f"{bar_id}_temp",
                    "location": bar_name,
                    "type": "Temperature Violation",
                    "value": f"{temp}°C (>{ALERTS_THRESHOLD['temperature']}°C)",
                    "acknowledged": False
                })
                
        return alerts
