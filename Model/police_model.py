from mysql.connector import Error
from Model.db import Database


class PoliceModel:

    def get_stats(self) -> dict:
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute("""
                SELECT COUNT(*) AS total
                FROM sensors
                WHERE sensor_type = 'camera' AND is_active = 1
            """)
            cameras = cursor.fetchone()

            cursor.execute("""
                SELECT COUNT(*) AS total FROM (
                    SELECT b.bar_id,
                        (SELECT dr.occupancy
                         FROM distance_readings dr
                         JOIN sensors s ON dr.sensor_id = s.sensor_id
                         WHERE s.bar_id = b.bar_id AND s.sensor_type = 'distance'
                         ORDER BY dr.timestamp DESC LIMIT 1) AS occupancy,
                        (SELECT ar.adc_value
                         FROM adc_readings ar
                         JOIN sensors s ON ar.sensor_id = s.sensor_id
                         WHERE s.bar_id = b.bar_id AND s.sensor_type = 'air quality'
                           AND ar.sensor_type = 'air_quality'
                         ORDER BY ar.timestamp DESC LIMIT 1) AS aqi
                    FROM bars b
                ) latest
                WHERE occupancy IN ('busy', 'packed') OR aqi > 100
            """)
            alerts = cursor.fetchone()

            cursor.execute("SELECT COUNT(DISTINCT district_id) AS total FROM bars")
            districts = cursor.fetchone()

            cursor.execute("SELECT COUNT(*) AS total FROM bars")
            total_bars = cursor.fetchone()

            return {
                "active_cameras": cameras["total"] if cameras else 0,
                "open_alerts": alerts["total"] if alerts else 0,
                "districts_monitored": districts["total"] if districts else 0,
                "total_bars": total_bars["total"] if total_bars else 0,
            }

        except Error as e:
            print(f"Police model error (get_stats): {e}")
            return {
                "active_cameras": 0,
                "open_alerts": 0,
                "districts_monitored": 0,
                "total_bars": 0,
            }
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_bars_by_district(self) -> list[dict]:
        """
        Returns a list of districts, each containing a list of bars with
        full sensor data: occupancy, AQI, camera status, image_blob.
        Everything comes from the DB — no hardcoded values.
        """
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute("""
                SELECT
                    d.district_id,
                    d.name AS district_name,
                    b.bar_id,
                    b.name AS bar_name,
                    b.address,
                    b.capacity,
                    (SELECT dr.occupancy
                     FROM distance_readings dr
                     JOIN sensors s ON dr.sensor_id = s.sensor_id
                     WHERE s.bar_id = b.bar_id AND s.sensor_type = 'distance'
                     ORDER BY dr.timestamp DESC LIMIT 1) AS occupancy,
                    (SELECT ar.adc_value
                     FROM adc_readings ar
                     JOIN sensors s ON ar.sensor_id = s.sensor_id
                     WHERE s.bar_id = b.bar_id AND s.sensor_type = 'air quality'
                       AND ar.sensor_type = 'air_quality'
                     ORDER BY ar.timestamp DESC LIMIT 1) AS aqi,
                    (SELECT s.is_active
                     FROM sensors s
                     WHERE s.bar_id = b.bar_id AND s.sensor_type = 'camera'
                     LIMIT 1) AS camera_active,
                    (SELECT cr.image_blob
                     FROM camera_readings cr
                     JOIN sensors s ON cr.sensor_id = s.sensor_id
                     WHERE s.bar_id = b.bar_id AND s.sensor_type = 'camera'
                     ORDER BY cr.timestamp DESC LIMIT 1) AS image_blob
                FROM districts d
                JOIN bars b ON b.district_id = d.district_id
                ORDER BY d.name, b.name
            """)
            rows = cursor.fetchall()

            districts = {}
            for row in rows:
                district_id = row["district_id"]
                district_name = row["district_name"]

                occupancy = row.get("occupancy") or "empty"
                aqi = row.get("aqi") or 0
                camera_active = row.get("camera_active")

                # Determine alerts for this bar
                alerts = []
                if occupancy in ("busy", "packed"):
                    alerts.append("Crowd alert")
                if aqi > 100:
                    alerts.append(f"AQI {aqi} — Poor")

                bar = {
                    "bar_id": row["bar_id"],
                    "name": row["bar_name"],
                    "address": row.get("address") or "",
                    "capacity": row.get("capacity") or 160,
                    "occupancy": occupancy,
                    "aqi": int(aqi),
                    "camera_active": bool(camera_active),
                    "image_blob": row.get("image_blob"),
                    "alerts": alerts,
                }

                if district_id not in districts:
                    districts[district_id] = {
                        "district_name": district_name,
                        "bars": [],
                    }
                districts[district_id]["bars"].append(bar)

            return list(districts.values())

        except Error as e:
            print(f"Police model error (get_bars_by_district): {e}")
            return []
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()