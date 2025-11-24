import random
from datetime import datetime


class BarModel:
    def __init__(self):
        self.crowd_levels = {
            'empty': {'color': '#10b981', 'label': 'Empty', 'range': '0-20%', 'icon': '😴'},
            'quiet': {'color': '#34d399', 'label': 'Quiet', 'range': '20-40%', 'icon': '🍃'},
            'moderate': {'color': '#fbbf24', 'label': 'Moderate', 'range': '40-60%', 'icon': '👥'},
            'busy': {'color': '#fb923c', 'label': 'Busy', 'range': '60-80%', 'icon': '🔥'},
            'packed': {'color': '#ef4444', 'label': 'Packed', 'range': '80-100%', 'icon': '🚫'},
        }

        self.bars = [
            {'id': 1, 'name': "The Midnight Lounge", 'x': 0.25, 'y': 0.30, 'capacity': 150},
            {'id': 2, 'name': "Brewery District", 'x': 0.65, 'y': 0.25, 'capacity': 200},
            {'id': 3, 'name': "Neon Nights", 'x': 0.45, 'y': 0.55, 'capacity': 120},
            {'id': 4, 'name': "The Oak Tavern", 'x': 0.75, 'y': 0.65, 'capacity': 80},
            {'id': 5, 'name': "Skyline Rooftop", 'x': 0.20, 'y': 0.70, 'capacity': 100},
            {'id': 6, 'name': "Jazz Corner", 'x': 0.55, 'y': 0.40, 'capacity': 90},
            {'id': 7, 'name': "Sports Hub", 'x': 0.85, 'y': 0.45, 'capacity': 180},
            {'id': 8, 'name': "Whiskey & Rye", 'x': 0.35, 'y': 0.85, 'capacity': 70},
        ]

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
