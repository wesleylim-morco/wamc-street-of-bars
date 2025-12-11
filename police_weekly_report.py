import json
from pathlib import Path
from datetime import datetime, timedelta

POLICE_DATA_PATH = Path("Json Data/police.json")
OUTPUT_PATH = Path("Json Data/police_weekly_report.json")


def load_police_data():
    if not POLICE_DATA_PATH.exists():
        print(f"[ERROR] {POLICE_DATA_PATH} not found.")
        return {"cameras": [], "alerts": []}

    with POLICE_DATA_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def filter_alerts(alerts, week_start: datetime, week_end: datetime):
    result = []
    for alert in alerts:
        ts_str = alert.get("timestamp")
        if not ts_str:
            continue
        try:
            ts = datetime.strptime(ts_str, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue

        if week_start <= ts < week_end:
            result.append((ts, alert))
    return result
