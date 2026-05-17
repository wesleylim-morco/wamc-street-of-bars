from mysql.connector import Error
from Model.db import Database


class MessageModel:

    def send_message(self, sender_email: str, receiver_email: str,
                     subject: str, body: str) -> dict:
        """
        Insert a new message row.
        Returns {"ok": True, "message_id": int} or {"ok": False, "error": str}
        """
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO messages (sender_email, receiver_email, subject, body)
                VALUES (%s, %s, %s, %s)
            """, (sender_email, receiver_email, subject, body))
            conn.commit()

            return {"ok": True, "message_id": cursor.lastrowid}

        except Error as e:
            print(f"Message model error (send_message): {e}")
            return {"ok": False, "error": str(e)}
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    # --------------------------------------------------
    # Inbox / Sent
    # --------------------------------------------------

    def get_inbox(self, email: str) -> list[dict]:
        """
        Returns all messages received by this email, newest first.
        Includes sender's username and role.
        """
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute("""
                SELECT
                    m.message_id,
                    m.sender_email,
                    m.receiver_email,
                    m.subject,
                    m.body,
                    m.is_read,
                    m.timestamp,
                    u.username  AS sender_name,
                    u.role      AS sender_role
                FROM messages m
                JOIN users u ON m.sender_email = u.email
                WHERE m.receiver_email = %s
                ORDER BY m.timestamp DESC
            """, (email,))

            return self._format_rows(cursor.fetchall())

        except Error as e:
            print(f"Message model error (get_inbox): {e}")
            return []
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_sent(self, email: str) -> list[dict]:
        """
        Returns all messages sent by this email, newest first.
        Includes receiver's username and role.
        """
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute("""
                SELECT
                    m.message_id,
                    m.sender_email,
                    m.receiver_email,
                    m.subject,
                    m.body,
                    m.is_read,
                    m.timestamp,
                    u.username  AS receiver_name,
                    u.role      AS receiver_role
                FROM messages m
                JOIN users u ON m.receiver_email = u.email
                WHERE m.sender_email = %s
                ORDER BY m.timestamp DESC
            """, (email,))

            return self._format_rows(cursor.fetchall(), outbound=True)

        except Error as e:
            print(f"Message model error (get_sent): {e}")
            return []
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def get_unread_count(self, email: str) -> int:
        """Returns number of unread messages for this email."""
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute("""
                SELECT COUNT(*) AS total
                FROM messages
                WHERE receiver_email = %s AND is_read = FALSE
            """, (email,))

            row = cursor.fetchone()
            return row["total"] if row else 0

        except Error as e:
            print(f"Message model error (get_unread_count): {e}")
            return 0
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def mark_as_read(self, message_id: int) -> bool:
        """Marks a single message as read. Returns True on success."""
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                UPDATE messages SET is_read = TRUE
                WHERE message_id = %s
            """, (message_id,))
            conn.commit()
            return True

        except Error as e:
            print(f"Message model error (mark_as_read): {e}")
            return False
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def delete_message(self, message_id: int, requester_email: str) -> dict:
        """
        Deletes a message from the DB.
        Only allowed if the requester is the sender or receiver.
        Returns {"ok": True} or {"ok": False, "error": str}
        """
        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            # Verify ownership before deleting
            cursor.execute("""
                SELECT message_id FROM messages
                WHERE message_id = %s
                  AND (sender_email = %s OR receiver_email = %s)
            """, (message_id, requester_email, requester_email))

            row = cursor.fetchone()
            if not row:
                return {"ok": False, "error": "Message not found or access denied"}

            cursor.execute("""
                DELETE FROM messages WHERE message_id = %s
            """, (message_id,))
            conn.commit()

            return {"ok": True}

        except Error as e:
            print(f"Message model error (delete_message): {e}")
            return {"ok": False, "error": str(e)}
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    # --------------------------------------------------
    # Recipient lists (role-filtered for dropdowns)
    # --------------------------------------------------

    def get_recipients_for_role(self, sender_role: str) -> list[dict]:
        """
        Returns eligible recipients for a given sender role.

        Officer      → bar owners only
        Bar owner    → officers only
        City council → bar owners only
        """
        role_map = {
            "officer":      ("bar_owner",),
            "bar_owner":    ("officer",),
            "city_council": ("bar_owner",),
        }
        allowed_roles = role_map.get(sender_role, ())

        if not allowed_roles:
            return []

        conn = None
        cursor = None
        try:
            conn = Database.get_connection()
            cursor = conn.cursor(dictionary=True)

            placeholders = ", ".join(["%s"] * len(allowed_roles))
            cursor.execute(f"""
                SELECT email, username, role
                FROM users
                WHERE role IN ({placeholders})
                  AND approval_status = 'approved'
                ORDER BY username
            """, tuple(allowed_roles))

            rows = cursor.fetchall()

            result = []
            for row in rows:
                entry = {
                    "email":    row["email"],
                    "username": row["username"],
                    "role":     row["role"],
                    "label":    row["username"],
                }
                if row["role"] == "bar_owner":
                    bars = self._get_bars_for_owner(conn, row["email"])
                    if bars:
                        bar_names = ", ".join(b["name"] for b in bars)
                        entry["label"] = f"{row['username']} ({bar_names})"
                result.append(entry)

            return result

        except Error as e:
            print(f"Message model error (get_recipients_for_role): {e}")
            return []
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    # --------------------------------------------------
    # Helpers
    # --------------------------------------------------

    def _get_bars_for_owner(self, conn, email: str) -> list[dict]:
        """Returns bars owned by this email using an existing connection."""
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("""
                SELECT b.name
                FROM bar_ownership_history boh
                JOIN bars b ON boh.bar_id = b.bar_id
                WHERE boh.email = %s AND boh.is_owned = TRUE
            """, (email,))
            rows = cursor.fetchall()
            cursor.close()
            return rows
        except Error:
            return []

    def _format_rows(self, rows: list, outbound: bool = False) -> list[dict]:
        """Normalise DB rows into a consistent dict structure."""
        result = []
        for row in rows:
            ts = row.get("timestamp")
            result.append({
                "message_id":       row["message_id"],
                "sender_email":     row["sender_email"],
                "receiver_email":   row["receiver_email"],
                "subject":          row["subject"] or "(no subject)",
                "body":             row["body"] or "",
                "is_read":          bool(row.get("is_read")),
                "timestamp":        ts.strftime("%Y-%m-%d %H:%M") if ts else "",
                "counterpart_name": (
                    row.get("receiver_name") if outbound else row.get("sender_name")
                ) or "",
                "counterpart_role": (
                    row.get("receiver_role") if outbound else row.get("sender_role")
                ) or "",
                "counterpart_email": (
                    row["receiver_email"] if outbound else row["sender_email"]
                ),
            })
        return result