# WAMC

WAMC is a Python desktop application built with Tkinter and CustomTkinter. The current version uses local JSON files in `Json Data/` for users, bars, sensor readings, cameras, and saved camera captures.

## Requirements

- Python 3.10 or newer
- The Python packages listed in `requirements.txt`

## 1. Open the Project Folder

Open a terminal in this project folder. The app currently uses relative paths for its JSON and image files, so run commands from the repository root:

```bash
cd /path/to/pii25-wamc
```

## 2. Create and Activate a Virtual Environment

Mac/Linux:

```bash
python3 -m venv venv
source venv/bin/activate
```

Windows:

```bash
python -m venv venv
venv\Scripts\activate
```

## 3. Install Dependencies

```bash
pip install -r requirements.txt
```

## 4. Optional: Refresh Sensor Data

The repository includes sample sensor readings. To regenerate fresh fake readings for the dashboard and reports, run:

```bash
python Helpers/generate_readings.py
```

On Mac/Linux, if `python` does not work, use:

```bash
python3 Helpers/generate_readings.py
```

This overwrites `Json Data/sensor_readings.json`.

## 5. Run the Application

```bash
python main.py
```

On Mac/Linux, if `python` does not work, use:

```bash
python3 main.py
```
