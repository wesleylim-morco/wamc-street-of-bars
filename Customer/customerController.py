from customerModel import customerModel
from customerView import customerView
import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from CrowdnessMap.mapMain import open_map  
import re


class customerController:
    
    
    def __init__(self, window):
        self.model = customerModel()  # Create the data model
        self.view = customerView(window)  # Create the view
        
        self.view.map_button.config(command=self.open_map_window)
       
        
        # Display all bars from the model
        self.display_bars()

        self._aqi_high_state = {}

        self.view.window.after(3000, self.monitor_air_quality)

    def display_bars(self):
        bars = self.model.get_all_bars()  # Get all bars data from model
        
        # Create a card for each bar
        for index, bar in enumerate(bars):
            self.view.create_bar_card(bar, lambda i=index: self.view_details(i))

    def view_details(self, bar_index):
        bar = self.model.get_bar(bar_index)
        if bar:
            self.view.open_details_window(bar)

    def open_map_window(self):
        open_map(self.view.window)
   

    def _extract_aqi_value(self, air_quality_field):
        """
        Extract an integer AQI value from the 'air_quality' field.

        Handles:
        - Pure numeric values: 82, 95.0
        - Strings with text: 'Good (46 AQI)', 'Moderate 81', etc.
        """
        if isinstance(air_quality_field, (int, float)):
            return int(air_quality_field)

        if isinstance(air_quality_field, str):
            match = re.search(r"(\d+)", air_quality_field)
            if match:
                return int(match.group(1))

        return None
    
    def monitor_air_quality(self):
        
        # In the future, this will read real sensor data
        bars = self.model.refresh_from_json()
        
        for index, bar in enumerate(bars):
            aqi = self._extract_aqi_value(bar.get('air_quality'))
            if aqi is not None and aqi >= 80:
                if not self._aqi_high_state.get(index, False):
                    self._aqi_high_state[index] = True
                    self.view.show_air_quality_notification(bar.get('name'), aqi)
            else:
                self._aqi_high_state[index] = False
        
        # Schedule next check
        self.view.window.after(3000, self.monitor_air_quality)

