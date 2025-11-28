import json  # Import json library to read JSON files

class customerModel:
    
    
    def __init__(self):
        # Load bars data from JSON file
        self.bars = self.load_bars_from_json()
    
    def load_bars_from_json(self):
        """Read the bars data from bars_data.json file"""
        try:
            # Open the JSON file
            with open('test_bars.json', 'r', encoding='utf-8') as file:
                # Read and parse the JSON data
                data = json.load(file)
                # Return the list of bars
                return data['bars']
        except FileNotFoundError:
            # If file doesn't exist, show error and return empty list
            print("Error: bars_data.json file not found!")
            return []
        except json.JSONDecodeError:
            # If JSON file has errors, show message and return empty list
            print("Error: Invalid JSON format in bars_data.json!")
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
            # Open file for writing
            with open('bars_data.json', 'w', encoding='utf-8') as file:
                # Create dictionary with bars list
                data = {'bars': self.bars}
                # Write to file with nice formatting (indent=2)
                json.dump(data, file, indent=2, ensure_ascii=False)
            print("Data saved successfully!")
        except Exception as e:
            print(f"Error saving data: {e}")