import tkinter as tk
from tkinter import messagebox
import requests
import cv2
import numpy as np
from PIL import Image, ImageTk
import threading
import mysql.connector


class ESP32CamViewer:
    def __init__(self, root):
        self.root = root
        self.root.title("ESP32-CAM Live Viewer + Sensor Data")
        self.root.geometry("900x760")

        self.running = False
        self.thread = None
        self.latest_frame = None

        # MySQL settings
        self.db_config = {
            "host": "localhost",
            "port": 3307,
            "user": "root",
            "password": "",
            "database": "esp32_database"
        }

        tk.Label(root, text="ESP32-CAM Stream URL:").pack(pady=5)

        self.url_entry = tk.Entry(root, width=70)
        self.url_entry.pack(pady=5)

        self.url_entry.insert(0, "http://192.168.68.168:81/stream")

        button_frame = tk.Frame(root)
        button_frame.pack(pady=10)

        self.start_button = tk.Button(
            button_frame,
            text="Start Stream",
            width=15,
            command=self.start_stream
        )
        self.start_button.grid(row=0, column=0, padx=5)

        self.stop_button = tk.Button(
            button_frame,
            text="Stop Stream",
            width=15,
            command=self.stop_stream
        )
        self.stop_button.grid(row=0, column=1, padx=5)

        self.video_label = tk.Label(root, bg="black")
        self.video_label.pack(expand=True, fill="both", padx=10, pady=10)

        self.status_label = tk.Label(root, text="Status: Not connected")
        self.status_label.pack(pady=5)

        # Sensor data section
        sensor_frame = tk.LabelFrame(
            root,
            text="Latest ESP32 Sensor Data",
            padx=12,
            pady=12
        )
        sensor_frame.pack(fill="x", padx=10, pady=10)

        self.pot_label = tk.Label(
            sensor_frame,
            text="Potentiometer: -- %",
            font=("Helvetica", 12)
        )
        self.pot_label.grid(row=0, column=0, padx=20, pady=5, sticky="w")

        self.light_label = tk.Label(
            sensor_frame,
            text="Light: -- %",
            font=("Helvetica", 12)
        )
        self.light_label.grid(row=0, column=1, padx=20, pady=5, sticky="w")

        self.distance_label = tk.Label(
            sensor_frame,
            text="Distance: -- cm",
            font=("Helvetica", 12)
        )
        self.distance_label.grid(row=0, column=2, padx=20, pady=5, sticky="w")

        self.time_label = tk.Label(
            sensor_frame,
            text="Last update: --",
            font=("Helvetica", 10),
            fg="gray"
        )
        self.time_label.grid(row=1, column=0, columnspan=3, padx=20, pady=5, sticky="w")

        self.db_status_label = tk.Label(
            sensor_frame,
            text="Database: Not loaded",
            font=("Helvetica", 10),
            fg="gray"
        )
        self.db_status_label.grid(row=2, column=0, columnspan=3, padx=20, pady=5, sticky="w")

        self.root.protocol("WM_DELETE_WINDOW", self.close_app)

        # Start loading sensor data automatically
        self.load_sensor_data()

    def start_stream(self):
        if self.running:
            return

        stream_url = self.url_entry.get().strip()

        if not stream_url:
            messagebox.showerror("Error", "Enter the ESP32-CAM stream URL.")
            return

        self.running = True
        self.status_label.config(text="Status: Connecting...")

        self.thread = threading.Thread(
            target=self.read_mjpeg_stream,
            args=(stream_url,),
            daemon=True
        )
        self.thread.start()

        self.update_gui()

    def read_mjpeg_stream(self, stream_url):
        try:
            response = requests.get(stream_url, stream=True, timeout=10)

            if response.status_code != 200:
                self.status_label.config(
                    text=f"Status: HTTP error {response.status_code}"
                )
                self.running = False
                return

            self.status_label.config(text="Status: Connected")

            bytes_data = b""

            for chunk in response.iter_content(chunk_size=1024):
                if not self.running:
                    break

                bytes_data += chunk

                start = bytes_data.find(b"\xff\xd8")
                end = bytes_data.find(b"\xff\xd9")

                if start != -1 and end != -1:
                    jpg = bytes_data[start:end + 2]
                    bytes_data = bytes_data[end + 2:]

                    img_array = np.frombuffer(jpg, dtype=np.uint8)
                    frame = cv2.imdecode(img_array, cv2.IMREAD_COLOR)

                    if frame is not None:
                        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                        self.latest_frame = frame

        except requests.exceptions.RequestException as e:
            self.status_label.config(text="Status: Connection failed")
            print("Stream error:", e)
            self.running = False

    def update_gui(self):
        if self.running and self.latest_frame is not None:
            frame = cv2.resize(self.latest_frame, (800, 480))

            image = Image.fromarray(frame)
            photo = ImageTk.PhotoImage(image=image)

            self.video_label.config(image=photo)
            self.video_label.image = photo

        if self.running:
            self.root.after(30, self.update_gui)

    def load_sensor_data(self):
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)

            cursor.execute("""
                SELECT sensor_value, light_value, distance_cm, created_at
                FROM sensor_data
                ORDER BY created_at DESC
                LIMIT 1
            """)

            row = cursor.fetchone()

            cursor.close()
            conn.close()

            if row:
                self.pot_label.config(
                    text=f"Potentiometer: {row['sensor_value']} %"
                )

                self.light_label.config(
                    text=f"Light: {row['light_value']} %"
                )

                self.distance_label.config(
                    text=f"Distance: {row['distance_cm']} cm"
                )

                self.time_label.config(
                    text=f"Last update: {row['created_at']}"
                )

                self.db_status_label.config(
                    text="Database: Connected",
                    fg="green"
                )
            else:
                self.db_status_label.config(
                    text="Database: Connected, but no sensor data found",
                    fg="orange"
                )

        except mysql.connector.Error as e:
            self.db_status_label.config(
                text="Database: Connection failed",
                fg="red"
            )
            print("Database error:", e)

        # Reload sensor data every 5 seconds
        self.root.after(5000, self.load_sensor_data)

    def stop_stream(self):
        self.running = False
        self.latest_frame = None
        self.video_label.config(image="")
        self.status_label.config(text="Status: Stopped")

    def close_app(self):
        self.stop_stream()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = ESP32CamViewer(root)
    root.mainloop()