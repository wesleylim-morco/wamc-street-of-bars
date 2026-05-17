from mysql.connector import Error

from Model.db import Database


class RequestsModel:
    def __init__(self):
        self.last_error: str | None = None

    def _table_exists(self, cursor, table_name: str) -> bool:
        cursor.execute("SHOW TABLES LIKE %s", (table_name,))
        return cursor.fetchone() is not None

    def _column_exists(self, cursor, table_name: str, column_name: str) -> bool:
        cursor.execute(f"SHOW COLUMNS FROM {table_name} LIKE %s", (column_name,))
        return cursor.fetchone() is not None

    def create_bar_request(self, customer_email, bar_name, bar_address, license_type, district_id):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor()

            cursor.execute(
                """
                INSERT INTO bar_requests
                (customer_email, bar_name, bar_address, license_type, district_id, status)
                VALUES (%s, %s, %s, %s, %s, 'pending')
                """,
                (customer_email, bar_name, bar_address, license_type, district_id),
            )

            conn.commit()
            return True

        except Error as e:
            print(f"Database error while creating bar request: {e}")
            return False

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_pending_bar_requests(self, council_email):
        if not council_email:
            return []

        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute(
                """
                SELECT
                    br.request_id,
                    br.customer_email,
                    br.bar_name,
                    br.bar_address,
                    br.license_type,
                    br.district_id,
                    d.name AS district_name,
                    br.status,
                    br.submitted_at
                FROM bar_requests br
                JOIN districts d ON br.district_id = d.district_id
                WHERE br.status = 'pending'
                  AND br.district_id IN (
                      SELECT cc.district_id
                      FROM members_per_council mpc
                      JOIN city_councils cc ON cc.council_id = mpc.council_id
                      WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                  )
                ORDER BY br.submitted_at DESC
                """,
                (council_email,),
            )
            return cursor.fetchall()

        except Error as e:
            print(f"Database error while loading bar requests: {e}")
            return []

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def reject_bar_request(self, request_id, reviewed_by):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor()

            cursor.execute(
                """
                UPDATE bar_requests
                SET status = 'rejected',
                    reviewed_at = NOW(),
                    reviewed_by = %s
                WHERE request_id = %s
                  AND status = 'pending'
                  AND district_id IN (
                      SELECT cc.district_id
                      FROM members_per_council mpc
                      JOIN city_councils cc ON cc.council_id = mpc.council_id
                      WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                  )
                """,
                (reviewed_by, request_id, reviewed_by),
            )
            conn.commit()
            return cursor.rowcount > 0

        except Error as e:
            print(f"Database error while rejecting request: {e}")
            return False

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def approve_bar_request(self, request_id, reviewed_by):
        conn = None
        cursor = None

        try:
            self.last_error = None
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute(
                """
                SELECT request_id, customer_email, bar_name, bar_address, district_id
                FROM bar_requests
                WHERE request_id = %s AND status = 'pending'
                  AND district_id IN (
                      SELECT cc.district_id
                      FROM members_per_council mpc
                      JOIN city_councils cc ON cc.council_id = mpc.council_id
                      WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                  )
                """,
                (request_id, reviewed_by),
            )
            request_row = cursor.fetchone()

            if not request_row:
                return False

            cursor.execute(
                """
                SELECT COALESCE(MAX(CAST(SUBSTRING(bar_id, 4) AS UNSIGNED)), 0) AS max_bar_num
                FROM bars
                WHERE bar_id LIKE 'BAR%%'
                """
            )
            max_bar_num = (cursor.fetchone() or {}).get("max_bar_num", 0)
            next_bar_num = int(max_bar_num or 0) + 1
            new_bar_id = f"BAR{next_bar_num:02d}"

            cursor.execute(
                """
                INSERT INTO bars
                (bar_id, district_id, name, address, capacity, approval_status, approved_at, map_x, map_y)
                VALUES (%s, %s, %s, %s, %s, 'approved', NOW(), %s, %s)
                """,
                (
                    new_bar_id,
                    request_row["district_id"],
                    request_row["bar_name"],
                    request_row["bar_address"],
                    120,
                    0,
                    0,
                ),
            )

            cursor.execute(
                """
                INSERT INTO bars_in_district (district_id, bar_id)
                VALUES (%s, %s)
                """,
                (request_row["district_id"], new_bar_id),
            )

            license_id_value = None
            if self._table_exists(cursor, "licenses"):
                approved_by_col = self._column_exists(cursor, "licenses", "approved_by_user_id")
                license_sql = (
                    """
                    INSERT INTO licenses
                    (email, bar_id, approved_by_user_id, status, submitted_at, approved_at)
                    VALUES (%s, %s, %s, 'approved', NOW(), NOW())
                    """
                    if approved_by_col else
                    """
                    INSERT INTO licenses
                    (email, bar_id, status, submitted_at, approved_at)
                    VALUES (%s, %s, 'approved', NOW(), NOW())
                    """
                )
                license_params = (
                    (request_row["customer_email"], new_bar_id, reviewed_by)
                    if approved_by_col else
                    (request_row["customer_email"], new_bar_id)
                )
                cursor.execute(license_sql, license_params)
                license_id_value = cursor.lastrowid

                if self._table_exists(cursor, "licenses_per_bar"):
                    cursor.execute(
                        """
                        INSERT INTO licenses_per_bar (bar_id, email, license_id, date)
                        VALUES (%s, %s, %s, NOW())
                        """,
                        (new_bar_id, request_row["customer_email"], license_id_value),
                    )
            else:
                cursor.execute(
                    """
                    SELECT COALESCE(MAX(CAST(license_id AS UNSIGNED)), 100) AS max_license_num
                    FROM bar_ownership_history
                    WHERE license_id REGEXP '^[0-9]+$'
                    """
                )
                max_license_num = (cursor.fetchone() or {}).get("max_license_num", 100)
                next_license_num = int(max_license_num or 100) + 1
                license_id_value = str(next_license_num)

            cursor.execute(
                """
                UPDATE users
                SET role = 'bar_owner'
                WHERE email = %s
                """,
                (request_row["customer_email"],),
            )

            if self._column_exists(cursor, "bar_ownership_history", "email"):
                cursor.execute(
                    """
                    INSERT INTO bar_ownership_history
                    (email, bar_id, license_id, start_date, end_date, is_owned, notes)
                    VALUES (%s, %s, %s, NOW(), NULL, 1, 'Initial ownership after bar approval')
                    """,
                    (
                        request_row["customer_email"],
                        new_bar_id,
                        str(license_id_value) if license_id_value is not None else None,
                    ),
                )

            if self._table_exists(cursor, "users_access_bar"):
                cursor.execute(
                    """
                    INSERT INTO users_access_bar (email, bar_id)
                    VALUES (%s, %s)
                    """,
                    (request_row["customer_email"], new_bar_id),
                )

            cursor.execute(
                """
                UPDATE bar_requests
                SET status = 'approved',
                    reviewed_at = NOW(),
                    reviewed_by = %s
                WHERE request_id = %s
                """,
                (reviewed_by, request_id),
            )

            conn.commit()
            return True

        except Error as e:
            self.last_error = str(e)
            print(f"Database error while approving request: {e}")
            if conn:
                conn.rollback()
            return False

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def create_transfer_request(self, current_owner_email, new_owner_email):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute(
                """
                SELECT bar_id
                FROM bar_ownership_history
                WHERE email = %s
                  AND is_owned = 1
                  AND end_date IS NULL
                ORDER BY start_date DESC
                LIMIT 1
                """,
                (current_owner_email,),
            )
            bar_row = cursor.fetchone()

            if not bar_row:
                return False, "No owned bar found"

            bar_id = bar_row["bar_id"]

            cursor.execute(
                """
                SELECT email, role
                FROM users
                WHERE email = %s
                """,
                (new_owner_email,),
            )
            new_user = cursor.fetchone()

            if not new_user:
                return False, "User not found"

            if new_owner_email == current_owner_email:
                return False, "You cannot transfer the bar to yourself"

            if new_user["role"] != "customer":
                return False, "Target user must be a customer"

            cursor.execute(
                """
                SELECT 1
                FROM bar_ownership_history
                WHERE email = %s
                  AND is_owned = 1
                  AND end_date IS NULL
                LIMIT 1
                """,
                (new_owner_email,),
            )
            if cursor.fetchone():
                return False, "Target user already owns a bar"

            cursor.execute(
                """
                SELECT 1
                FROM bar_transfer_requests
                WHERE bar_id = %s
                  AND status = 'pending'
                LIMIT 1
                """,
                (bar_id,),
            )
            if cursor.fetchone():
                return False, "This bar already has a pending transfer request"

            cursor.execute(
                """
                INSERT INTO bar_transfer_requests
                (bar_id, current_owner_email, new_owner_email, status, requested_at)
                VALUES (%s, %s, %s, 'pending', NOW())
                """,
                (bar_id, current_owner_email, new_owner_email),
            )

            conn.commit()
            return True, "Transfer request sent to City Council"

        except Error as e:
            print(f"Database error while creating transfer request: {e}")
            return False, "Failed to create transfer request"

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_pending_transfer_requests(self, council_email):
        if not council_email:
            return []

        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute(
                """
                SELECT
                    tr.transfer_id,
                    tr.bar_id,
                    b.name AS bar_name,
                    tr.current_owner_email,
                    u1.username AS current_owner_name,
                    tr.new_owner_email,
                    u2.username AS new_owner_name,
                    tr.status,
                    tr.requested_at
                FROM bar_transfer_requests tr
                JOIN bars b ON tr.bar_id = b.bar_id
                JOIN users u1 ON tr.current_owner_email = u1.email
                JOIN users u2 ON tr.new_owner_email = u2.email
                WHERE tr.status = 'pending'
                  AND b.district_id IN (
                      SELECT cc.district_id
                      FROM members_per_council mpc
                      JOIN city_councils cc ON cc.council_id = mpc.council_id
                      WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                  )
                ORDER BY tr.requested_at DESC
                """,
                (council_email,),
            )
            return cursor.fetchall()

        except Error as e:
            print(f"Database error while loading transfer requests: {e}")
            return []

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def reject_transfer_request(self, transfer_id, reviewed_by):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor()

            cursor.execute(
                """
                UPDATE bar_transfer_requests tr
                JOIN bars b ON tr.bar_id = b.bar_id
                SET tr.status = 'rejected',
                    tr.reviewed_at = NOW(),
                    tr.reviewed_by = %s
                WHERE tr.transfer_id = %s
                  AND tr.status = 'pending'
                  AND b.district_id IN (
                      SELECT cc.district_id
                      FROM members_per_council mpc
                      JOIN city_councils cc ON cc.council_id = mpc.council_id
                      WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                  )
                """,
                (reviewed_by, transfer_id, reviewed_by),
            )

            conn.commit()
            return cursor.rowcount > 0

        except Error as e:
            print(f"Database error while rejecting transfer request: {e}")
            return False

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def approve_transfer_request(self, transfer_id, reviewed_by):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute(
                """
                SELECT tr.transfer_id, tr.bar_id, tr.current_owner_email, tr.new_owner_email
                FROM bar_transfer_requests tr
                JOIN bars b ON tr.bar_id = b.bar_id
                WHERE tr.transfer_id = %s
                  AND tr.status = 'pending'
                  AND b.district_id IN (
                      SELECT cc.district_id
                      FROM members_per_council mpc
                      JOIN city_councils cc ON cc.council_id = mpc.council_id
                      WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                  )
                """,
                (transfer_id, reviewed_by),
            )
            request_row = cursor.fetchone()

            if not request_row:
                return False

            bar_id = request_row["bar_id"]
            current_owner_email = request_row["current_owner_email"]
            new_owner_email = request_row["new_owner_email"]

            cursor.execute(
                """
                SELECT 1
                FROM bar_ownership_history
                WHERE email = %s
                  AND is_owned = 1
                  AND end_date IS NULL
                LIMIT 1
                """,
                (new_owner_email,),
            )
            if cursor.fetchone():
                return False

            cursor.execute(
                """
                UPDATE bar_ownership_history
                SET end_date = NOW(),
                    is_owned = 0,
                    notes = 'Ownership transferred'
                WHERE bar_id = %s
                  AND is_owned = 1
                  AND end_date IS NULL
                """,
                (bar_id,),
            )

            cursor.execute(
                """
                INSERT INTO bar_ownership_history
                (email, bar_id, license_id, start_date, end_date, is_owned, notes)
                VALUES (%s, %s, NULL, NOW(), NULL, 1, 'Approved ownership transfer')
                """,
                (new_owner_email, bar_id),
            )

            cursor.execute(
                """
                UPDATE users
                SET role = 'customer'
                WHERE email = %s
                """,
                (current_owner_email,),
            )

            cursor.execute(
                """
                UPDATE users
                SET role = 'bar_owner'
                WHERE email = %s
                """,
                (new_owner_email,),
            )

            cursor.execute(
                """
                UPDATE bar_transfer_requests
                SET status = 'approved',
                    reviewed_at = NOW(),
                    reviewed_by = %s
                WHERE transfer_id = %s
                """,
                (reviewed_by, transfer_id),
            )

            conn.commit()
            return True

        except Error as e:
            print(f"Database error while approving transfer request: {e}")
            if conn:
                conn.rollback()
            return False

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def create_update_request(self, owner_email, new_name, new_address, new_capacity, reason):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute(
                """
                SELECT bar_id
                FROM bar_ownership_history
                WHERE email = %s
                  AND is_owned = 1
                  AND end_date IS NULL
                ORDER BY start_date DESC
                LIMIT 1
                """,
                (owner_email,),
            )
            row = cursor.fetchone()

            if not row:
                return False, "No owned bar found"

            if not new_name and not new_address and new_capacity in (None, ""):
                return False, "Please provide at least one field to update"

            capacity_value = None
            if new_capacity not in (None, ""):
                try:
                    capacity_value = int(new_capacity)
                except ValueError:
                    return False, "Capacity must be a number"

            cursor.execute(
                """
                INSERT INTO bar_update_requests
                (bar_id, owner_email, new_name, new_address, new_capacity, reason, status, requested_at)
                VALUES (%s, %s, %s, %s, %s, %s, 'pending', NOW())
                """,
                (
                    row["bar_id"],
                    owner_email,
                    new_name if new_name else None,
                    new_address if new_address else None,
                    capacity_value,
                    reason if reason else None,
                ),
            )

            conn.commit()
            return True, "Update request sent to City Council"

        except Error as e:
            print(f"Database error while creating update request: {e}")
            return False, "Failed to create update request"

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_pending_update_requests(self, council_email):
        if not council_email:
            return []

        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute(
                """
                SELECT
                    ur.update_id,
                    ur.bar_id,
                    b.name AS current_bar_name,
                    ur.owner_email,
                    u.username AS owner_name,
                    ur.new_name,
                    ur.new_address,
                    ur.new_capacity,
                    ur.reason,
                    ur.status,
                    ur.requested_at
                FROM bar_update_requests ur
                JOIN bars b ON ur.bar_id = b.bar_id
                JOIN users u ON ur.owner_email = u.email
                WHERE ur.status = 'pending'
                  AND b.district_id IN (
                      SELECT cc.district_id
                      FROM members_per_council mpc
                      JOIN city_councils cc ON cc.council_id = mpc.council_id
                      WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                  )
                ORDER BY ur.requested_at DESC
                """,
                (council_email,),
            )
            return cursor.fetchall()

        except Error as e:
            print(f"Database error while loading update requests: {e}")
            return []

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def approve_update_request(self, update_id, reviewed_by):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute(
                """
                SELECT ur.*
                FROM bar_update_requests ur
                JOIN bars b ON ur.bar_id = b.bar_id
                WHERE ur.update_id = %s
                  AND ur.status = 'pending'
                  AND b.district_id IN (
                      SELECT cc.district_id
                      FROM members_per_council mpc
                      JOIN city_councils cc ON cc.council_id = mpc.council_id
                      WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                  )
                """,
                (update_id, reviewed_by),
            )
            request_row = cursor.fetchone()

            if not request_row:
                return False

            cursor.execute(
                """
                UPDATE bars
                SET
                    name = COALESCE(%s, name),
                    address = COALESCE(%s, address),
                    capacity = COALESCE(%s, capacity)
                WHERE bar_id = %s
                """,
                (
                    request_row["new_name"],
                    request_row["new_address"],
                    request_row["new_capacity"],
                    request_row["bar_id"],
                ),
            )

            cursor.execute(
                """
                UPDATE bar_update_requests
                SET status = 'approved',
                    reviewed_at = NOW(),
                    reviewed_by = %s
                WHERE update_id = %s
                """,
                (reviewed_by, update_id),
            )

            conn.commit()
            return True

        except Error as e:
            print(f"Database error while approving update request: {e}")
            if conn:
                conn.rollback()
            return False

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def reject_update_request(self, update_id, reviewed_by):
        conn = None
        cursor = None

        try:
            conn = Database.get_connection()
            cursor = conn.cursor()

            cursor.execute(
                """
                UPDATE bar_update_requests ur
                JOIN bars b ON ur.bar_id = b.bar_id
                SET ur.status = 'rejected',
                    ur.reviewed_at = NOW(),
                    ur.reviewed_by = %s
                WHERE ur.update_id = %s
                  AND ur.status = 'pending'
                  AND b.district_id IN (
                      SELECT cc.district_id
                      FROM members_per_council mpc
                      JOIN city_councils cc ON cc.council_id = mpc.council_id
                      WHERE LOWER(mpc.email) = LOWER(%s)
                        AND cc.district_id IS NOT NULL
                  )
                """,
                (reviewed_by, update_id, reviewed_by),
            )

            conn.commit()
            return cursor.rowcount > 0

        except Error as e:
            print(f"Database error while rejecting update request: {e}")
            return False

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()
