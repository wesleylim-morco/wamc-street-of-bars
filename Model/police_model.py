from datetime import datetime
from Model.db import Database

Error = Exception


class PoliceModel:
    def create_officer_account(
        self,
        creator_email: str,
        username: str,
        email: str,
        password: str,
        confirm: str,
    ) -> dict:
        username = (username or "").strip()
        email = (email or "").strip().lower()
        password = (password or "").strip()
        confirm = (confirm or "").strip()
        creator_email = (creator_email or "").strip().lower()

        if not username:
            return {"ok": False, "error": "Name is required."}
        if not email:
            return {"ok": False, "error": "Email is required."}
        if not password:
            return {"ok": False, "error": "Password is required."}
        if not confirm:
            return {"ok": False, "error": "Please confirm the password."}
        if password != confirm:
            return {"ok": False, "error": "Passwords do not match."}

        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute(
                """
                SELECT ois.station_id, ps.name AS station_name, d.name AS district_name
                FROM officers_in_station ois
                JOIN police_stations ps ON ps.station_id = ois.station_id
                JOIN districts d ON d.district_id = ps.district_id
                WHERE LOWER(ois.email) = LOWER(%s)
                ORDER BY ois.officers_in_station_id
                """,
                (creator_email,),
            )
            stations = cursor.fetchall()
            if not stations:
                return {
                    "ok": False,
                    "error": "Your officer account is not assigned to a station.",
                }

            cursor.execute(
                "SELECT email FROM users WHERE LOWER(email) = %s LIMIT 1",
                (email,),
            )
            if cursor.fetchone():
                return {"ok": False, "error": "Email already registered."}

            cursor.execute(
                "SELECT username FROM users WHERE username = %s LIMIT 1",
                (username,),
            )
            if cursor.fetchone():
                return {"ok": False, "error": "Username already registered."}

            cursor.execute(
                """
                INSERT INTO users (
                    email, username, password, role, station_id,
                    approval_status, created_at, approved_at
                )
                VALUES (%s, %s, %s, 'officer', %s, 'approved', NOW(), NOW())
                """,
                (email, username, password, str(stations[0]["station_id"])),
            )

            for station in stations:
                cursor.execute(
                    """
                    INSERT INTO officers_in_station (email, station_id)
                    VALUES (%s, %s)
                    """,
                    (email, station["station_id"]),
                )

            conn.commit()
            district_names = ", ".join(
                station["district_name"] for station in stations
            )
            return {
                "ok": True,
                "message": (
                    f"Officer account created for {district_names}."
                ),
            }

        except Error as e:
            if conn:
                conn.rollback()
            print(f"Police model error (create_officer_account): {e}")
            return {"ok": False, "error": str(e)}
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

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
                         FROM aqi_readings ar
                         JOIN sensors s ON ar.sensor_id = s.sensor_id
                         WHERE s.bar_id = b.bar_id AND s.sensor_type = 'air quality'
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

            cursor.execute("""
                SELECT COUNT(*) AS total FROM camera_readings
                WHERE image_blob IS NOT NULL
            """)
            recent = cursor.fetchone()

            return {
                "active_cameras": cameras["total"] if cameras else 0,
                "open_alerts": alerts["total"] if alerts else 0,
                "districts_monitored": districts["total"] if districts else 0,
                "total_bars": total_bars["total"] if total_bars else 0,
                "recent_captures": recent["total"] if recent else 0,
            }

        except Error as e:
            print(f"Police model error (get_stats): {e}")
            return {
                "active_cameras": 0,
                "open_alerts": 0,
                "districts_monitored": 0,
                "total_bars": 0,
                "recent_captures": 0,
            }
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_all_cameras(self) -> list[dict]:
        """
        Returns all camera sensors with their bar info and latest frame.
        Used to populate the Camera Frames panel.
        """
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute("""
                SELECT
                    s.sensor_id,
                    s.location,
                    s.stream_url,
                    s.is_active,
                    b.bar_id,
                    b.name AS bar_name,
                    d.name AS district_name,
                    (SELECT cr.image_blob
                     FROM camera_readings cr
                     WHERE cr.sensor_id = s.sensor_id
                     ORDER BY cr.timestamp DESC LIMIT 1) AS image_blob,
                    (SELECT cr.image_ref
                     FROM camera_readings cr
                     WHERE cr.sensor_id = s.sensor_id
                     ORDER BY cr.timestamp DESC LIMIT 1) AS image_ref,
                    (SELECT cr.timestamp
                     FROM camera_readings cr
                     WHERE cr.sensor_id = s.sensor_id
                     ORDER BY cr.timestamp DESC LIMIT 1) AS latest_frame
                FROM sensors s
                JOIN bars b ON s.bar_id = b.bar_id
                JOIN districts d ON b.district_id = d.district_id
                WHERE s.sensor_type = 'camera'
                ORDER BY
                    b.name,
                    CASE
                        WHEN s.stream_url IS NOT NULL AND s.stream_url <> '' THEN 0
                        ELSE 1
                    END,
                    s.sensor_id
            """)
            rows = cursor.fetchall()

            result = []
            for row in rows:
                latest = row.get("latest_frame")
                result.append({
                    "sensor_id": row["sensor_id"],
                    "bar_id": row["bar_id"],
                    "bar_name": row["bar_name"],
                    "district_name": row["district_name"],
                    "location": row.get("location") or "",
                    "stream_url": row.get("stream_url") or "",
                    "is_active": bool(row.get("is_active")),
                    "image_blob": row.get("image_blob"),
                    "image_ref": row.get("image_ref") or "",
                    "latest_frame": latest.strftime("%Y-%m-%d %H:%M:%S") if latest else "No frames yet",
                })
            return result

        except Error as e:
            print(f"Police model error (get_all_cameras): {e}")
            return []
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_recent_captures(self, limit: int = 10) -> list[dict]:
        """
        Returns the most recent camera_readings that have an image_blob,
        with bar and sensor info. Used for the Recent Captures panel.
        """
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute("""
                SELECT
                    cr.reading_id,
                    cr.sensor_id,
                    cr.image_blob,
                    cr.image_ref,
                    cr.timestamp,
                    s.stream_url,
                    b.name AS bar_name,
                    d.name AS district_name,
                    s.location
                FROM camera_readings cr
                JOIN sensors s ON cr.sensor_id = s.sensor_id
                JOIN bars b ON s.bar_id = b.bar_id
                JOIN districts d ON b.district_id = d.district_id
                ORDER BY cr.timestamp DESC
                LIMIT %s
            """, (limit,))
            rows = cursor.fetchall()

            result = []
            for row in rows:
                ts = row.get("timestamp")
                result.append({
                    "reading_id": row["reading_id"],
                    "sensor_id": row["sensor_id"],
                    "bar_name": row["bar_name"],
                    "district_name": row["district_name"],
                    "location": row.get("location") or "",
                    "stream_url": row.get("stream_url") or "",
                    "image_ref": row.get("image_ref") or "",
                    "image_blob": row.get("image_blob"),
                    "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S") if ts else "",
                })
            return result

        except Error as e:
            print(f"Police model error (get_recent_captures): {e}")
            return []
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def take_picture(self, sensor_id: str) -> dict:
        """
        Inserts a new camera_reading row for the given sensor.
        In a real system this would trigger the IoT camera.
        For now it creates a placeholder row with a generated image_ref
        and NULL blob (blob would be filled by the IoT device).
        Returns: {"ok": True/False, "reading_id": int or None, "message": str}
        """
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            now = datetime.now()
            image_ref = f"capture_{sensor_id}_{now.strftime('%Y%m%d_%H%M%S')}.jpg"

            cursor.execute("""
                INSERT INTO camera_readings (sensor_id, image_blob, image_ref, timestamp)
                VALUES (%s, NULL, %s, %s)
            """, (sensor_id, image_ref, now))
            conn.commit()

            reading_id = cursor.lastrowid
            return {
                "ok": True,
                "reading_id": reading_id,
                "message": f"Picture captured: {image_ref}",
            }

        except Error as e:
            print(f"Police model error (take_picture): {e}")
            return {
                "ok": False,
                "reading_id": None,
                "message": f"Failed to capture: {e}",
            }
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def _ensure_officer_request_table(self, cursor):
       cursor.execute(
           """
           CREATE TABLE IF NOT EXISTS officer_account_requests (
               request_id INT AUTO_INCREMENT PRIMARY KEY,
               requester_email VARCHAR(100) NOT NULL,
               target_district_id INT NOT NULL,
               username VARCHAR(100) NOT NULL,
               new_email VARCHAR(100) NOT NULL,
               password VARCHAR(255) NOT NULL,
               status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending',
               requested_at DATETIME DEFAULT CURRENT_TIMESTAMP,
               reviewed_at DATETIME,
               reviewed_by VARCHAR(100),
               FOREIGN KEY (requester_email) REFERENCES users(email),
               FOREIGN KEY (target_district_id) REFERENCES districts(district_id)
           )
           """
       )


    def request_officer_account(
        self,
        requester_email: str,
        target_district_id: int,
        username: str,
        email: str,
        password: str,
        confirm: str,
    ) -> dict:
        username = (username or "").strip()
        email = (email or "").strip().lower()
        password = (password or "").strip()
        confirm = (confirm or "").strip()
        requester_email = (requester_email or "").strip().lower()


        if not username:
            return {"ok": False, "error": "Name is required."}
        if not email:
            return {"ok": False, "error": "Email is required."}
        if not password:
            return {"ok": False, "error": "Password is required."}
        if not confirm:
            return {"ok": False, "error": "Please confirm the password."}
        if password != confirm:
            return {"ok": False, "error": "Passwords do not match."}


        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            self._ensure_officer_request_table(cursor)


            cursor.execute(
                """
                SELECT ois.station_id, ps.district_id
                FROM officers_in_station ois
                JOIN police_stations ps ON ps.station_id = ois.station_id
                WHERE LOWER(ois.email) = LOWER(%s)
                """,
                (requester_email,),
            )
            requester_stations = cursor.fetchall()
            if not requester_stations:
                return {"ok": False, "error": "Your officer account is not assigned to a station."}


            requester_district_ids = {s["district_id"] for s in requester_stations}
            if int(target_district_id) in requester_district_ids:
                return {
                    "ok": False,
                    "error": "You can create accounts directly in your own district. Use 'Create Officer' instead.",
                }


            cursor.execute(
                "SELECT district_id, name FROM districts WHERE district_id = %s",
                (target_district_id,),
            )
            district = cursor.fetchone()
            if not district:
                return {"ok": False, "error": "Target district not found."}


            cursor.execute(
                "SELECT email FROM users WHERE LOWER(email) = %s LIMIT 1",
                (email,),
            )
            if cursor.fetchone():
                return {"ok": False, "error": "Email already registered."}


            cursor.execute(
                "SELECT username FROM users WHERE username = %s LIMIT 1",
                (username,),
            )
            if cursor.fetchone():
                return {"ok": False, "error": "Username already registered."}


            cursor.execute(
                """
                SELECT 1 FROM officer_account_requests
                WHERE LOWER(new_email) = %s AND status = 'pending'
                LIMIT 1
                """,
                (email,),
            )
            if cursor.fetchone():
                return {"ok": False, "error": "A pending request for this email already exists."}


            cursor.execute(
                """
                INSERT INTO officer_account_requests
                (requester_email, target_district_id, username, new_email, password, status, requested_at)
                VALUES (%s, %s, %s, %s, %s, 'pending', NOW())
                """,
                (requester_email, target_district_id, username, email, password),
            )
            conn.commit()
            return {"ok": True, "message": f"Request sent to officers in {district['name']}."}


        except Error as e:
            if conn:
                conn.rollback()
            print(f"Police model error (request_officer_account): {e}")
            return {"ok": False, "error": str(e)}
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()


    def get_pending_officer_requests(self, reviewer_email: str) -> list[dict]:
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            self._ensure_officer_request_table(cursor)


            cursor.execute(
                """
                SELECT
                    oar.request_id,
                    oar.requester_email,
                    u.username AS requester_name,
                    oar.target_district_id,
                    d.name AS district_name,
                    oar.username AS new_username,
                    oar.new_email,
                    oar.status,
                    oar.requested_at
                FROM officer_account_requests oar
                JOIN districts d ON d.district_id = oar.target_district_id
                JOIN users u ON LOWER(u.email) = LOWER(oar.requester_email)
                WHERE oar.status = 'pending'
                    AND oar.target_district_id IN (
                        SELECT cc.district_id
                        FROM members_per_council mpc
                        JOIN city_councils cc ON cc.council_id = mpc.council_id
                        WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                    )
                ORDER BY oar.requested_at DESC
                """,
                (reviewer_email,),
            )
            return cursor.fetchall()


        except Error as e:
            print(f"Police model error (get_pending_officer_requests): {e}")
            return []
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()


    def approve_officer_request(self, request_id: int, reviewer_email: str) -> dict:
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            self._ensure_officer_request_table(cursor)


            cursor.execute(
                """
                SELECT oar.*
                FROM officer_account_requests oar
                WHERE oar.request_id = %s
                    AND oar.status = 'pending'
                    AND oar.target_district_id IN (
                        SELECT cc.district_id
                        FROM members_per_council mpc
                        JOIN city_councils cc ON cc.council_id = mpc.council_id
                        WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                    )
                """,
                (request_id, reviewer_email),
            )
            req = cursor.fetchone()
            if not req:
                return {"ok": False, "error": "Request not found or you don't have permission."}


            cursor.execute(
                "SELECT email FROM users WHERE LOWER(email) = %s LIMIT 1",
                (req["new_email"].lower(),),
            )
            if cursor.fetchone():
                return {"ok": False, "error": "Email already registered."}


            cursor.execute(
                "SELECT username FROM users WHERE username = %s LIMIT 1",
                (req["username"],),
            )
            if cursor.fetchone():
                return {"ok": False, "error": "Username already registered."}


            cursor.execute(
                """
                SELECT station_id FROM police_stations
                WHERE district_id = %s
                LIMIT 1
                """,
                (req["target_district_id"],),
            )
            station_row = cursor.fetchone()
            if not station_row:
                return {"ok": False, "error": "No police station found in target district."}


            station_id = station_row["station_id"]


            cursor.execute(
                """
                INSERT INTO users (email, username, password, role, station_id, approval_status, created_at, approved_at)
                VALUES (%s, %s, %s, 'officer', %s, 'approved', NOW(), NOW())
                """,
                (req["new_email"], req["username"], req["password"], str(station_id)),
            )


            cursor.execute(
                """
                INSERT INTO officers_in_station (email, station_id)
                VALUES (%s, %s)
                """,
                (req["new_email"], station_id),
            )


            cursor.execute(
                """
                UPDATE officer_account_requests
                SET status = 'approved', reviewed_at = NOW(), reviewed_by = %s
                WHERE request_id = %s
                """,
                (reviewer_email, request_id),
            )


            conn.commit()
            return {"ok": True, "message": f"Officer account created for {req['username']}."}


        except Error as e:
            if conn:
                conn.rollback()
            print(f"Police model error (approve_officer_request): {e}")
            return {"ok": False, "error": str(e)}
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()


    def reject_officer_request(self, request_id: int, reviewer_email: str) -> dict:
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            self._ensure_officer_request_table(cursor)


            cursor.execute(
                """
                UPDATE officer_account_requests
                SET status = 'rejected', reviewed_at = NOW(), reviewed_by = %s
                WHERE request_id = %s
                    AND status = 'pending'
                    AND target_district_id IN (
                        SELECT cc.district_id
                        FROM members_per_council mpc
                        JOIN city_councils cc ON cc.council_id = mpc.council_id
                        WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                    )
                """,
                (reviewer_email, request_id, reviewer_email),
            )
            conn.commit()
            if cursor.rowcount == 0:
                return {"ok": False, "error": "Request not found or you don't have permission."}
            return {"ok": True, "message": "Request rejected."}


        except Error as e:
            if conn:
                conn.rollback()
            print(f"Police model error (reject_officer_request): {e}")
            return {"ok": False, "error": str(e)}
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()


    def get_all_districts(self) -> list[dict]:
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT district_id, name FROM districts ORDER BY name")
            return cursor.fetchall()
        except Error as e:
            print(f"Police model error (get_all_districts): {e}")
            return []
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()



    def get_bars_by_district(self) -> list[dict]:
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
                     FROM aqi_readings ar
                     JOIN sensors s ON ar.sensor_id = s.sensor_id
                     WHERE s.bar_id = b.bar_id AND s.sensor_type = 'air quality'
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
                    "camera_active": bool(row.get("camera_active")),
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
