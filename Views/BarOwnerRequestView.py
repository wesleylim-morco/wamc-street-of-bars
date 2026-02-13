import tkinter as tk
from Views.AccountView import AccountView

class BarOwnerRequestView(AccountView):
    def __init__(self, parent, controller):
        super().__init__(parent, controller)
        
        print("Owner Request Loaded")

        # Form Variables
        self.bar_name_var = tk.StringVar()
        self.address_var = tk.StringVar()
        self.license_var = list

        # Load districts from JSON
        self.district_var = list


        self.title_label.config(text="Bar Owner Request")
        self.subtitle_label.config(text="IDK what to put here")

        self.clear_inner()

        # Name Label and entry field
        tk.Label(self.inner_container, text="Bar Name", bg="white", fg="black").pack(anchor="w")
        self.bar_name_entry = tk.Entry(self.inner_container, textvariable=self.bar_name_var)
        self.bar_name_entry.pack(fill="x", pady=(0, 10))

        # Address Label and entry field
        tk.Label(self.inner_container, text="Address", bg="white", fg="black").pack(anchor="w")
        self.address_entry = tk.Entry(self.inner_container, textvariable=self.address_var)
        self.address_entry.pack(fill="x", pady=(0, 10))
        
        # District Label and selection
        tk.Label(self.inner_container, text="District", bg="white", fg="black").pack(anchor="w")
        # self.district_choice = OptionMenu(self.inner_container, self.district_var)
        # self.district_choice.pack(fill="x", pady=(0, 10))

        # License label and entry field
        tk.Label(self.inner_container, text="Licenses", bg="white", fg="black").pack(anchor="w")
        self.license_choice = tk.Entry(self.inner_container, textvariable=self.license_var)
        self.license_choice.pack(fill="x", pady=(0, 10))

        # Add license button
        self.license_button = tk.Button(self.inner_container, text="+ Add another license", command=self.add_license_field)
        self.license_button.pack()

        self.primaryButton.config(text="Confirm Request", command=self.send_request)
        self.secondaryButton.config(text="Back", command=lambda: self.controller.nav.go_back())

    def add_license_field(self):
        pass

    def send_request(self):
        pass