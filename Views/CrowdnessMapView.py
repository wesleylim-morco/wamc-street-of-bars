import tkinter as tk
from datetime import datetime


class MapView(tk.Frame):
    def __init__(self, master: tk.Misc, controller):
        super().__init__(master, bg="white")

        self.controller = controller
        # convenience references
        self.root = master
        self.model = getattr(controller, "model", None)

        self.canvas = None
        self.bar_list_frame = None
        self.bar_listbox = None
        self.update_label = None

        self.create_widgets()
        # call refresh only if model provides necessary data
        try:
            self.refresh()
        except Exception:
            pass

    def create_widgets(self):
        header_frame = tk.Frame(
            self, 
            bg="#1e293b", 
            height=80,
            )
        header_frame.pack(fill=tk.X, padx=10, pady=10)
        header_frame.pack_propagate(False)

        title_label = tk.Label(
            header_frame,
            text="🗺️  Live Bar Crowdedness Map",
            font=("Arial", 24, "bold"),
            bg="#1e293b",
            fg="#e0e7ff",
        )
        title_label.pack(side=tk.LEFT, padx=20, pady=10)

        # show last updated if available
        last_text = "Last updated: --:--:--"
        try:
            last_text = f"Last updated: {self.model.last_update.strftime('%H:%M:%S')}"
        except Exception:
            pass



        self.update_label = tk.Label(
            header_frame,
            text=last_text,
            font=("Arial", 11),
            bg="#1e293b",
            fg="#c4b5fd",
        )
        # Back button (returns to previous view saved by the controller)
        self.back_btn = tk.Button(
            header_frame,
            text="← Back",
            font=("Arial", 11),
            bg="#334155",
            fg="white",
            relief=tk.FLAT,
            padx=10,
            pady=6,
            cursor="hand2",
            command=self._on_back_clicked
        )
        self.back_btn.pack(side=tk.RIGHT, padx=(10, 5), pady=10)

        self.update_label.pack(side=tk.RIGHT, padx=(0, 10), pady=10)

        main_frame = tk.Frame(
            self, 
            bg="#0f172a",
            )
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        map_frame = tk.Frame(
            main_frame, 
            bg="#1e293b", 
            relief=tk.RIDGE, 
            bd=3,
            )
        map_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))

        self.canvas = tk.Canvas(
            map_frame,
            bg="#1e293b",
            highlightthickness=0,
        )
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.canvas.bind('<Configure>', self.on_canvas_resize)

        sidebar_frame = tk.Frame(
            main_frame, 
            bg="#1e293b", 
            width=350, 
            relief=tk.RIDGE, 
            bd=3,
            )
        sidebar_frame.pack(side=tk.RIGHT, fill=tk.Y)
        sidebar_frame.pack_propagate(False)

        legend_label = tk.Label(
            sidebar_frame,
            text="📊 Crowdedness Levels",
            font=("Arial", 14, "bold"),
            bg="#1e293b",
            fg="#e0e7ff",
        )
        legend_label.pack(pady=10)

        for _, level in (getattr(self.model, "crowd_levels", {}) or {}).items():
            level_frame = tk.Frame(
                sidebar_frame, 
                bg="#334155", 
                relief=tk.RAISED, 
                bd=1,
                )
            level_frame.pack(fill=tk.X, padx=10, pady=3)

            icon_label = tk.Label(
                level_frame,
                text=level['icon'],
                font=("Arial", 16),
                bg=level['color'],
                width=3,
                relief=tk.RAISED,
                bd=2,
            )
            icon_label.pack(side=tk.LEFT, padx=5, pady=5)

            text_frame = tk.Frame(
                level_frame, 
                bg="#334155",
                )
            text_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)

            tk.Label(
                text_frame,
                text=level['label'],
                font=("Arial", 11, "bold"),
                bg="#334155",
                fg="white",
                anchor=tk.W,
            ).pack(fill=tk.X)

            tk.Label(
                text_frame,
                text=level['range'],
                font=("Arial", 9),
                bg="#334155",
                fg="#c4b5fd",
                anchor=tk.W,
            ).pack(fill=tk.X)

        tk.Label(
            sidebar_frame,
            text="📍 All Bars",
            font=("Arial", 14, "bold"),
            bg="#1e293b",
            fg="#e0e7ff",
        ).pack(pady=(20, 10))

        list_container = tk.Frame(
            sidebar_frame, 
            bg="#1e293b",
            )
        list_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        scrollbar = tk.Scrollbar(list_container)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.bar_listbox = tk.Canvas(
            list_container,
            bg="#1e293b",
            highlightthickness=0,
            yscrollcommand=scrollbar.set,
        )
        self.bar_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.bar_listbox.yview)

        self.bar_list_frame = tk.Frame(
            self.bar_listbox, 
            bg="#1e293b",
            )
        self.bar_listbox.create_window((0, 0), window=self.bar_list_frame, anchor=tk.NW)

    def draw_map(self):
        self.canvas.delete("all")
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()

        if width <= 1 or height <= 1:
            return

        for i in range(0, width, 50):
            self.canvas.create_line(i, 0, i, height, fill="#334155", width=1)
        for i in range(0, height, 50):
            self.canvas.create_line(0, i, width, i, fill="#334155", width=1)

        # Use mapBars from model (loaded from map_data.json with positions)
        bars = getattr(self.model, "mapBars", []) or []
        for bar in bars:
            # Skip bars without x/y coordinates
            if 'x' not in bar or 'y' not in bar:
                continue
            
            try:
                x = float(bar['x']) * width
                y = float(bar['y']) * height
            except (TypeError, ValueError):
                continue

            try:
                percentage = self.model.occupancy_percentage(bar)
                level = self.model.get_crowd_level(percentage)
                color = self.model.crowd_levels[level]['color']
                icon = self.model.crowd_levels[level]['icon']
            except Exception:
                percentage = 0
                color = "#64748b"
                icon = "•"

            if percentage > 70:
                self.canvas.create_oval(
                    x - 35,
                    y - 35,
                    x + 35,
                    y + 35,
                    fill="",
                    outline=color,
                    width=2,
                )

            self.canvas.create_oval(
                x - 25,
                y - 25,
                x + 25,
                y + 25,
                fill=color,
                outline="white",
                width=3,
                tags=("marker", f"bar_{bar['id']}"),
            )

            self.canvas.create_text(
                x,
                y,
                text=icon,
                font=("Arial", 20),
                tags=("marker", f"bar_{bar['id']}"),
            )

            self.canvas.create_text(
                x,
                y + 35,
                text=bar['name'],
                font=("Arial", 10, "bold"),
                fill="white",
                tags=("marker", f"bar_{bar['id']}"),
            )

            try:
                trend = self.model.get_trend(bar['current_occupancy'], bar['previous_occupancy'])
            except Exception:
                trend = 'stable'
            if trend == 'up':
                self.canvas.create_text(x + 20, y - 20, text="↑", fill="#ef4444", font=("Arial", 16, "bold"))
            elif trend == 'down':
                self.canvas.create_text(x + 20, y - 20, text="↓", fill="#10b981", font=("Arial", 16, "bold"))

            try:
                self.canvas.tag_bind(f"bar_{bar['id']}", '<Button-1>', lambda e, b=bar: self.show_bar_details(b))
            except Exception:
                pass

    def show_bar_details(self, bar):
        self.selected_bar = bar

        popup = tk.Toplevel(self)
        popup.title(bar['name'])
        popup.geometry("400x500")
        popup.configure(bg="#1e293b")
        popup.resizable(False, False)

        percentage = self.model.occupancy_percentage(bar)
        level = self.model.get_crowd_level(percentage)
        color = self.model.crowd_levels[level]['color']

        tk.Label(
            popup,
            text=bar['name'],
            font=("Arial", 18, "bold"),
            bg="#1e293b",
            fg="white",
        ).pack(pady=15)

        info_frame = tk.Frame(popup, bg="#334155", relief=tk.RAISED, bd=2)
        info_frame.pack(fill=tk.X, padx=20, pady=10)

        tk.Label(
            info_frame,
            text=f"Current Occupancy: {bar['current_occupancy']} / {bar['capacity']}",
            font=("Arial", 12),
            bg="#334155",
            fg="white",
        ).pack(pady=10)

        progress_frame = tk.Frame(info_frame, bg="#475569", height=30)
        progress_frame.pack(fill=tk.X, padx=10, pady=10)
        progress_frame.pack_propagate(False)

        fill_width = int((percentage / 100) * 360)
        tk.Frame(
            progress_frame,
            bg=color,
            width=fill_width,
            height=30,
        ).place(x=0, y=0)

        tk.Label(
            progress_frame,
            text=f"{int(percentage)}% Full",
            font=("Arial", 12, "bold"),
            bg=color if percentage > 50 else "#475569",
            fg="white",
        ).place(relx=0.5, rely=0.5, anchor=tk.CENTER)

        status_frame = tk.Frame(popup, bg="#334155", relief=tk.RAISED, bd=2)
        status_frame.pack(fill=tk.X, padx=20, pady=10)

        tk.Label(
            status_frame,
            text=f"Status: {self.model.crowd_levels[level]['icon']} {self.model.crowd_levels[level]['label']}",
            font=("Arial", 14, "bold"),
            bg="#334155",
            fg=color,
        ).pack(pady=10)

        trend = self.model.get_trend(bar['current_occupancy'], bar['previous_occupancy'])
        trend_text = {
            'up': '↑ Filling up',
            'down': '↓ Emptying',
            'stable': '— Stable',
        }
        trend_color = {
            'up': '#ef4444',
            'down': '#10b981',
            'stable': '#fbbf24',
        }

        tk.Label(
            status_frame,
            text=f"Trend: {trend_text[trend]}",
            font=("Arial", 11),
            bg="#334155",
            fg=trend_color[trend],
        ).pack(pady=5)

        try:
            seconds_ago = int((datetime.now() - bar['last_checkin']).total_seconds())
        except Exception:
            seconds_ago = 0
        tk.Label(
            status_frame,
            text=f"Last check-in: {seconds_ago}s ago",
            font=("Arial", 10),
            bg="#334155",
            fg="#c4b5fd",
        ).pack(pady=5)

        if bar['wait_time'] > 0:
            tk.Label(
                status_frame,
                text=f"⏱️ Est. Wait Time: {bar['wait_time']} min",
                font=("Arial", 11),
                bg="#334155",
                fg="#fb923c",
            ).pack(pady=5)

        rec_bg = '#10b98150' if percentage < 40 else '#fbbf2450' if percentage < 70 else '#ef444450'
        rec_frame = tk.Frame(popup, bg=rec_bg, relief=tk.RAISED, bd=2)
        rec_frame.pack(fill=tk.X, padx=20, pady=10)

        if percentage < 40:
            rec_text = "✨ Great time to visit! Plenty of space available."
        elif percentage < 70:
            rec_text = "👍 Moderately busy. Still a good time to go."
        else:
            rec_text = "⚠️ Very busy right now. Expect crowds!"

        tk.Label(
            rec_frame,
            text=rec_text,
            font=("Arial", 10),
            bg=rec_bg,
            fg="white",
            wraplength=350,
            justify=tk.LEFT,
        ).pack(pady=15, padx=10)

        tk.Button(
            popup,
            text="Close",
            font=("Arial", 11, "bold"),
            bg="#6366f1",
            fg="white",
            command=popup.destroy,
            relief=tk.RAISED,
            bd=2,
            padx=20,
            pady=5,
        ).pack(pady=20)

    def update_bar_list(self):
        for widget in self.bar_list_frame.winfo_children():
            widget.destroy()

        # Get sorted bars from model
        try:
            bars = self.model.sorted_bars_by_occupancy() if hasattr(self.model, 'sorted_bars_by_occupancy') else (getattr(self.model, 'mapBars', []) or [])
        except Exception:
            bars = getattr(self.model, 'mapBars', []) or []
        
        for bar in bars:
            try:
                percentage = self.model.occupancy_percentage(bar)
                level = self.model.get_crowd_level(percentage)
                color = self.model.crowd_levels[level]['color']
            except Exception:
                percentage = 0
                color = '#64748b'

            bar_frame = tk.Frame(self.bar_list_frame, bg="#334155", relief=tk.RAISED, bd=2)
            bar_frame.pack(fill=tk.X, pady=3)

            tk.Label(
                bar_frame,
                text=bar['name'],
                font=("Arial", 10, "bold"),
                bg="#334155",
                fg="white",
                anchor=tk.W,
            ).pack(fill=tk.X, padx=10, pady=(5, 0))

            progress_container = tk.Frame(bar_frame, bg="#475569", height=15)
            progress_container.pack(fill=tk.X, padx=10, pady=(3, 5))
            progress_container.pack_propagate(False)

            fill_width = int((percentage / 100) * 310)
            tk.Frame(
                progress_container,
                bg=color,
                width=fill_width,
                height=15,
            ).place(x=0, y=0)

            tk.Label(
                progress_container,
                text=f"{int(percentage)}%",
                font=("Arial", 8, "bold"),
                bg=color if percentage > 30 else "#475569",
                fg="white",
            ).place(relx=0.95, rely=0.5, anchor=tk.E)

            bar_frame.bind('<Button-1>', lambda e, b=bar: self.show_bar_details(b))

        self.bar_list_frame.update_idletasks()
        self.bar_listbox.config(scrollregion=self.bar_listbox.bbox("all"))

    def update_last_update_label(self, timestamp):
        if self.update_label:
            self.update_label.config(text=f"Last updated: {timestamp.strftime('%H:%M:%S')}")

    def refresh(self):
        self.draw_map()
        self.update_bar_list()

        def _delayed_refresh():
            try:
                self.draw_map()
                self.update_bar_list()
            except Exception:
                pass
        self.after(150, _delayed_refresh)

    def on_canvas_resize(self, event):
        self.draw_map()

    def _on_back_clicked(self):
        try:
            if hasattr(self.controller, "go_back_to_previous"):
                self.controller.go_back_to_previous()
        except Exception:
            pass