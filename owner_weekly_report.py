import json
from pathlib import Path
from datetime import datetime, timedelta

#Path to exesting file path
SENSOR_LOG_PATH = Path("Json Data/sensor_log.json")
#Where to save
OUTPUT_PATH = Path("Json Data/owner_weekly_report.json")

def load_sensor_log():
    if not SENSOR_LOG_PATH.exists():
        print("No sensor log found")  #come back to this
        return []

    with SENSOR_LOG_PATH.open("r", encoding="utf-8") as f: #come back to this
        return json.load(f)

#come back to this line
def air_category(aqi:float) -> str | None:
    """Classify air quality based on ranges"""
    if aqi is None:
        return None
    if aqi <= 50:
        return "Good"
    elif aqi <= 100:
        return "Moderate"
    else:
        return "Poor"

def filter_week_entries(entries, week_start: datetime, week_end: datetime):
    """
    Keep only entries (from sensor_log.json) whose timestamp is in [week_start, week_end)

    """

    filtered = []
    for e in entries:
        ts_str = e.get("timestamp")
        if not ts_str:
            continue
        try:
            ts = datetime.fromisoformat(ts_str)
        except ValueError:
            continue

        if week_start <= ts < week_end:
            filtered.append((ts, e))
    return filtered



def generate_owner_weekly_report(week_start: datetime, week_end: datetime) -> dict:
    entries = load_sensor_log()
    filtered = filter_week_entries(entries, week_start, week_end)

    ldr_vals = []
    air_vals = []
    crowd_vals = []
    low_light_events = 0

    good_air = 0
    mod_air = 0
    poor_air = 0

    staff_notifs = []

    HIGH_CROWD_THRESHOLD = 80

    for ts, e in filtered:
        # Staff notifications
        if e.get("event") == "floor_staff_notified":
            staff_notifs.append(ts.isoformat())

        # LDR
        if "ldr" in e:
            ldr = e["ldr"]
            ldr_vals.append(ldr)
            if ldr < 30:
                low_light_events += 1

        # Air Quality
        if "air" in e:
            air = e["air"]
            air_vals.append(air)
            cat = air_category(air)
            if cat == "good":
                good_air += 1
            elif cat == "moderate":
                mod_air += 1
            elif cat == "poor":
                poor_air += 1

        # Crowd / occupancy
        if "crowd" in e:
            c = e["crowd"]
            crowd_vals.append(c)

    def avg(values):
        return sum(values) / len(values) if values else 0.0

    report = {
        "week_start": week_start.date().isoformat(),
        "week_end": (week_end - timedelta(days=1)).date().isoformat(),
        "ldr_summary": {
            "avg_ldr": round(avg(ldr_vals), 2),
            "samples": len(ldr_vals),
            "low_light_events": low_light_events
        },
        "air_quality_summary": {
            "avg_aqi": round(avg(air_vals), 2),
            "samples": len(air_vals),
            "good_samples": good_air,
            "moderate_samples": mod_air,
            "poor_samples": poor_air
        },
        "crowd_summary": {
            "avg_crowd": round(avg(crowd_vals), 2),
            "samples": len(crowd_vals),
            "peak_crowd": max(crowd_vals) if crowd_vals else 0,
            "high_crowd_threshold": HIGH_CROWD_THRESHOLD,
            "high_crowd_samples": sum(1 for v in crowd_vals if v >= HIGH_CROWD_THRESHOLD)
        },
        "staff_notifications": {
            "notifications_count": len(staff_notifs),
            "notification_times": staff_notifs
        }
    }

    return report


def save_report(report: dict):
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=4)
    print(f"[OK] Saved owner weekly report to {OUTPUT_PATH}")


if __name__ == "__main__":
    today = datetime.now()
    week_end = datetime(year=today.year, month=today.month, day=today.day)
    week_start = week_end - timedelta(days=7)

    print(f"Generating owner weekly report for {week_start.date()} to {week_end.date()}...")

    report = generate_owner_weekly_report(week_start, week_end)
    save_report(report)

    #Print summary in console
    print(json.dumps(report, indent=4))