import random
import json
import os
from datetime import datetime

class mapModel:

    def _json_base_dir(self):
        here = os.path.dirname(os.path.abspath(__file__))
        return os.path.abspath(os.path.join(here, "..", "Json Data"))

    def __init__(self, json_file='map_data.json'):
        # Load data from JSON file
        # Call the loader methods (was assigning method objects)
        self.bars = self.load_bars_from_json()
        self.crowd_levels = self.load_crowd_levels_from_json()

        # Initialize dynamic properties for each bar
        for bar in self.bars:
            bar['current_occupancy'] = random.randint(0, bar.get('capacity', 100))
            bar['previous_occupancy'] = bar['current_occupancy']
            bar['last_checkin'] = datetime.now()
            bar['wait_time'] = 0

        self.last_update = datetime.now()

    def load_crowd_levels_from_json(self):
        try:
            json_dir = self._json_base_dir()
            json_path = os.path.join(json_dir, "map_data.json")

            with open(json_path, 'r', encoding='utf-8') as file:
                data = json.load(file)

            return data.get('crowd_levels', {})

        except FileNotFoundError:
            print("JSON file not found.")
            return {}
        except json.JSONDecodeError:
            print("Error decoding JSON file.")
            return {}
        except Exception as e:
            print(f"Unexpected error loading JSON: {e}")
            return {}

    def load_bars_from_json(self):
        try:
            json_dir = self._json_base_dir()
            json_path = os.path.join(json_dir, "map_data.json")

            with open(json_path, 'r', encoding='utf-8') as file:
                data = json.load(file)

            # return list of bars (fixed accidental extra/incorrect return)
            return data.get('bars', [])

        except FileNotFoundError:
            print("JSON file not found.")
            return []
        except json.JSONDecodeError:
            print("Error decoding JSON file.")
            return []
        except Exception as e:
            print(f"Unexpected error loading JSON: {e}")
            return []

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

