from cityCouncil_model import DashboardModel
from cityCouncil_view import DashboardView
from tkinter import messagebox


class DashboardController:
    """Controller: Handles user interactions and updates"""
    
    def __init__(self, model: DashboardModel, view: DashboardView):
        self.model = model
        self.view = view
        self.current_filter = 'all'
        
        # Connect model to view
        self.model.attach(self.on_data_changed)
        
        # Setup event handlers
        self.setup_handlers()
        
        # Initial data load
        self.on_data_changed()
    
    def setup_handlers(self):
        """Setup event handlers for UI interactions"""
        # Filter buttons
        self.view.filter_buttons['all'].config(command=lambda: self.apply_filter('all'))
        self.view.filter_buttons['alert'].config(command=lambda: self.apply_filter('alert'))
        self.view.filter_buttons['warning'].config(command=lambda: self.apply_filter('warning'))
        
        # Refresh button
        self.view.refresh_btn.config(command=self.refresh_data)
        
        # Update button styles
        self.update_filter_buttons()
    
    def apply_filter(self, filter_type):
        """Apply filter to bars list"""
        self.current_filter = filter_type
        self.update_filter_buttons()
        self.update_bars_display()
    
    def update_filter_buttons(self):
        """Update filter button styles"""
        for key, btn in self.view.filter_buttons.items():
            if key == self.current_filter:
                btn.config(bg=self.view.blue, fg='white')
            else:
                btn.config(bg='#e8e8e8', fg='#34495e')
    
    def refresh_data(self):
        """Refresh data from file"""
        self.model.refresh_data()
        self.view.refresh_btn.config(text="✓ Refreshed!")
        self.view.after(2000, lambda: self.view.refresh_btn.config(text="🔄 Refresh Data"))
    
    def on_data_changed(self):
        """Handle data changes"""
        # Update statistics
        stats = self.model.get_statistics()
        self.view.update_statistics(stats)
        
        # Update filter button labels
        self.view.filter_buttons['alert'].config(text=f"Alerts ({stats['alerts']})")
        self.view.filter_buttons['warning'].config(text=f"Warnings ({stats['warnings']})")
        
        # Update bars display
        self.update_bars_display()
    
    def update_bars_display(self):
        """Update the bars list based on current filter"""
        if self.current_filter == 'all':
            bars = self.model.get_bars()
        else:
            bars = self.model.get_bars(filter_status=self.current_filter)
        
        self.view.update_bars_list(bars, self.model.error_message)

    #update crowd density
    def update_crowd_density(self, bar_name:str, density:int):
        """Update crowd density based on bar name"""
        bars = self.model.data.get('bars', [])
        for bar in bars:
            if bar.get('name') == bar_name:
                bar['crowd_density'] = density

            # Pop up notification
            if density >= 85:
                messagebox.showwarning("crowd density alert", f"{bar_name} crowd density is {density}%")

            break


        # Rerun normal flow
        self.on_data_changed()