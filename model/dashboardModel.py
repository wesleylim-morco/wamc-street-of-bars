import json
from typing import List, Dict, Callable
from datetime import datetime

class DashboardModel:
    """Model: Handles data storage and business logic"""
    
    def __init__(self, data_file: str):
        self.data_file = data_file
        self.observers: List[Callable] = []
        self.bars_data: List[Dict] = []
        self.refresh_data()
    
    def attach(self, observer: Callable):
        """Attach an observer to the model"""
        self.observers.append(observer)
    
    def notify(self):
        """Notify all observers of changes"""
        for observer in self.observers:
            observer()
    
    def refresh_data(self):
        """Refresh data from file"""
        try:
            with open(self.data_file, 'r') as f:
                self.bars_data = json.load(f)
            self.notify()
        except FileNotFoundError:
            # If file doesn't exist, initialize with empty data
            self.bars_data = []
            self.notify()
    
    def get_bars(self, filter_status: str = None) -> List[Dict]:
        """Get bars data with optional filtering"""
        if not filter_status or filter_status == 'all':
            return self.bars_data
        return [bar for bar in self.bars_data if bar['status'] == filter_status]
    
    def get_statistics(self) -> Dict:
        """Calculate current statistics"""
        total = len(self.bars_data)
        alerts = len([bar for bar in self.bars_data if bar['status'] == 'alert'])
        warnings = len([bar for bar in self.bars_data if bar['status'] == 'warning'])
        
        return {
            'total': total,
            'alerts': alerts,
            'warnings': warnings,
            'normal': total - alerts - warnings,
            'last_update': datetime.now().strftime("%H:%M:%S")
        }