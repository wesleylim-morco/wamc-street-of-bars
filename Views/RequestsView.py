import tkinter as tk
import customtkinter as ctk
from tkinter import messagebox


from compat import bind_request_mousewheel, request_scroll_delta




SENSOR_TYPES = ["distance", "camera", "air quality", "ldr"]
LICENSE_TYPES = ["Alcohol", "Music", "Outdoor Seating", "Late Night", "VIP Service"]




class RequestsView(ctk.CTkToplevel):
   @classmethod
   def city_council(cls, parent, controller):
       return cls(parent, controller, mode="city_council")


   @classmethod
   def customer_bar_request(cls, parent, controller):
       return cls(parent, controller, mode="customer_bar_request")


   @classmethod
   def bar_owner_requests(cls, parent, controller):
       return cls(parent, controller, mode="bar_owner_requests")


   def __init__(self, parent, controller, mode="city_council"):
       super().__init__(parent)
       self.controller = controller


       if mode == "customer_bar_request":
           self._build_customer_bar_request_popup(parent)
           return


       if mode == "bar_owner_requests":
           self._build_bar_owner_requests_popup()
           return


       self._build_city_council_popup(parent)


   def _t(self, key: str, default: str = "") -> str:
       try:
           return self.controller.t("requests", key, default=default)
       except Exception:
           return default


   def _field(self, key: str, value, default_label: str) -> str:
       label = self._t(key, default=default_label)
       return f"{label}: {value}"


   def _translated_options(self, prefix: str, values: list[str]) -> list[str]:
       return [
           self._t(f"{prefix}_{self._option_key(value)}", default=value)
           for value in values
       ]


   def _option_key(self, value: str) -> str:
       return value.strip().lower().replace(" ", "_")


   def _option_to_value(self, selected: str, prefix: str, values: list[str]) -> str:
       for value in values:
           if selected == self._t(f"{prefix}_{self._option_key(value)}", default=value):
               return value
       return selected


   def _build_city_council_popup(self, parent):
       self.title(self._t("incoming_requests", default="Incoming Requests"))
       self.geometry("900x600")
       self.configure(bg="#f7fafc")
       self.transient(parent)
       self.grab_set()


       self._build_city_council_content()
       self.load_requests()


   def _build_city_council_content(self):
       popup_wrap = tk.Frame(self, bg="#f7fafc")
       popup_wrap.pack(fill="both", expand=True, padx=20, pady=20)


       header_row = tk.Frame(popup_wrap, bg="#f7fafc")
       header_row.pack(fill="x", pady=(0, 12))


       tk.Label(
           header_row,
           text=self._t("incoming_requests", default="Incoming Requests"),
           fg="#2d3748",
           bg="#f7fafc",
           font=("Helvetica", 18, "bold"),
       ).pack(side="left")


       ctk.CTkButton(
           header_row,
           text=self._t("refresh", default="Refresh"),
           width=100,
           height=36,
           command=self.load_requests,
       ).pack(side="right")


       self.requests_count_label = tk.Label(
           popup_wrap,
           text="",
           fg="#718096",
           bg="#f7fafc",
           font=("Helvetica", 10),
       )
       self.requests_count_label.pack(anchor="w", pady=(0, 8))


       self.requests_canvas = tk.Canvas(popup_wrap, bg="#f7fafc", highlightthickness=0)
       self.requests_canvas.pack(side="left", fill="both", expand=True)


       requests_scrollbar = tk.Scrollbar(
           popup_wrap,
           orient="vertical",
           command=self.requests_canvas.yview,
       )
       requests_scrollbar.pack(side="right", fill="y")


       self.requests_canvas.configure(yscrollcommand=requests_scrollbar.set)


       self.requests_cards_container = tk.Frame(self.requests_canvas, bg="#f7fafc")
       self.requests_cards_window = self.requests_canvas.create_window(
           (0, 0),
           window=self.requests_cards_container,
           anchor="nw",
       )


       self.requests_cards_container.bind("<Configure>", self._on_cards_configure)
       self.requests_canvas.bind("<Configure>", self._on_canvas_configure)
       self._bind_request_scroll()


   def _build_customer_bar_request_popup(self, parent):
       self.title(self._t("request_open_bar_title", default="Request to Open a Bar"))
       self.geometry("460x680")
       self.configure(bg="#f0f0f0")
       self.transient(parent)
       self.grab_set()


       ctk.CTkLabel(
           self,
           text=self._t("open_bar_request", default="Open a Bar Request"),
           font=("Helvetica", 20, "bold"),
       ).pack(pady=(20, 10))


       ctk.CTkLabel(
           self,
           text=self._t("submit_review_hint", default="Submit your request for city council review"),
           font=("Helvetica", 11),
           text_color="#718096",
       ).pack(pady=(0, 20))


       self.req_bar_name = ctk.CTkEntry(
           self,
           placeholder_text=self._t("bar_name", default="Bar Name"),
           width=320,
       )
       self.req_bar_name.pack(pady=10)


       self.req_bar_address = ctk.CTkEntry(
           self,
           placeholder_text=self._t("bar_address", default="Bar Address"),
           width=320,
       )
       self.req_bar_address.pack(pady=10)


       self.req_license_type = ctk.CTkComboBox(
           self,
           values=self._translated_options("license", LICENSE_TYPES),
           width=320,
       )
       self.req_license_type.pack(pady=10)
       self.req_license_type.set(self._t("license_alcohol", default="Alcohol"))


       district_names = [
           district
           for district in self.controller.get_all_districts()
           if district not in {"All Districts", "All"}
       ]


       self.req_district = ctk.CTkComboBox(
           self,
           values=district_names if district_names else ["Downtown"],
           width=320,
       )
       self.req_district.pack(pady=10)
       self.req_district.set(district_names[0] if district_names else "Downtown")


       tk.Label(
           self,
           text=self._t("sensors", default="Sensors"),
           font=("Helvetica", 12, "bold"),
           bg="#f0f0f0",
           fg="#2d3748",
       ).pack(anchor="w", padx=70, pady=(8, 4))


       self.customer_sensor_rows = []
       self.customer_sensors_frame = tk.Frame(self, bg="#f0f0f0")
       self.customer_sensors_frame.pack(fill="x", padx=70, pady=(0, 8))
       self._add_sensor_row(self.customer_sensors_frame, self.customer_sensor_rows)


       ctk.CTkButton(
           self,
           text=self._t("add_sensor", default="Add Sensor"),
           width=120,
           height=30,
           command=lambda: self._add_sensor_row(
               self.customer_sensors_frame,
               self.customer_sensor_rows,
           ),
       ).pack(anchor="w", padx=70, pady=(0, 10))


       ctk.CTkButton(
           self,
           text=self._t("submit_request", default="Submit Request"),
           fg_color="#4da6ff",
           hover_color="#3d96ef",
           height=40,
           width=320,
           command=self.submit_customer_bar_request,
       ).pack(pady=(25, 10))


       self.request_status_label = ctk.CTkLabel(
           self,
           text="",
           font=("Helvetica", 11),
       )
       self.request_status_label.pack(pady=(5, 10))


   def _build_bar_owner_requests_popup(self):
       self.title(self._t("requests_title", default="Requests"))
       self.geometry("600x700")
       self.configure(fg_color="#f0f4f8")
       self.resizable(False, True)
       self.transient(self.master)
       self.grab_set()


       tk.Label(
           self,
           text=self._t("bar_owner_requests", default="Bar Owner Requests"),
           font=("Helvetica", 14, "bold"),
           bg="#f0f4f8",
           fg="#2d3748",
       ).pack(anchor="w", padx=20, pady=(20, 8))


       tk.Label(
           self,
           text=self._t("bar_owner_requests_hint", default="Choose the type of request you want to send to City Council."),
           font=("Helvetica", 10),
           bg="#f0f4f8",
           fg="#4a5568",
       ).pack(anchor="w", padx=20, pady=(0, 12))


       button_row = tk.Frame(self, bg="#f0f4f8")
       button_row.pack(fill="x", padx=20, pady=(0, 12))


       ctk.CTkButton(
           button_row,
           text=self._t("transfer_bar", default="Transfer Bar"),
           command=self.show_owner_transfer_form,
           width=120,
           height=36,
       ).pack(side="left", padx=(0, 10))


       ctk.CTkButton(
           button_row,
           text=self._t("modify_bar", default="Modify Bar"),
           command=self.show_owner_update_form,
           width=120,
           height=36,
       ).pack(side="left", padx=(0, 10))


       ctk.CTkButton(
           button_row,
           text=self._t("delete_bar", default="Delete Bar"),
           command=self.show_owner_delete_form,
           fg_color="#e53e3e",
           hover_color="#c53030",
           width=120,
           height=36,
       ).pack(side="left")


       # ── Scrollable content area ──
       canvas = tk.Canvas(self, bg="#f0f4f8", highlightthickness=0)
       scrollbar = tk.Scrollbar(self, orient="vertical", command=canvas.yview)
       canvas.configure(yscrollcommand=scrollbar.set)


       scrollbar.pack(side="right", fill="y")
       canvas.pack(side="left", fill="both", expand=True)


       self.owner_request_content_frame = tk.Frame(canvas, bg="#f0f4f8")
       content_window = canvas.create_window((0, 0), window=self.owner_request_content_frame, anchor="nw")


       def on_frame_configure(e):
           canvas.configure(scrollregion=canvas.bbox("all"))


       def on_canvas_configure(e):
           canvas.itemconfig(content_window, width=e.width)


       def on_mousewheel(e):
           try:
               canvas.yview_scroll(-1 if e.delta > 0 else 1, "units")
           except tk.TclError:
               canvas.unbind_all("<MouseWheel>")


       canvas.bind_all("<MouseWheel>", on_mousewheel)
       self.protocol("WM_DELETE_WINDOW", lambda: [canvas.unbind_all("<MouseWheel>"), self.destroy()])


       self.owner_request_content_frame.bind("<Configure>", on_frame_configure)
       canvas.bind("<Configure>", on_canvas_configure)
       canvas.bind_all("<MouseWheel>", on_mousewheel)


       self.show_owner_transfer_form()


   def _clear_owner_request_content(self):
       for widget in self.owner_request_content_frame.winfo_children():
           widget.destroy()


   def show_owner_transfer_form(self):
       self._clear_owner_request_content()


       tk.Label(
           self.owner_request_content_frame,
           text=self._t("request_bar_transfer", default="Request Bar Transfer"),
           font=("Helvetica", 13, "bold"),
           bg="#f0f4f8",
           fg="#2d3748",
       ).pack(anchor="w", pady=(0, 8))


       tk.Label(
           self.owner_request_content_frame,
           text=self._t("transfer_email_hint", default="Enter the email of the customer you want to transfer the bar to."),
           font=("Helvetica", 10),
           bg="#f0f4f8",
           fg="#4a5568",
           wraplength=440,
           justify="left",
       ).pack(anchor="w", pady=(0, 10))


       self.owner_transfer_email_entry = ctk.CTkEntry(
           self.owner_request_content_frame,
           width=440,
           placeholder_text="customer@email.com",
       )
       self.owner_transfer_email_entry.pack(pady=(0, 16))


       ctk.CTkButton(
           self.owner_request_content_frame,
           text=self._t("send_transfer_request", default="Send Transfer Request"),
           command=self.submit_owner_transfer_request,
           width=180,
           height=36,
       ).pack(pady=(0, 10))


   def show_owner_update_form(self, selected_bar_id=None):
       self._clear_owner_request_content()


       BG = "#f0f4f8"


       # ── Bar selector (if owner has multiple bars) ──
       owned_bars = self.controller.get_owned_bars()
       if not owned_bars:
           tk.Label(
               self.owner_request_content_frame,
               text=self._t("no_bar_for_account", default="No bar found for your account."),
               font=("Helvetica", 11),
               bg=BG,
               fg="#e53e3e",
           ).pack(anchor="w")
           return


       if len(owned_bars) > 1:
           tk.Label(self.owner_request_content_frame, text=self._t("select_bar", default="Select Bar"),
                    font=("Helvetica", 10), bg=BG, fg="#4a5568",
                    ).pack(anchor="w", pady=(0, 4))


           bar_names = [b["name"] for b in owned_bars]
           self._owned_bars = owned_bars


           # pick previously selected or default to first
           default_name = next(
               (b["name"] for b in owned_bars if b["bar_id"] == selected_bar_id),
               bar_names[0]
           )
           self._selected_bar_var = tk.StringVar(value=default_name)


           def on_bar_change(choice):
               bar = next((b for b in owned_bars if b["name"] == choice), None)
               if bar:
                   self.show_owner_update_form(selected_bar_id=bar["bar_id"])


           ctk.CTkComboBox(
               self.owner_request_content_frame,
               values=bar_names,
               variable=self._selected_bar_var,
               width=440,
               command=on_bar_change,
           ).pack(pady=(0, 12))


           chosen_bar_id = next(
               (b["bar_id"] for b in owned_bars if b["name"] == default_name),
               owned_bars[0]["bar_id"]
           )
       else:
           chosen_bar_id = owned_bars[0]["bar_id"]


       # ── load current bar data ──
       info = self.controller.get_bar_info_for_owner(bar_id=chosen_bar_id)
       if not info:
           tk.Label(
               self.owner_request_content_frame,
               text=self._t("no_bar_for_account", default="No bar found for your account."),
               font=("Helvetica", 11),
               bg=BG,
               fg="#e53e3e",
           ).pack(anchor="w")
           return


       bar = info["bar"]
       existing_sensors = info["sensors"]


       self._selected_bar_id = chosen_bar_id
       self._sensors_to_remove = set()
       self._sensors_to_add    = []
       self._sensor_row_widgets = {}
       self._new_sensor_rows   = []


       # ── Bar info section ──
       tk.Label(self.owner_request_content_frame, text=self._t("bar_information", default="Bar information"),
                font=("Helvetica", 12, "bold"), bg=BG, fg="#2d3748",
                ).pack(anchor="w", pady=(0, 6))


       grid = tk.Frame(self.owner_request_content_frame, bg=BG)
       grid.pack(fill="x", pady=(0, 10))
       grid.columnconfigure(0, weight=1)
       grid.columnconfigure(1, weight=1)


       tk.Label(grid, text=self._t("bar_name", default="Bar name"), font=("Helvetica", 10), bg=BG, fg="#4a5568"
                ).grid(row=0, column=0, columnspan=2, sticky="w")
       self.owner_update_name_entry = ctk.CTkEntry(grid, width=440, height=32)
       self.owner_update_name_entry.insert(0, bar.get("name", ""))
       self.owner_update_name_entry.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(2, 8))


       tk.Label(grid, text=self._t("address", default="Address"), font=("Helvetica", 10), bg=BG, fg="#4a5568"
                ).grid(row=2, column=0, columnspan=2, sticky="w")
       self.owner_update_address_entry = ctk.CTkEntry(grid, width=440, height=32)
       self.owner_update_address_entry.insert(0, bar.get("address", ""))
       self.owner_update_address_entry.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(2, 8))


       tk.Label(grid, text=self._t("district_locked", default="District  🔒"), font=("Helvetica", 10), bg=BG, fg="#a0aec0"
                ).grid(row=4, column=0, sticky="w", padx=(0, 6))
       tk.Label(grid, text=self._t("capacity_guests", default="Capacity (guests)"), font=("Helvetica", 10), bg=BG, fg="#4a5568"
                ).grid(row=4, column=1, sticky="w")


       district_lbl = tk.Label(grid, text=bar.get("district", "—"),
                               font=("Helvetica", 11), bg="#e2e8f0", fg="#718096",
                               relief="flat", padx=8, pady=4)
       district_lbl.grid(row=5, column=0, sticky="ew", padx=(0, 6), pady=(2, 8))


       self.owner_update_capacity_entry = ctk.CTkEntry(grid, height=32)
       self.owner_update_capacity_entry.insert(0, str(bar.get("capacity", "")))
       self.owner_update_capacity_entry.grid(row=5, column=1, sticky="ew", pady=(2, 8))


       tk.Label(grid, text=self._t("license_type", default="License type"), font=("Helvetica", 10), bg=BG, fg="#4a5568"
                ).grid(row=6, column=0, columnspan=2, sticky="w")
       self.owner_update_license_box = ctk.CTkComboBox(grid, values=LICENSE_TYPES, width=440, height=32)
       current_license = bar.get("license_type") or bar.get("license_id") or LICENSE_TYPES[0]
       self.owner_update_license_box.set(
           current_license if current_license in LICENSE_TYPES else LICENSE_TYPES[0]
       )
       self.owner_update_license_box.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(2, 8))


       tk.Frame(self.owner_request_content_frame, bg="#e2e8f0", height=1
                ).pack(fill="x", pady=(0, 10))


       # ── Sensors section ──
       tk.Label(self.owner_request_content_frame, text=self._t("sensors", default="Sensors"),
                font=("Helvetica", 12, "bold"), bg=BG, fg="#2d3748",
                ).pack(anchor="w", pady=(0, 6))


       self._sensors_frame = tk.Frame(self.owner_request_content_frame, bg=BG)
       self._sensors_frame.pack(fill="x", pady=(0, 6))


       SENSOR_COLORS = {
           "camera":      ("#E6F1FB", "#0C447C"),
           "ldr":         ("#FAEEDA", "#633806"),
           "air quality": ("#EAF3DE", "#27500A"),
           "distance":    ("#EEEDFE", "#3C3489"),
       }


       for s in existing_sensors:
           self._add_existing_sensor_row(s, SENSOR_COLORS, BG)


       add_row = tk.Frame(self.owner_request_content_frame, bg=BG)
       add_row.pack(fill="x", pady=(4, 0))


       new_type_box = ctk.CTkComboBox(add_row, values=SENSOR_TYPES, width=135, height=30)
       new_type_box.set(SENSOR_TYPES[0])
       new_type_box.pack(side="left", padx=(0, 8))


       new_loc_entry = ctk.CTkEntry(add_row, width=210, height=30, placeholder_text=self._t("location", default="Location"))
       new_loc_entry.pack(side="left", padx=(0, 8))


       ctk.CTkButton(
           add_row, text=self._t("add", default="+ Add"), width=80, height=30,
           fg_color="#4da6ff", hover_color="#3d96ef",
           command=lambda: self._add_new_sensor_row(
               new_type_box.get(), new_loc_entry.get(), SENSOR_COLORS, BG, new_loc_entry
           ),
       ).pack(side="left")


       tk.Frame(self.owner_request_content_frame, bg="#e2e8f0", height=1
                ).pack(fill="x", pady=(10, 8))


       # ── Reason ──
       tk.Label(self.owner_request_content_frame, text=self._t("reason_optional", default="Reason (optional)"),
                font=("Helvetica", 10), bg=BG, fg="#4a5568",
                ).pack(anchor="w")
       self.owner_update_reason_entry = ctk.CTkEntry(
           self.owner_request_content_frame, width=440, height=32,
           placeholder_text=self._t("explain_changes", default="Explain your changes"),
       )
       self.owner_update_reason_entry.pack(pady=(4, 12))


       ctk.CTkButton(
           self.owner_request_content_frame,
           text=self._t("send_request_to_council", default="Send Request to City Council"),
           command=self.submit_owner_update_request,
           fg_color="#4da6ff", hover_color="#3d96ef",
           width=240, height=36,
       ).pack(pady=(0, 10))


   def _add_existing_sensor_row(self, sensor, colors, bg):
       sid = sensor["sensor_id"]
       stype = (sensor.get("sensor_type") or "").lower()
       sloc = sensor.get("location", "")
       tag_bg, tag_fg = colors.get(stype, ("#f0f4f8", "#4a5568"))


       row = tk.Frame(self._sensors_frame, bg="white", bd=0,
                      highlightbackground="#e2e8f0", highlightthickness=1)
       row.pack(fill="x", pady=(0, 6))
       self._sensor_row_widgets[sid] = row


       tk.Label(row, text=stype.title(), bg=tag_bg, fg=tag_fg,
                font=("Helvetica", 10, "bold"), padx=8, pady=3,
                ).pack(side="left", padx=(8, 8), pady=6)
       tk.Label(row, text=sloc, bg="white", fg="#2d3748",
                font=("Helvetica", 11)).pack(side="left")


       def mark_remove(s=sensor, r=row):
           if s["sensor_id"] in self._sensors_to_remove:
               return
           self._sensors_to_remove.add(s["sensor_id"])
           r.configure(bg="#FCEBEB", highlightbackground="#F7C1C1")
           for w in r.winfo_children():
               w.configure(bg="#FCEBEB")
           tk.Label(r, text=self._t("pending_removal", default="Pending removal"), bg="#F7C1C1", fg="#791F1F",
                    font=("Helvetica", 10), padx=6, pady=2,
                    ).pack(side="right", padx=(0, 4))
           undo_btn = tk.Label(r, text=self._t("undo", default="Undo"), bg="#FCEBEB", fg="#185FA5",
                               font=("Helvetica", 10), cursor="hand2")
           undo_btn.pack(side="right", padx=(0, 4))
           undo_btn.bind("<Button-1>", lambda e, sid=s["sensor_id"], row=r: self._undo_remove(sid, row))


       trash = tk.Label(row, text="🗑", bg="white", fg="#718096",
                        font=("Helvetica", 13), cursor="hand2", padx=8)
       trash.pack(side="right", pady=4)
       trash.bind("<Button-1>", lambda e: mark_remove())


   def _undo_remove(self, sensor_id, row):
       self._sensors_to_remove.discard(sensor_id)
       self.show_owner_update_form(selected_bar_id=self._selected_bar_id)


   def _add_new_sensor_row(self, stype, location, colors, bg, loc_entry):
       stype = stype.strip().lower()
       location = location.strip()
       if not location:
           return
       self._sensors_to_add.append({"sensor_type": stype, "location": location})
       tag_bg, tag_fg = colors.get(stype, ("#f0f4f8", "#4a5568"))


       row = tk.Frame(self._sensors_frame, bg="#EAF3DE", bd=0,
                      highlightbackground="#C0DD97", highlightthickness=1)
       row.pack(fill="x", pady=(0, 6))


       tk.Label(row, text=stype.title(), bg=tag_bg, fg=tag_fg,
                font=("Helvetica", 10, "bold"), padx=8, pady=3,
                ).pack(side="left", padx=(8, 8), pady=6)
       tk.Label(row, text=location, bg="#EAF3DE", fg="#2d3748",
                font=("Helvetica", 11)).pack(side="left")
       tk.Label(row, text=self._t("pending_addition", default="Pending addition"), bg="#C0DD97", fg="#27500A",
                font=("Helvetica", 10), padx=6, pady=2,
                ).pack(side="right", padx=(0, 4))


       idx = len(self._sensors_to_add) - 1


       def undo_add(i=idx):
           if i < len(self._sensors_to_add):
               self._sensors_to_add.pop(i)
           row.destroy()


       undo_lbl = tk.Label(row, text=self._t("undo", default="Undo"), bg="#EAF3DE", fg="#185FA5",
                           font=("Helvetica", 10), cursor="hand2", padx=4)
       undo_lbl.pack(side="right")
       undo_lbl.bind("<Button-1>", lambda e: undo_add())


       loc_entry.delete(0, "end")


   def show_owner_delete_form(self):
       self._clear_owner_request_content()


       tk.Label(
           self.owner_request_content_frame,
           text=self._t("delete_bar", default="Delete Bar"),
           font=("Helvetica", 13, "bold"),
           bg="#f0f4f8",
           fg="#2d3748",
       ).pack(anchor="w", pady=(0, 8))


       tk.Label(
           self.owner_request_content_frame,
           text=self._t("delete_bar_hint", default="Choose the bar you want City Council to review for deletion."),
           font=("Helvetica", 10),
           bg="#f0f4f8",
           fg="#4a5568",
           wraplength=440,
           justify="left",
       ).pack(anchor="w", pady=(0, 10))


       self.owner_delete_bars = self.controller.get_owned_bars_for_delete()
       self.owner_delete_bar_by_label = {}


       if not self.owner_delete_bars:
           tk.Label(
               self.owner_request_content_frame,
               text=self._t("no_bars_for_deletion", default="No bars available for deletion."),
               font=("Helvetica", 11),
               bg="#f0f4f8",
               fg="#718096",
           ).pack(anchor="w", pady=(0, 16))
           return


       labels = []
       for bar in self.owner_delete_bars:
           label = f"{bar['name']} ({bar['bar_id']}) - {bar['district_name']}"
           labels.append(label)
           self.owner_delete_bar_by_label[label] = bar


       self.owner_delete_bar_box = ctk.CTkComboBox(
           self.owner_request_content_frame,
           values=labels,
           width=440,
       )
       self.owner_delete_bar_box.pack(pady=(0, 10))
       self.owner_delete_bar_box.set(labels[0])


       self.owner_delete_reason_entry = ctk.CTkEntry(
           self.owner_request_content_frame,
           width=440,
           placeholder_text=self._t("reason_for_deletion", default="Reason for deletion (optional)"),
       )
       self.owner_delete_reason_entry.pack(pady=(0, 16))


       ctk.CTkButton(
           self.owner_request_content_frame,
           text=self._t("send_delete_request", default="Send Delete Request"),
           command=self.submit_owner_delete_request,
           fg_color="#e53e3e",
           hover_color="#c53030",
           width=180,
           height=36,
       ).pack(pady=(0, 10))


   def _add_sensor_row(self, parent, rows):
       row_frame = tk.Frame(parent, bg=parent.cget("bg"))
       row_frame.pack(fill="x", pady=(0, 8))


       type_box = ctk.CTkComboBox(
           row_frame,
           values=self._translated_options("sensor_type", SENSOR_TYPES),
           width=135,
       )
       type_box.pack(side="left", padx=(0, 8))
       type_box.set(self._t("sensor_type_distance", default=SENSOR_TYPES[0]))


       location_entry = ctk.CTkEntry(
           row_frame,
           width=210,
           placeholder_text=self._t("sensor_location", default="Sensor location"),
       )
       location_entry.pack(side="left", padx=(0, 8))


       row_data = {
           "frame": row_frame,
           "type": type_box,
           "location": location_entry,
       }


       def remove_row():
           if row_data in rows:
               rows.remove(row_data)
           row_frame.destroy()


       ctk.CTkButton(
           row_frame,
           text=self._t("remove", default="Remove"),
           width=80,
           height=28,
           fg_color="#e53e3e",
           hover_color="#c53030",
           command=remove_row,
       ).pack(side="left")


       rows.append(row_data)


   def _collect_sensor_rows(self, rows):
       return [
           {
               "sensor_type": self._option_to_value(row["type"].get().strip(), "sensor_type", SENSOR_TYPES),
               "location": row["location"].get().strip(),
           }
           for row in rows
           if row["frame"].winfo_exists()
       ]


   def _bind_request_scroll(self):
       bind_request_mousewheel(self, self._on_mousewheel)


   def _on_cards_configure(self, _event):
       self.requests_canvas.configure(scrollregion=self.requests_canvas.bbox("all"))


   def _on_canvas_configure(self, event):
       self.requests_canvas.itemconfig(self.requests_cards_window, width=event.width)


   def _on_mousewheel(self, event):
       direction = request_scroll_delta(event)
       if direction:
           self.requests_canvas.yview_scroll(direction, "units")


   def submit_customer_bar_request(self):
       data = {
           "bar_name": self.req_bar_name.get().strip(),
           "bar_address": self.req_bar_address.get().strip(),
           "license_type": self._option_to_value(self.req_license_type.get().strip(), "license", LICENSE_TYPES),
           "district": self.req_district.get().strip(),
           "sensors": self._collect_sensor_rows(self.customer_sensor_rows),
       }


       success, message = self.controller.submit_bar_request(data)


       self.request_status_label.configure(
           text=self._translate_submit_message(message),
           text_color="green" if success else "red",
       )


       if success:
           self.after(1200, self.destroy)


   def _translate_submit_message(self, message: str) -> str:
       lookup = {
           "Please choose a valid sensor type.": "valid_sensor_type",
           "Please enter a location for every sensor.": "sensor_location_required",
           "Please add at least one sensor.": "sensor_required",
           "Please fill in all fields.": "fill_all_fields",
           "No logged-in user found.": "no_logged_in_user",
           "Selected district was not found.": "district_not_found",
           "Request submitted successfully.": "request_submitted",
           "Could not submit request.": "request_submit_failed",
       }
       key = lookup.get(message)
       return self._t(key, default=message) if key else message


   def submit_owner_transfer_request(self):
       new_owner_email = self.owner_transfer_email_entry.get().strip()
       success, message = self.controller.submit_bar_transfer_request(new_owner_email)


       if success:
           messagebox.showinfo(self._t("success", default="Success"), message)
           self.destroy()
       else:
           messagebox.showerror(self._t("request_error", default="Request Error"), message)


   def submit_owner_update_request(self):
       success, message = self.controller.submit_update_request(
           self._selected_bar_id,
           self.owner_update_name_entry.get().strip(),
           self.owner_update_address_entry.get().strip(),
           self.owner_update_capacity_entry.get().strip(),
           self.owner_update_reason_entry.get().strip(),
           license_type=self.owner_update_license_box.get().strip(),
           sensors_to_add=list(self._sensors_to_add),
           sensors_to_remove=list(self._sensors_to_remove),
       )


       if success:
           messagebox.showinfo(self._t("success", default="Success"), message)
           self.destroy()
       else:
           messagebox.showerror(self._t("request_error", default="Request Error"), message)


   def submit_owner_sensor_request(self):
       success, message = self.controller.submit_sensor_add_request(
           self._collect_sensor_rows(self.owner_sensor_rows),
       )


       if success:
           messagebox.showinfo(self._t("success", default="Success"), message)
           self.destroy()
       else:
           messagebox.showerror(self._t("request_error", default="Request Error"), message)


   def submit_owner_delete_request(self):
       selected_label = self.owner_delete_bar_box.get().strip()
       selected_bar = self.owner_delete_bar_by_label.get(selected_label)
       bar_id = selected_bar["bar_id"] if selected_bar else None


       success, message = self.controller.submit_delete_request(
           bar_id,
           self.owner_delete_reason_entry.get().strip(),
       )


       if success:
           messagebox.showinfo(self._t("success", default="Success"), message)
           self.destroy()
       else:
           messagebox.showerror(self._t("request_error", default="Request Error"), message)


   def load_requests(self):
       for widget in self.requests_cards_container.winfo_children():
           widget.destroy()


       bar_requests = self.controller.get_pending_bar_requests()
       transfer_requests = self.controller.get_pending_transfer_requests()
       update_requests = self.controller.get_pending_update_requests()
       delete_requests = self.controller.get_pending_delete_requests()
       sensor_requests = self.controller.get_pending_sensor_add_requests()
       officer_requests = self.controller.get_pending_officer_account_requests()


       total_count = (
           len(bar_requests)
           + len(transfer_requests)
           + len(update_requests)
           + len(delete_requests)
           + len(sensor_requests)
           + len(officer_requests)
       )
       self.requests_count_label.config(
           text=self._t(
               "pending_request_count",
               default="{count} pending request(s)"
           ).format(count=total_count)
       )


       if (
           not bar_requests
           and not transfer_requests
           and not update_requests
           and not delete_requests
           and not sensor_requests
           and not officer_requests
       ):
           tk.Label(
               self.requests_cards_container,
               text=self._t("no_pending_requests", default="No pending requests."),
               fg="#718096",
               bg="#f7fafc",
               font=("Helvetica", 11),
           ).pack(anchor="w", pady=(20, 0))
           self._bind_request_scroll()
           return


       if bar_requests:
           tk.Label(
               self.requests_cards_container,
               text=self._t("bar_creation_requests", default="Bar Creation Requests"),
               fg="#2d3748",
               bg="#f7fafc",
               font=("Helvetica", 14, "bold"),
           ).pack(anchor="w", pady=(0, 10))


           for request in bar_requests:
               self.build_request_card(request)


       if transfer_requests:
           tk.Label(
               self.requests_cards_container,
               text=self._t("bar_transfer_requests", default="Bar Transfer Requests"),
               fg="#2d3748",
               bg="#f7fafc",
               font=("Helvetica", 14, "bold"),
           ).pack(anchor="w", pady=(16, 10))


           for request in transfer_requests:
               self.build_transfer_request_card(request)


       if update_requests:
           tk.Label(
               self.requests_cards_container,
               text=self._t("bar_update_requests", default="Bar Update Requests"),
               fg="#2d3748",
               bg="#f7fafc",
               font=("Helvetica", 14, "bold"),
           ).pack(anchor="w", pady=(16, 10))


           for request in update_requests:
               self.build_update_request_card(request)


       if delete_requests:
           tk.Label(
               self.requests_cards_container,
               text=self._t("bar_delete_requests", default="Bar Delete Requests"),
               fg="#2d3748",
               bg="#f7fafc",
               font=("Helvetica", 14, "bold"),
           ).pack(anchor="w", pady=(16, 10))


           for request in delete_requests:
               self.build_delete_request_card(request)


       if sensor_requests:
           tk.Label(
               self.requests_cards_container,
               text=self._t("sensor_addition_requests", default="Sensor Addition Requests"),
               fg="#2d3748",
               bg="#f7fafc",
               font=("Helvetica", 14, "bold"),
           ).pack(anchor="w", pady=(16, 10))


           for request in sensor_requests:
               self.build_sensor_request_card(request)


       if officer_requests:
           tk.Label(
               self.requests_cards_container,
               text=self._t("officer_account_requests", default="Officer Account Requests"),
               fg="#2d3748",
               bg="#f7fafc",
               font=("Helvetica", 14, "bold"),
           ).pack(anchor="w", pady=(16, 10))


           for request in officer_requests:
               self.build_officer_account_request_card(request)


       self._bind_request_scroll()


   def _pack_sensor_list(self, card, sensors):
       tk.Label(
           card,
           text=self._t("requested_sensors", default="Requested Sensors:"),
           fg="#2d3748",
           bg="white",
           font=("Helvetica", 11, "bold"),
       ).pack(anchor="w", padx=20, pady=(4, 4))


       if not sensors:
           tk.Label(
               card,
               text="-",
               fg="#4a5568",
               bg="white",
               font=("Helvetica", 11),
           ).pack(anchor="w", padx=30, pady=(0, 8))
           return


       for sensor in sensors:
           tk.Label(
               card,
               text=f"{sensor['sensor_type']} - {sensor['location']}",
               fg="#4a5568",
               bg="white",
               font=("Helvetica", 11),
           ).pack(anchor="w", padx=30, pady=(0, 3))


   def build_request_card(self, request):
       card = ctk.CTkFrame(
           self.requests_cards_container,
           fg_color="white",
           corner_radius=14,
           border_width=1,
           border_color="#e2e8f0",
       )
       card.pack(fill="x", pady=(0, 12))


       top_row = tk.Frame(card, bg="white")
       top_row.pack(fill="x", padx=20, pady=(16, 8))


       tk.Label(
           top_row,
           text=request["bar_name"],
           fg="#2d3748",
           bg="white",
           font=("Helvetica", 14, "bold"),
       ).pack(side="left")


       tk.Label(
           top_row,
           text=self._t("pending", default="Pending"),
           fg="#975a16",
           bg="#fefcbf",
           font=("Helvetica", 10),
           padx=8,
           pady=3,
       ).pack(side="right")


       tk.Label(
           card,
           text=self._field("customer_email", request["customer_email"], "Customer Email"),
           fg="#4a5568",
           bg="white",
           font=("Helvetica", 11),
       ).pack(anchor="w", padx=20, pady=(0, 4))


       tk.Label(
           card,
           text=self._field("bar_address", request["bar_address"], "Bar Address"),
           fg="#4a5568",
           bg="white",
           font=("Helvetica", 11),
       ).pack(anchor="w", padx=20, pady=(0, 4))


       tk.Label(
           card,
           text=self._field("license_type", request["license_type"], "License Type"),
           fg="#4a5568",
           bg="white",
           font=("Helvetica", 11),
       ).pack(anchor="w", padx=20, pady=(0, 4))


       tk.Label(
           card,
           text=self._field("district", request["district_name"], "District"),
           fg="#4a5568",
           bg="white",
           font=("Helvetica", 11),
       ).pack(anchor="w", padx=20, pady=(0, 4))


       self._pack_sensor_list(card, request.get("sensors", []))


       button_row = tk.Frame(card, bg="white")
       button_row.pack(fill="x", padx=20, pady=(0, 16))


       ctk.CTkButton(
           button_row,
           text=self._t("approve", default="Approve"),
           fg_color="#38a169",
           hover_color="#2f855a",
           width=120,
           command=lambda r=request["request_id"]: self.approve_request(r),
       ).pack(side="left", padx=(0, 10))


       ctk.CTkButton(
           button_row,
           text=self._t("reject", default="Reject"),
           fg_color="#e53e3e",
           hover_color="#c53030",
           width=120,
           command=lambda r=request["request_id"]: self.reject_request(r),
       ).pack(side="left")


   def build_transfer_request_card(self, request):
       card = ctk.CTkFrame(
           self.requests_cards_container,
           fg_color="white",
           corner_radius=14,
           border_width=1,
           border_color="#e2e8f0",
       )
       card.pack(fill="x", pady=(0, 12))


       top_row = tk.Frame(card, bg="white")
       top_row.pack(fill="x", padx=20, pady=(16, 8))


       tk.Label(
           top_row,
           text=f"{request['bar_name']} ({request['bar_id']})",
           fg="#2d3748",
           bg="white",
           font=("Helvetica", 14, "bold"),
       ).pack(side="left")


       tk.Label(
           top_row,
           text=self._t("transfer_pending", default="Transfer Pending"),
           fg="#975a16",
           bg="#fefcbf",
           font=("Helvetica", 10),
           padx=8,
           pady=3,
       ).pack(side="right")


       tk.Label(
           card,
           text=self._field("current_owner", f"{request['current_owner_name']} ({request['current_owner_email']})", "Current Owner"),
           fg="#4a5568",
           bg="white",
           font=("Helvetica", 11),
       ).pack(anchor="w", padx=20, pady=(0, 4))


       tk.Label(
           card,
           text=self._field("new_owner", f"{request['new_owner_name']} ({request['new_owner_email']})", "New Owner"),
           fg="#4a5568",
           bg="white",
           font=("Helvetica", 11),
       ).pack(anchor="w", padx=20, pady=(0, 4))


       tk.Label(
           card,
           text=self._field("requested_at", request["requested_at"], "Requested At"),
           fg="#4a5568",
           bg="white",
           font=("Helvetica", 11),
       ).pack(anchor="w", padx=20, pady=(0, 10))


       button_row = tk.Frame(card, bg="white")
       button_row.pack(fill="x", padx=20, pady=(0, 16))


       ctk.CTkButton(
           button_row,
           text=self._t("approve", default="Approve"),
           fg_color="#38a169",
           hover_color="#2f855a",
           width=120,
           command=lambda r=request["transfer_id"]: self.approve_transfer_request(r),
       ).pack(side="left", padx=(0, 10))


       ctk.CTkButton(
           button_row,
           text=self._t("reject", default="Reject"),
           fg_color="#e53e3e",
           hover_color="#c53030",
           width=120,
           command=lambda r=request["transfer_id"]: self.reject_transfer_request(r),
       ).pack(side="left")


   def build_update_request_card(self, request):
       card = ctk.CTkFrame(
           self.requests_cards_container,
           fg_color="white",
           corner_radius=14,
           border_width=1,
           border_color="#e2e8f0",
       )
       card.pack(fill="x", pady=(0, 12))


       top_row = tk.Frame(card, bg="white")
       top_row.pack(fill="x", padx=20, pady=(16, 8))


       tk.Label(
           top_row,
           text=f"{request['current_bar_name']} ({request['bar_id']})",
           fg="#2d3748",
           bg="white",
           font=("Helvetica", 14, "bold"),
       ).pack(side="left")


       tk.Label(
           top_row,
           text=self._t("update_pending", default="Update Pending"),
           fg="#975a16",
           bg="#fefcbf",
           font=("Helvetica", 10),
           padx=8,
           pady=3,
       ).pack(side="right")


       tk.Label(
           card,
           text=self._field("owner", f"{request['owner_name']} ({request['owner_email']})", "Owner"),
           fg="#4a5568",
           bg="white",
           font=("Helvetica", 11),
       ).pack(anchor="w", padx=20, pady=(0, 4))


       tk.Label(
           card,
           text=self._field("new_name", request['new_name'] or "-", "New Name"),
           fg="#4a5568",
           bg="white",
           font=("Helvetica", 11),
       ).pack(anchor="w", padx=20, pady=(0, 4))


       tk.Label(
           card,
           text=self._field("new_address", request['new_address'] or "-", "New Address"),
           fg="#4a5568",
           bg="white",
           font=("Helvetica", 11),
       ).pack(anchor="w", padx=20, pady=(0, 4))


       tk.Label(
           card,
           text=self._field("new_capacity", request['new_capacity'] if request['new_capacity'] is not None else "-", "New Capacity"),
           fg="#4a5568",
           bg="white",
           font=("Helvetica", 11),
       ).pack(anchor="w", padx=20, pady=(0, 4))


       if request.get("new_license_type"):
           tk.Label(
               card,
               text=self._field("new_license_type", request["new_license_type"], "New License Type"),
               fg="#4a5568",
               bg="white",
               font=("Helvetica", 11),
           ).pack(anchor="w", padx=20, pady=(0, 4))


       tk.Label(
           card,
           text=self._field("reason", request['reason'] or "-", "Reason"),
           fg="#4a5568",
           bg="white",
           font=("Helvetica", 11),
       ).pack(anchor="w", padx=20, pady=(0, 10))


       button_row = tk.Frame(card, bg="white")
       button_row.pack(fill="x", padx=20, pady=(0, 16))


       ctk.CTkButton(
           button_row,
           text=self._t("approve", default="Approve"),
           fg_color="#38a169",
           hover_color="#2f855a",
           width=120,
           command=lambda r=request["update_id"]: self.approve_update_request(r),
       ).pack(side="left", padx=(0, 10))


       ctk.CTkButton(
           button_row,
           text=self._t("reject", default="Reject"),
           fg_color="#e53e3e",
           hover_color="#c53030",
           width=120,
           command=lambda r=request["update_id"]: self.reject_update_request(r),
       ).pack(side="left")


   def build_delete_request_card(self, request):
       card = ctk.CTkFrame(
           self.requests_cards_container,
           fg_color="white",
           corner_radius=14,
           border_width=1,
           border_color="#e2e8f0",
       )
       card.pack(fill="x", pady=(0, 12))


       top_row = tk.Frame(card, bg="white")
       top_row.pack(fill="x", padx=20, pady=(16, 8))


       tk.Label(
           top_row,
           text=f"{request['bar_name']} ({request['bar_id']})",
           fg="#2d3748",
           bg="white",
           font=("Helvetica", 14, "bold"),
       ).pack(side="left")


       tk.Label(
           top_row,
           text=self._t("delete_pending", default="Delete Pending"),
           fg="#742a2a",
           bg="#fed7d7",
           font=("Helvetica", 10),
           padx=8,
           pady=3,
       ).pack(side="right")


       tk.Label(
           card,
           text=self._field("owner", f"{request['owner_name']} ({request['owner_email']})", "Owner"),
           fg="#4a5568",
           bg="white",
           font=("Helvetica", 11),
       ).pack(anchor="w", padx=20, pady=(0, 4))


       tk.Label(
           card,
           text=self._field("address", request['bar_address'] or "-", "Address"),
           fg="#4a5568",
           bg="white",
           font=("Helvetica", 11),
       ).pack(anchor="w", padx=20, pady=(0, 4))


       tk.Label(
           card,
           text=self._field("district", request["district_name"], "District"),
           fg="#4a5568",
           bg="white",
           font=("Helvetica", 11),
       ).pack(anchor="w", padx=20, pady=(0, 4))


       tk.Label(
           card,
           text=self._field("reason", request['reason'] or "-", "Reason"),
           fg="#4a5568",
           bg="white",
           font=("Helvetica", 11),
       ).pack(anchor="w", padx=20, pady=(0, 4))


       tk.Label(
           card,
           text=self._field("requested_at", request["requested_at"], "Requested At"),
           fg="#4a5568",
           bg="white",
           font=("Helvetica", 11),
       ).pack(anchor="w", padx=20, pady=(0, 10))


       button_row = tk.Frame(card, bg="white")
       button_row.pack(fill="x", padx=20, pady=(0, 16))


       ctk.CTkButton(
           button_row,
           text=self._t("approve", default="Approve"),
           fg_color="#38a169",
           hover_color="#2f855a",
           width=120,
           command=lambda r=request["delete_id"]: self.approve_delete_request(r),
       ).pack(side="left", padx=(0, 10))


       ctk.CTkButton(
           button_row,
           text=self._t("reject", default="Reject"),
           fg_color="#e53e3e",
           hover_color="#c53030",
           width=120,
           command=lambda r=request["delete_id"]: self.reject_delete_request(r),
       ).pack(side="left")


   def build_sensor_request_card(self, request):
       card = ctk.CTkFrame(
           self.requests_cards_container,
           fg_color="white",
           corner_radius=14,
           border_width=1,
           border_color="#e2e8f0",
       )
       card.pack(fill="x", pady=(0, 12))


       top_row = tk.Frame(card, bg="white")
       top_row.pack(fill="x", padx=20, pady=(16, 8))


       tk.Label(
           top_row,
           text=f"{request['bar_name']} ({request['bar_id']})",
           fg="#2d3748",
           bg="white",
           font=("Helvetica", 14, "bold"),
       ).pack(side="left")


       tk.Label(
           top_row,
           text=self._t("sensors_pending", default="Sensors Pending"),
           fg="#975a16",
           bg="#fefcbf",
           font=("Helvetica", 10),
           padx=8,
           pady=3,
       ).pack(side="right")


       tk.Label(
           card,
           text=self._field("owner", f"{request['owner_name']} ({request['owner_email']})", "Owner"),
           fg="#4a5568",
           bg="white",
           font=("Helvetica", 11),
       ).pack(anchor="w", padx=20, pady=(0, 4))


       tk.Label(
           card,
           text=self._field("requested_at", request["requested_at"], "Requested At"),
           fg="#4a5568",
           bg="white",
           font=("Helvetica", 11),
       ).pack(anchor="w", padx=20, pady=(0, 4))


       self._pack_sensor_list(card, request.get("sensors", []))


       button_row = tk.Frame(card, bg="white")
       button_row.pack(fill="x", padx=20, pady=(0, 16))


       ctk.CTkButton(
           button_row,
           text=self._t("approve", default="Approve"),
           fg_color="#38a169",
           hover_color="#2f855a",
           width=120,
           command=lambda r=request["sensor_request_id"]: self.approve_sensor_request(r),
       ).pack(side="left", padx=(0, 10))


       ctk.CTkButton(
           button_row,
           text=self._t("reject", default="Reject"),
           fg_color="#e53e3e",
           hover_color="#c53030",
           width=120,
           command=lambda r=request["sensor_request_id"]: self.reject_sensor_request(r),
       ).pack(side="left")


   def approve_request(self, request_id):
       success, message = self.controller.approve_bar_request(request_id)
       if success:
           messagebox.showinfo(self._t("success", default="Success"), message)
           self.load_requests()
       else:
           messagebox.showerror(self._t("error", default="Error"), message)


   def reject_request(self, request_id):
       success, message = self.controller.reject_bar_request(request_id)
       if success:
           messagebox.showinfo(self._t("success", default="Success"), message)
           self.load_requests()
       else:
           messagebox.showerror(self._t("error", default="Error"), message)


   def approve_transfer_request(self, transfer_id):
       success, message = self.controller.approve_transfer_request(transfer_id)
       if success:
           messagebox.showinfo(self._t("success", default="Success"), message)
           self.load_requests()
       else:
           messagebox.showerror(self._t("error", default="Error"), message)


   def reject_transfer_request(self, transfer_id):
       success, message = self.controller.reject_transfer_request(transfer_id)
       if success:
           messagebox.showinfo(self._t("success", default="Success"), message)
           self.load_requests()
       else:
           messagebox.showerror(self._t("error", default="Error"), message)


   def approve_update_request(self, update_id):
       success, message = self.controller.approve_update_request(update_id)
       if success:
           messagebox.showinfo(self._t("success", default="Success"), message)
           self.load_requests()
       else:
           messagebox.showerror(self._t("error", default="Error"), message)


   def reject_update_request(self, update_id):
       success, message = self.controller.reject_update_request(update_id)
       if success:
           messagebox.showinfo(self._t("success", default="Success"), message)
           self.load_requests()
       else:
           messagebox.showerror(self._t("error", default="Error"), message)


   def approve_delete_request(self, delete_id):
       confirmed = messagebox.askyesno(
           self._t("approve_delete_request", default="Approve Delete Request"),
           self._t(
               "approve_delete_confirm",
               default="This will permanently delete the bar and its related sensor data. Continue?",
           ),
       )
       if not confirmed:
           return


       success, message = self.controller.approve_delete_request(delete_id)
       if success:
           messagebox.showinfo(self._t("success", default="Success"), message)
           self.load_requests()
       else:
           messagebox.showerror(self._t("error", default="Error"), message)


   def reject_delete_request(self, delete_id):
       success, message = self.controller.reject_delete_request(delete_id)
       if success:
           messagebox.showinfo(self._t("success", default="Success"), message)
           self.load_requests()
       else:
           messagebox.showerror(self._t("error", default="Error"), message)


   def approve_sensor_request(self, sensor_request_id):
       success, message = self.controller.approve_sensor_add_request(sensor_request_id)
       if success:
           messagebox.showinfo(self._t("success", default="Success"), message)
           self.load_requests()
       else:
           messagebox.showerror(self._t("error", default="Error"), message)


   def reject_sensor_request(self, sensor_request_id):
       success, message = self.controller.reject_sensor_add_request(sensor_request_id)
       if success:
           messagebox.showinfo(self._t("success", default="Success"), message)
           self.load_requests()
       else:
           messagebox.showerror(self._t("error", default="Error"), message)


   def build_officer_account_request_card(self, request):
       card = ctk.CTkFrame(
           self.requests_cards_container,
           fg_color="white",
           corner_radius=14,
           border_width=1,
           border_color="#e2e8f0",
       )
       card.pack(fill="x", pady=(0, 12))


       top_row = tk.Frame(card, bg="white")
       top_row.pack(fill="x", padx=20, pady=(16, 8))


       tk.Label(
           top_row,
           text=request["new_username"],
           fg="#2d3748",
           bg="white",
           font=("Helvetica", 14, "bold"),
       ).pack(side="left")


       tk.Label(
           top_row,
           text=self._t("officer_account_pending", default="Officer Account Pending"),
           fg="#975a16",
           bg="#fefcbf",
           font=("Helvetica", 10),
           padx=8,
           pady=3,
       ).pack(side="right")


       tk.Label(
           card,
           text=self._field("new_officer_email", request["new_email"], "New Officer Email"),
           fg="#4a5568",
           bg="white",
           font=("Helvetica", 11),
       ).pack(anchor="w", padx=20, pady=(0, 4))


       tk.Label(
           card,
           text=self._field("target_district", request["district_name"], "Target District"),
           fg="#4a5568",
           bg="white",
           font=("Helvetica", 11),
       ).pack(anchor="w", padx=20, pady=(0, 4))


       tk.Label(
           card,
           text=self._field(
               "requested_by",
               f"{request['requester_name']} ({request['requester_email']})",
               "Requested By",
           ),
           fg="#4a5568",
           bg="white",
           font=("Helvetica", 11),
       ).pack(anchor="w", padx=20, pady=(0, 4))


       tk.Label(
           card,
           text=self._field("requested_at", request["requested_at"], "Requested At"),
           fg="#4a5568",
           bg="white",
           font=("Helvetica", 11),
       ).pack(anchor="w", padx=20, pady=(0, 10))


       button_row = tk.Frame(card, bg="white")
       button_row.pack(fill="x", padx=20, pady=(0, 16))


       ctk.CTkButton(
           button_row,
           text=self._t("approve", default="Approve"),
           fg_color="#38a169",
           hover_color="#2f855a",
           width=120,
           command=lambda r=request["request_id"]: self.approve_officer_account_request(r),
       ).pack(side="left", padx=(0, 10))


       ctk.CTkButton(
           button_row,
           text=self._t("reject", default="Reject"),
           fg_color="#e53e3e",
           hover_color="#c53030",
           width=120,
           command=lambda r=request["request_id"]: self.reject_officer_account_request(r),
       ).pack(side="left")


   def approve_officer_account_request(self, request_id):
       result = self.controller.approve_officer_account_request(request_id)
       if result.get("ok"):
           messagebox.showinfo(
               self._t("success", default="Success"),
               result.get("message", self._t("officer_account_created", default="Officer account created.")),
           )
           self.load_requests()
       else:
           messagebox.showerror(
               self._t("error", default="Error"),
               result.get("error", self._t("approve_officer_error", default="Could not approve request.")),
           )


   def reject_officer_account_request(self, request_id):
       result = self.controller.reject_officer_account_request(request_id)
       if result.get("ok"):
           messagebox.showinfo(
               self._t("success", default="Success"),
               result.get("message", self._t("request_rejected", default="Request rejected.")),
           )
           self.load_requests()
       else:
           messagebox.showerror(
               self._t("error", default="Error"),
               result.get("error", self._t("reject_officer_error", default="Could not reject request.")),
           )
