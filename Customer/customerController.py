from customerModel import customerModel
from customerView import customerView


class customerController:
    #This class manages the interaction between Model and View
    
    def __init__(self, window):
        self.model = customerModel()  # Create the data model
        self.view = customerView(window)  # Create the view
        
        # Display all bars from the model
        self.display_bars()
    
    def display_bars(self):
        bars = self.model.get_all_bars()  # Get all bars data from model
        
        # Create a card for each bar
        for index, bar in enumerate(bars):
            self.view.create_bar_card(bar, lambda i=index: self.view_details(i))

    def view_details(self, bar_index):
        bar = self.model.get_bar(bar_index)
        if bar:
            self.view.open_details_window(bar)