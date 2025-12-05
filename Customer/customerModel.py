import json  # Import json library to read JSON files
import os

class customerModel:
    
    
    def __init__(self):
        # Load bars data from JSON file
        self.bars = self.load_bars_from_json()

    def _json_base_dir(self):
        here = os.path.dirname(os.path.abspath(__file__))
        return os.path.abspath(os.path.join(here, "..", "Json Data"))
    
    def load_bars_from_json(self):
        """Read the bars data from test_bars.json file"""
        try:
            json_dir = self._json_base_dir()
            json_path = os.path.join(json_dir, "test_bars.json")

            with open(json_path, 'r', encoding='utf-8') as file:
                data = json.load(file)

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


    def get_all_bars(self):
        """Return all bars"""
        return self.bars
    
    def refresh_from_json(self):
        """
        Placeholder for live sensor integration.

        In the future:
        - Read each sensor
        - Update self.bars[i]['air_quality'] with the new value
        - Optionally update other metrics

        For now, it simply returns the current bars array.
        """
        return self.bars
    
    def get_bar(self, index):
        """Return a specific bar by index (0, 1, 2, ...)"""
        if index < len(self.bars):
            return self.bars[index]
        return None
    
    def add_bar(self, bar_data):
        """Add a new bar to the list
        bar_data: dictionary with bar information"""
        self.bars.append(bar_data)
        # Save to JSON file
        self.save_bars_to_json()
    
    def update_bar(self, index, bar_data):
        """Update an existing bar
        index: which bar to update (0, 1, 2, ...)
        bar_data: new bar information"""
        if index < len(self.bars):
            self.bars[index] = bar_data
            # Save to JSON file
            self.save_bars_to_json()
    
    def delete_bar(self, index):
        """Delete a bar
        index: which bar to delete (0, 1, 2, ...)"""
        if index < len(self.bars):
            self.bars.pop(index)
            # Save to JSON file
            self.save_bars_to_json()
    
    def save_bars_to_json(self):
        """Save the current bars data back to JSON file"""
        try:
            json_dir = self._json_base_dir()
            os.makedirs(json_dir, exist_ok=True)
            json_path = os.path.join(json_dir, "bars_data.json")

            with open(json_path, 'w', encoding='utf-8') as file:
                data = {'bars': self.bars}
                json.dump(data, file, indent=2, ensure_ascii=False)
            print("Data saved successfully!")
        except Exception as e:
            print(f"Error saving data: {e}")
