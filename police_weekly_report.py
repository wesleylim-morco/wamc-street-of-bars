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

# Make the weekly report
def generate_police_weekly_report(week_start, week_end):
    data = load_police_data()
    cameras = data.get("cameras", [])
    alerts = data.get("alerts", [])

    filtered_alerts = filter_alerts(alerts, week_start, week_end)

    motion_count = 0
    intrusion_count = 0
    loitering_count = 0

    alerts_by_location = {}
    incidents = []

    # Map camera_id
    camera_lookup = {cam["id"]: cam for cam in cameras}

    for ts, alert in filtered_alerts:
        alert_type = alert.get("type")
        cam_id = alert.get("camera_id")
        cam = camera_lookup.get(cam_id, {})

        location = cam.get("location", "Unknown Location")
        bar_name = cam.get("name", "Unknown Camera")

        # Count alert types
        if alert_type == "motion":
            motion_count += 1
        elif alert_type == "intrusion":
            intrusion_count += 1
        elif alert_type == "loitering":
            loitering_count += 1

        # Count alerts per location
        alerts_by_location.setdefault(location, 0)
        alerts_by_location[location] += 1


        incidents.append({
            "timestamp": ts.isoformat(),
            "camera": bar_name,
            "location": location,
            "type": alert_type,
            "message": alert.get("message")
        })


    cameras_active = sum(1 for cam in cameras if cam.get("is_active"))
    cameras_with_alerts = sum(1 for cam in cameras if cam.get("has_alert"))

    report = {
        "week_start": week_start.date().isoformat(),
        "week_end": (week_end - timedelta(days=1)).date().isoformat(),

        "camera_health": {
            "total_cameras": len(cameras),
            "active_cameras": cameras_active,
            "cameras_with_alerts": cameras_with_alerts
        },

        "alert_statistics": {
            "total_alerts": len(filtered_alerts),
            "motion": motion_count,
            "intrusion": intrusion_count,
            "loitering": loitering_count
        },

        "alerts_by_location": alerts_by_location,

        "detailed_incidents": incidents
    }

    return report



def save_report(report):
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=4)
    print(f"[OK] Police weekly report saved to {OUTPUT_PATH}")



if __name__ == "__main__":
    today = datetime.now()
    week_end = datetime(today.year, today.month, today.day)
    week_start = week_end - timedelta(days=7)

    print(f"Generating police weekly report for {week_start.date()} to {week_end.date()}...")

    report = generate_police_weekly_report(week_start, week_end)
    save_report(report)

    print(json.dumps(report, indent=4))