from customerModel import customerModel
from customerView import customerView
import re


class customerController:
    #This class manages the interaction between Model and View
    
    def __init__(self, window):
        self.model = customerModel()  # Create the data model
        self.view = customerView(window)  # Create the view
        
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
            """
            Periodically pull (simulated) live data from the model,
            check air quality for each bar, and send a notification
            only when the AQI crosses the threshold (80) from below.
            """

            # In the future, this will read real sensor data
            bars = self.model.refresh_from_sensors()

            ALERT_THRESHOLD = 80

            for bar in bars:
                bar_name = bar.get("name", "Unknown bar")
                raw_aqi = bar.get("air_quality")
                aqi_value = self._extract_aqi_value(raw_aqi)

                if aqi_value is None:
                    continue

                # Last known "high/low" state for this bar
                was_high = self._aqi_high_state.get(bar_name, False)
                is_high = aqi_value >= ALERT_THRESHOLD

                # Trigger alert only on transition from low -> high
                if is_high and not was_high:
                    self.view.show_air_quality_alert(bar_name, aqi_value)

                # Persist current state
                self._aqi_high_state[bar_name] = is_high

            # Re-schedule the next check (simulate continuous sensor updates)
            self.view.window.after(3000, self.monitor_air_quality)
