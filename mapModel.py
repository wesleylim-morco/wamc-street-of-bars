import random
import json
from datetime import datetime

class mapModel:
    def __init__(self, json_file='map_data.json'):
        # Load data from JSON file
        with open(json_file, 'r') as f:
            data = json.load(f)
        
        self.crowd_levels = data['crowd_levels']
        self.bars = data['bars']
        
        # Initialize dynamic properties for each bar
        for bar in self.bars:
            bar['current_occupancy'] = random.randint(0, bar['capacity'])
            bar['previous_occupancy'] = bar['current_occupancy']
            bar['last_checkin'] = datetime.now()
            bar['wait_time'] = 0
        
        self.last_update = datetime.now()
    
    def get_crowd_level(self, percentage):
        if percentage < 20:
            return 'empty'
        elif percentage < 40:
            return 'quiet'
        elif percentage < 60:
            return 'moderate'
        elif percentage < 80:
            return 'busy'
        return 'packed'
    
    def get_trend(self, current, previous):
        diff = current - previous
        if diff > 5:
            return 'up'
        if diff < -5:
            return 'down'
        return 'stable'
    
    def occupancy_percentage(self, bar):
        return (bar['current_occupancy'] / bar['capacity']) * 100
    
    def sorted_bars_by_occupancy(self):
        return sorted(
            self.bars,
            key=lambda b: b['current_occupancy'] / b['capacity'],
            reverse=True,
        )
    
    def update_bars(self):
        for bar in self.bars:
            hour = datetime.now().hour
            peak_multiplier = 1.3 if 20 <= hour <= 23 else 1.1 if 17 <= hour < 20 else 0.7
            change = (random.random() - 0.5) * 20 * peak_multiplier
            new_occupancy = max(0, min(bar['capacity'], bar['current_occupancy'] + change))
            bar['previous_occupancy'] = bar['current_occupancy']
            bar['current_occupancy'] = int(new_occupancy)
            bar['last_checkin'] = datetime.now()
            bar['wait_time'] = random.randint(0, 30) if new_occupancy > bar['capacity'] * 0.7 else 0
        
        self.last_update = datetime.now()
        return self.last_update

