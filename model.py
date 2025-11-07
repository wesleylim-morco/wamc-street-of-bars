"""
Model: Handles data and business logic
File: model.py
"""
import json
from typing import List, Dict, Callable


class DashboardModel:
    """Model: Handles data and business logic"""
    
    def __init__(self, data_file='sensor_data.json'):
        self.data_file = data_file
        self.observers: List[Callable] = []
        self.data = self.load_data()
    
    def load_data(self) -> Dict:
        """Load data from JSON file"""
        try:
            with open(self.data_file, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"Warning: {self.data_file} not found. Using default data.")
            # Default data if file doesn't exist
            return {
                "bars": [
                    {
                        "name": "The Neon Lounge",
                        "address": "Street of Bars #12",
                        "light_level": 82,
                        "distance": 2.3,
                        "status": "warning"
                    },
                    {
                        "name": "Purple Haze Bar",
                        "address": "Street of Bars #15",
                        "light_level": 42,
                        "distance": 4.1,
                        "status": "warning"
                    },
                    {
                        "name": "Golden Hour Pub",
                        "address": "Street of Bars #8",
                        "light_level": 95,
                        "distance": 1.8,
                        "status": "normal"
                    },
                    {
                        "name": "Midnight Blues",
                        "address": "Street of Bars #23",
                        "light_level": 25,
                        "distance": 3.5,
                        "status": "alert"
                    },
                    {
                        "name": "Sunset Tavern",
                        "address": "Street of Bars #19",
                        "light_level": 78,
                        "distance": 2.9,
                        "status": "normal"
                    }
                ]
            }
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