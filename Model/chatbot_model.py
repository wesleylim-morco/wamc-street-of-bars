import os
from groq import Groq
from datetime import datetime


class ChatbotModel:
    """
    Builds role-aware system prompts with live DB data and calls Groq API.
    Receives the Controller instance so it can reuse existing controller methods.
    """

    def __init__(self, controller):
        self.controller = controller
        self.client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    def get_system_prompt(self) -> str:
        user = self.controller.model.current_user
        if not user:
            return "You are WAMC Assistant. No user is logged in."

        role = (user.role or "").strip().lower()
        name = getattr(user, "name", "User")

        base = (
            "You are WAMC Assistant, an AI helper embedded inside the WAMC Smart City "
            "IoT Monitoring System at Universidad Europea de Madrid. "
            "The system monitors a 'Street of Bars' area using IoT sensors: "
            "cameras, distance sensors, air quality sensors, and LDR light sensors.\n\n"
            f"Current date/time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        )

        if role == "officer":
            restrictions = (
                "RULES FOR THIS USER:\n"
                "- You can discuss: active alerts, camera status, camera captures, bar occupancy, "
                "AQI readings, how to use the Police Officer dashboard, taking pictures, viewing details.\n"
                "- Never invent sensor readings. Only report data provided in this prompt.\n"
                "- Be concise and professional. Max 3-4 sentences unless asked for detail.\n\n"
            )
            return base + f"You are speaking with {name}, a Police Officer.\n\n" + restrictions + self._officer_context()

        elif role == "bar_owner":
            restrictions = (
                "RULES FOR THIS USER:\n"
                "- You can discuss: occupancy of their own bars, air quality, lighting (LDR), "
                "camera feeds for their bars, how to use the Bar Owner dashboard.\n"
                "- Never discuss other bars' data, police features, or council reports.\n"
                "- Never invent sensor readings. Only report data provided in this prompt.\n"
                "- Be concise and professional. Max 3-4 sentences unless asked for detail.\n\n"
            )
            return base + f"You are speaking with {name}, a Bar Owner.\n\n" + restrictions + self._bar_owner_context()

        elif role == "city_council":
            restrictions = (
                "RULES FOR THIS USER:\n"
                "- You can discuss: district-wide occupancy, AQI trends, system-wide stats, "
                "weekly and all-time reports, adding new bars, how to use the City Council dashboard.\n"
                "- Never discuss police camera feeds or individual bar owner data.\n"
                "- Never invent sensor readings. Only report data provided in this prompt.\n"
                "- Be concise and professional. Max 3-4 sentences unless asked for detail.\n\n"
            )
            return base + f"You are speaking with {name}, a City Council Member.\n\n" + restrictions + self._council_context()

        elif role == "customer":
            restrictions = (
                "RULES FOR THIS USER:\n"
                "- You can ONLY discuss: which bars the customer has access to, current occupancy "
                "levels of those bars, air quality at those bars, and how to use the Customer dashboard.\n"
                "- NEVER discuss: camera feeds, police features, bar owner data, council reports, "
                "sensor IDs, or any backend/technical details.\n"
                "- If asked about cameras or police features, politely say that is not available to customers.\n"
                "- Never invent sensor readings. Only report data provided in this prompt.\n"
                "- Be concise and friendly. Max 3-4 sentences unless asked for detail.\n\n"
            )
            return base + f"You are speaking with {name}, a Customer.\n\n" + restrictions + self._customer_context()

        return base

    def send_message(self, history: list, user_message: str) -> str:
        messages = [{"role": "system", "content": self.get_system_prompt()}]
        messages += history
        messages.append({"role": "user", "content": user_message})

        response = self.client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            max_tokens=512,
            temperature=0.7,
        )
        return response.choices[0].message.content

    # ------------------------------------------------------------------
    # Role-specific context builders
    # ------------------------------------------------------------------

    def _officer_context(self) -> str:
        lines = ["=== LIVE DATA (Police Officer) ==="]

        try:
            stats = self.controller.get_police_stats()
            lines.append(
                f"Active cameras: {stats.get('active_cameras', 'N/A')} | "
                f"Open alerts: {stats.get('open_alerts', 'N/A')} | "
                f"Districts monitored: {stats.get('districts_monitored', 'N/A')} | "
                f"Total bars: {stats.get('total_bars', 'N/A')}"
            )
        except Exception as e:
            lines.append(f"Could not load stats: {e}")

        try:
            alerts = self.controller.get_active_alerts()
            if alerts:
                lines.append("\nACTIVE ALERTS:")
                for a in alerts:
                    bar = a.get("bar_name", "Unknown bar")
                    reason = a.get("reason") or a.get("occupancy") or a.get("alert_type", "alert")
                    district = a.get("district_id", "")
                    lines.append(f"  - {bar} ({district}): {reason}")
            else:
                lines.append("\nNo active alerts right now.")
        except Exception as e:
            lines.append(f"Could not load alerts: {e}")

        try:
            cameras = self.controller.get_police_cameras()
            if cameras:
                lines.append("\nCAMERA STATUS:")
                for c in cameras:
                    name = c.get("bar_name", "Unknown")
                    sensor = c.get("sensor_id", "")
                    active = "ONLINE" if c.get("is_active") else "OFFLINE"
                    last = c.get("timestamp") or "no captures yet"
                    lines.append(f"  - {name} ({sensor}): {active}, last capture: {last}")
        except Exception as e:
            lines.append(f"Could not load cameras: {e}")

        return "\n".join(lines)

    def _bar_owner_context(self) -> str:
        lines = ["=== LIVE DATA (Bar Owner) ==="]
        try:
            bars_data = self.controller.get_bar_sensor_data_for_owner()
            if not bars_data:
                lines.append("No bars linked to this account.")
                return "\n".join(lines)

            for entry in bars_data:
                bar = entry.get("bar", {})
                sensors = entry.get("sensors", {})
                lines.append(f"\nBAR: {bar.get('name', 'Unknown')} ({bar.get('bar_id', '')})")
                lines.append(f"  Address: {bar.get('address', 'N/A')}")

                occupancy = sensors.get("occupancy") or sensors.get("occupancy_label")
                if occupancy:
                    lines.append(f"  Current occupancy: {occupancy}")

                aqi = sensors.get("air_quality") or sensors.get("adc_value")
                if aqi is not None:
                    lines.append(f"  Air quality (AQI): {aqi}")

                ldr = sensors.get("ldr") or sensors.get("ldr_value")
                if ldr is not None:
                    lines.append(f"  Lighting (LDR): {ldr}")
        except Exception as e:
            lines.append(f"Error loading bar data: {e}")

        return "\n".join(lines)

    def _council_context(self) -> str:
        lines = ["=== LIVE DATA (City Council) ==="]
        try:
            stats = self.controller.get_police_stats()
            lines.append(
                f"Total bars in system: {stats.get('total_bars', 'N/A')} | "
                f"Districts monitored: {stats.get('districts_monitored', 'N/A')} | "
                f"Active alerts: {stats.get('open_alerts', 'N/A')}"
            )
        except Exception as e:
            lines.append(f"Could not load system stats: {e}")

        try:
            alerts = self.controller.get_active_alerts()
            if alerts:
                lines.append("\nCURRENT ALERTS ACROSS ALL DISTRICTS:")
                for a in alerts:
                    bar = a.get("bar_name", "Unknown")
                    district = a.get("district_id", "")
                    reason = a.get("reason") or a.get("occupancy") or "alert"
                    lines.append(f"  - {bar} ({district}): {reason}")
            else:
                lines.append("\nNo active alerts right now.")
        except Exception as e:
            lines.append(f"Could not load alerts: {e}")

        return "\n".join(lines)

    def _customer_context(self) -> str:
        lines = ["=== LIVE DATA (Customer) ==="]
        try:
            bars = self.controller.load_bars_for_map()
            if not bars:
                lines.append("No bars accessible to this account.")
                return "\n".join(lines)

            lines.append("BARS THIS CUSTOMER HAS ACCESS TO (only discuss these):")
            for b in bars:
                name = b.get("name", "Unknown")
                address = b.get("address", "")
                occupancy = b.get("occupancy") or b.get("occupancy_label") or "no sensor data"
                lines.append(f"  - {name} ({address}): {occupancy}")
        except Exception as e:
            lines.append(f"Error loading bars: {e}")

        return "\n".join(lines)