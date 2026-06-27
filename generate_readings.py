"""
this makes FAKE sensor data for the bars (occupancy, air quality, lighting) across the last 7 days.

Run: python generate_readings.py

It creates/overwrites:Json Data/sensor_readings.json
Rerun it anytime you want fresh data. It always uses today's date, so the council reports never show empty.
"""
 
import json
import os
import random
from datetime import datetime, timedelta
 
# Deterministic output so re-runs are reproducible (and reviewable in git)
random.seed(42)
 
# Bar id -> capacity, taken straight from bars.json
CAPACITIES = {1: 120, 2: 90, 3: 200, 4: 110, 5: 80, 6: 140, 7: 130, 8: 180}
 
# A couple of bars are intentionally "problematic" so the council
# dashboard's ALERTS section has something real to flag:
OVERCROWD_BARS = {3}   # Sky Lounge regularly pushes past capacity
BAD_AIR_BARS   = {5}   # Vintage Pub has poor air-quality spikes
 
# Nightlife operating hours: 18:00 -> 02:59
def is_operating_hour(hour: int) -> bool:
    return hour >= 18 or hour <= 2
 
# How busy a bar typically is at a given hour (fraction of capacity)
HOUR_BUSYNESS = {18: 0.30, 19: 0.40, 20: 0.55, 21: 0.70,
                 22: 0.85, 23: 0.92, 0: 0.95, 1: 0.75, 2: 0.45}
 
DAYS_BACK = 7          # generate a full week of history
STEP_HOURS = 1         # one reading every hour (full by-hour charts)
 
 
def generate():
    readings = []
    now = datetime.now().replace(minute=0, second=0, microsecond=0)
 
    for bar_id, capacity in CAPACITIES.items():
        t = now
        # Walk backwards in 2-hour steps across the last week
        for _ in range((DAYS_BACK * 24) // STEP_HOURS):
            hour = t.hour
            if is_operating_hour(hour):
                busy = HOUR_BUSYNESS.get(hour, 0.4)
 
                # Occupancy: busyness * capacity, plus noise
                occ = int(capacity * busy * random.uniform(0.85, 1.10))
                if bar_id in OVERCROWD_BARS and random.random() < 0.35:
                    occ = int(capacity * random.uniform(1.02, 1.18))  # over capacity
                occ = max(0, occ)
 
                # AQI: rises with crowding; mostly Good/Moderate
                aqi = int(28 + busy * 45 + random.uniform(-8, 12))
                if bar_id in BAD_AIR_BARS and random.random() < 0.30:
                    aqi = int(random.uniform(105, 150))  # Poor spike
                aqi = max(10, aqi)
 
                # LDR: ambient light level 0-100 (lower late at night)
                ldr = int(random.uniform(20, 60))
 
                readings.append({
                    "bar_id": bar_id,
                    "timestamp": t.isoformat(timespec="seconds"),
                    "occupancy": occ,
                    "aqi": aqi,
                    "ldr": ldr,
                })
            t -= timedelta(hours=STEP_HOURS)
 
    # Newest first is convenient for "latest reading" lookups
    readings.sort(key=lambda r: (r["bar_id"], r["timestamp"]), reverse=True)
 
    out_dir = "Json Data"
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "sensor_readings.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"readings": readings}, f, indent=2)
 
    print(f"Wrote {len(readings)} readings to {out_path}")
 
 
if __name__ == "__main__":
    generate()