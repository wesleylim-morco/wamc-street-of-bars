import threading
import customtkinter as ctk


class ChatbotView(ctk.CTkToplevel):
    """
    Floating chat window that opens over any WAMC view.
    Pass the Controller instance — it will call controller.chatbot_send_message().
    """

    BLUE = "#4da6ff"
    BLUE_HOVER = "#1e88e5"
    BUBBLE_USER_BG = "#4da6ff"
    BUBBLE_BOT_BG = "#f0f0f0"
    TEXT_USER = "#ffffff"
    TEXT_BOT = "#1a1a1a"

    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        self.conversation_history = []

        self.title("WAMC Assistant")
        self.geometry("360x520")
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.withdraw)

        self._build_ui()
        self._show_greeting()

    def reset_for_new_user(self):
        """
        Call this on logout/login to clear history and show a fresh greeting.
        Clears all chat bubbles and resets conversation memory.
        """
        self.conversation_history = []

        # Remove all bubbles from the scroll frame
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        # Update role badge
        user = self.controller.model.current_user
        role_text = (getattr(user, "role", "") or "").replace("_", " ").title() if user else ""
        self.role_badge_label.configure(text=f"Role: {role_text}")

        # Show fresh greeting for new user
        self._show_greeting()

    def _show_greeting(self):
        user = self.controller.model.current_user
        name = getattr(user, "name", "there") if user else "there"
        role_raw = (getattr(user, "role", "") or "").strip().lower() if user else ""

        role_hints = {
            "officer": "Ask me about active alerts, camera status, or bar occupancy in your district.",
            "bar_owner": "Ask me about your bars' occupancy, air quality, or lighting levels.",
            "city_council": "Ask me about district-wide alerts, occupancy trends, or system stats.",
            "customer": "Ask me which bars are busy right now, or how to use the app.",
        }
        hint = role_hints.get(role_raw, "How can I help you?")
        self._add_bot_message(f"Hi {name}! I'm your WAMC assistant. {hint}")

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------

    def _build_ui(self):
        self.configure(fg_color="white")
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Header
        header = ctk.CTkFrame(self, fg_color=self.BLUE, corner_radius=0, height=52)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="  WAMC Assistant",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="white",
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=14, pady=14)

        ctk.CTkButton(
            header,
            text="✕",
            width=28,
            height=28,
            fg_color="transparent",
            hover_color=self.BLUE_HOVER,
            text_color="white",
            font=ctk.CTkFont(size=13),
            command=self.withdraw,
        ).grid(row=0, column=1, padx=10)

        # Role badge
        user = self.controller.model.current_user
        role_text = (getattr(user, "role", "") or "").replace("_", " ").title() if user else ""
        badge = ctk.CTkFrame(self, fg_color="#e8f4ff", corner_radius=0, height=26)
        badge.grid(row=1, column=0, sticky="ew")
        badge.grid_propagate(False)

        self.role_badge_label = ctk.CTkLabel(
            badge,
            text=f"Role: {role_text}",
            font=ctk.CTkFont(size=11),
            text_color=self.BLUE_HOVER,
        )
        self.role_badge_label.pack(side="left", padx=12, pady=4)

        # Scrollable chat area
        self.scroll_frame = ctk.CTkScrollableFrame(
            self,
            fg_color="white",
            scrollbar_button_color="#cccccc",
            scrollbar_button_hover_color="#aaaaaa",
        )
        self.scroll_frame.grid(row=2, column=0, sticky="nsew")

        # Input row
        input_frame = ctk.CTkFrame(self, fg_color="#f5f5f5", corner_radius=0, height=60)
        input_frame.grid(row=3, column=0, sticky="ew")
        input_frame.grid_propagate(False)
        input_frame.grid_columnconfigure(0, weight=1)

        self.input_box = ctk.CTkEntry(
            input_frame,
            placeholder_text="Ask something...",
            font=ctk.CTkFont(size=13),
            height=36,
            border_color="#cccccc",
            fg_color="white",
        )
        self.input_box.grid(row=0, column=0, padx=(10, 6), pady=12, sticky="ew")
        self.input_box.bind("<Return>", lambda e: self._on_send())

        self.send_btn = ctk.CTkButton(
            input_frame,
            text="Send",
            width=64,
            height=36,
            fg_color=self.BLUE,
            hover_color=self.BLUE_HOVER,
            font=ctk.CTkFont(size=13),
            command=self._on_send,
        )
        self.send_btn.grid(row=0, column=1, padx=(0, 10), pady=12)

    # ------------------------------------------------------------------
    # Message rendering
    # ------------------------------------------------------------------

    def _add_user_message(self, text: str):
        self._render_bubble(text, is_user=True)

    def _add_bot_message(self, text: str):
        self._render_bubble(text, is_user=False)

    def _render_bubble(self, text: str, is_user: bool):
        outer = ctk.CTkFrame(self.scroll_frame, fg_color="transparent")
        outer.pack(fill="x", padx=10, pady=4)

        bubble = ctk.CTkLabel(
            outer,
            text=text,
            wraplength=260,
            justify="left",
            font=ctk.CTkFont(size=13),
            fg_color=self.BUBBLE_USER_BG if is_user else self.BUBBLE_BOT_BG,
            text_color=self.TEXT_USER if is_user else self.TEXT_BOT,
            corner_radius=12,
            padx=12,
            pady=8,
        )
        bubble.pack(anchor="e" if is_user else "w")
        self.after(50, lambda: self.scroll_frame._parent_canvas.yview_moveto(1.0))

    def _add_typing_indicator(self):
        self.typing_frame = ctk.CTkFrame(self.scroll_frame, fg_color="transparent")
        self.typing_frame.pack(fill="x", padx=10, pady=4)
        self.typing_label = ctk.CTkLabel(
            self.typing_frame,
            text="Thinking...",
            font=ctk.CTkFont(size=12, slant="italic"),
            text_color="#888888",
            fg_color="transparent",
        )
        self.typing_label.pack(anchor="w")

    def _remove_typing_indicator(self):
        if hasattr(self, "typing_frame") and self.typing_frame.winfo_exists():
            self.typing_frame.destroy()

    # ------------------------------------------------------------------
    # Send logic
    # ------------------------------------------------------------------

    def _on_send(self):
        text = self.input_box.get().strip()
        if not text:
            return

        self.input_box.delete(0, "end")
        self.send_btn.configure(state="disabled")
        self._add_user_message(text)
        self._add_typing_indicator()

        threading.Thread(target=self._fetch_reply, args=(text,), daemon=True).start()

    def _fetch_reply(self, user_message: str):
        try:
            reply = self.controller.chatbot_send_message(
                history=self.conversation_history,
                user_message=user_message,
            )
            self.conversation_history.append({"role": "user", "content": user_message})
            self.conversation_history.append({"role": "assistant", "content": reply})

            if len(self.conversation_history) > 20:
                self.conversation_history = self.conversation_history[-20:]

        except Exception as e:
            reply = f"Sorry, I couldn't reach the assistant right now.\nError: {e}"

        self.after(0, self._on_reply_received, reply)

    def _on_reply_received(self, reply: str):
        self._remove_typing_indicator()
        self._add_bot_message(reply)
        self.send_btn.configure(state="normal")