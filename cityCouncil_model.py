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
                return json.load(f)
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
        
    #Sprint 3: Alerts function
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