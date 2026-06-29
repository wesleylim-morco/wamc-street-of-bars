"""
this makes FAKE sensor data for the bars (occupancy, air quality, lighting) across the last 7 days.

Run: python generate_readings.py

It creates/overwrites:Json Data/sensor_readings.json
Rerun it anytime you want fresh data. It always uses today's date, so the council reports never show empty.
"""
 
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

from Helpers.app_paths import data_path
 
# Changeable configs
DAYS_BACK = 90 # how many nights of history to generate.
SNAPSHOT_HOUR = 22 # the newest reading lands on this hour
 
# Bar id -> capacity (from bars.json)
CAPACITIES = {1: 120, 2: 90, 3: 200, 4: 110, 5: 80, 6: 140, 7: 130, 8: 180}
 
# Each venue's character. >1 = busy/popular (alert-prone),
# <1 = quiet (usually normal). This is what makes different bars sit in
# DIFFERENT status bands at the same time, instead of all-Normal / all-Alert.
POPULARITY = {1: 0.80, 2: 0.65, 3: 1.20, 4: 0.78, 5: 0.55, 6: 1.05, 7: 0.72, 8: 1.12}
 
# Vintage Pub keeps its poor-air spikes so an air alert is always demonstrable
BAD_AIR_BARS = {5}
 
# Typical busyness by hour, as a fraction of capacity (before popularity)
HOUR_BUSYNESS = {18: 0.30, 19: 0.40, 20: 0.55, 21: 0.70,
                 22: 0.85, 23: 0.92, 0: 0.95, 1: 0.75, 2: 0.45}
 
 
def is_operating_hour(hour: int) -> bool:
    return hour >= 18 or hour <= 2
 
 
def most_recent_snapshot(now: datetime) -> datetime:
    anchor = now.replace(hour=SNAPSHOT_HOUR, minute=0, second=0, microsecond=0)
    if anchor > now:
        anchor -= timedelta(days=1)
    return anchor
 
 
def generate():
    readings = []
    end = most_recent_snapshot(datetime.now())
 
    for bar_id, capacity in CAPACITIES.items():
        pop = POPULARITY.get(bar_id, 1.0)
        t = end
        for _ in range(DAYS_BACK * 24):          # walk back hour by hour
            hour = t.hour
            if is_operating_hour(hour):
                busy = HOUR_BUSYNESS.get(hour, 0.4)
 
                # Occupancy = capacity * hourly busyness * venue popularity * noise
                occ = int(capacity * busy * pop * random.uniform(0.88, 1.10))
                occ = max(0, occ)
 
                # AQI rises with crowding; mostly Good/Moderate
                aqi = int(28 + busy * 45 + random.uniform(-8, 12))
                if bar_id in BAD_AIR_BARS and random.random() < 0.30:
                    aqi = int(random.uniform(105, 150))   # poor spike
                aqi = max(10, aqi)
 
                ldr = int(random.uniform(20, 60))         # ambient light level
 
                readings.append({
                    "bar_id": bar_id,
                    "timestamp": t.isoformat(timespec="seconds"),
                    "occupancy": occ,
                    "aqi": aqi,
                    "ldr": ldr,
                })
            t -= timedelta(hours=1)
 
    readings.sort(key=lambda r: (r["bar_id"], r["timestamp"]), reverse=True)
 
    out_path = data_path("sensor_readings.json")
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"readings": readings}, f, indent=2)
 
    print(f"Wrote {len(readings)} readings to {out_path}")
 
 
if __name__ == "__main__":
    generate()
