import sys
import threading
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
from typing import Optional

from ..core.assistant import VoiceAssistant


class VoiceAssistantGUI:
    """
    Modern desktop GUI for Astra Voice Assistant using Tkinter.
    Features a responsive UI with threaded speech recognition, animated listening state,
    conversation transcript, and quick-action skill shortcuts.
    """

    # Theme Palette (Catppuccin Mocha inspired)
    BG_MAIN = "#1e1e2e"
    BG_SECONDARY = "#181825"
    BG_CARD = "#313244"
    ACCENT_BLUE = "#89b4fa"
    ACCENT_GREEN = "#a6e3a1"
    ACCENT_RED = "#f38ba8"
    TEXT_LIGHT = "#cdd6f4"
    TEXT_MUTED = "#a6adc8"
    FONT_FAMILY = "Segoe UI"

    def __init__(self, assistant: VoiceAssistant):
        self.assistant = assistant
        self.root = tk.Tk()
        self.root.title(f"{assistant.assistant_name} - AI Voice Assistant")
        self.root.geometry("780x680")
        self.root.minsize(650, 550)
        self.root.configure(bg=self.BG_MAIN)

        self.is_listening = False
        self._anim_phase = 0

        # Hook assistant callbacks to update GUI safely
        self.assistant.on_message_callback = self._on_assistant_message

        self._build_ui()
        welcome_msg = f"Hello! I am {assistant.assistant_name}. How can I assist you today?"
        self._append_message("assistant", welcome_msg)
        self.assistant.tts.speak(welcome_msg, async_mode=True)

    def _build_ui(self):
        # 1. Header Frame
        header = tk.Frame(self.root, bg=self.BG_SECONDARY, height=75)
        header.pack(fill=tk.X, side=tk.TOP)
        header.pack_propagate(False)

        title_lbl = tk.Label(
            header,
            text=f"🎙️ {self.assistant.assistant_name} Voice Assistant",
            font=(self.FONT_FAMILY, 16, "bold"),
            bg=self.BG_SECONDARY,
            fg=self.TEXT_LIGHT
        )
        title_lbl.pack(side=tk.LEFT, padx=20, pady=12)

        self.status_lbl = tk.Label(
            header,
            text="● Ready",
            font=(self.FONT_FAMILY, 11),
            bg=self.BG_SECONDARY,
            fg=self.ACCENT_GREEN
        )
        self.status_lbl.pack(side=tk.RIGHT, padx=20, pady=12)

        # 2. Quick Action Toolbar
        toolbar = tk.Frame(self.root, bg=self.BG_MAIN, pady=6)
        toolbar.pack(fill=tk.X)

        quick_actions = [
            ("🕒 Time", "what time is it"),
            ("📅 Date", "what is today's date"),
            ("⛅ Weather", "what is the weather"),
            ("⏰ Reminder", "remind me in 10 seconds to drink water"),
            ("📧 Email", "send an email to test@example.com subject Hello message Testing voice assistant"),
            ("💡 Help", "help")
        ]

        for label, cmd in quick_actions:
            btn = tk.Button(
                toolbar,
                text=label,
                font=(self.FONT_FAMILY, 9),
                bg=self.BG_CARD,
                fg=self.TEXT_LIGHT,
                activebackground=self.ACCENT_BLUE,
                activeforeground=self.BG_MAIN,
                bd=0,
                padx=8,
                pady=4,
                cursor="hand2",
                command=lambda c=cmd: self._send_command_async(c)
            )
            btn.pack(side=tk.LEFT, padx=4)

        # 3. Main Conversation Log
        log_frame = tk.Frame(self.root, bg=self.BG_MAIN, padx=15, pady=5)
        log_frame.pack(fill=tk.BOTH, expand=True)

        self.chat_display = scrolledtext.ScrolledText(
            log_frame,
            wrap=tk.WORD,
            font=(self.FONT_FAMILY, 10),
            bg=self.BG_SECONDARY,
            fg=self.TEXT_LIGHT,
            insertbackground=self.TEXT_LIGHT,
            bd=0,
            padx=12,
            pady=12
        )
        self.chat_display.pack(fill=tk.BOTH, expand=True)
        self.chat_display.config(state=tk.DISABLED)

        # Chat tag styles
        self.chat_display.tag_config("user", foreground=self.ACCENT_BLUE, font=(self.FONT_FAMILY, 10, "bold"))
        self.chat_display.tag_config("assistant", foreground=self.ACCENT_GREEN, font=(self.FONT_FAMILY, 10, "bold"))
        self.chat_display.tag_config("system", foreground=self.ACCENT_RED, font=(self.FONT_FAMILY, 9, "italic"))
        self.chat_display.tag_config("text", foreground=self.TEXT_LIGHT, font=(self.FONT_FAMILY, 10))

        # 4. Animated Visualizer / Status Bar
        self.anim_canvas = tk.Canvas(self.root, bg=self.BG_MAIN, height=28, highlightthickness=0)
        self.anim_canvas.pack(fill=tk.X, padx=15, pady=2)
        self._draw_visualizer(False)

        # 5. Input Frame (Mic Button + Text Entry)
        input_frame = tk.Frame(self.root, bg=self.BG_SECONDARY, padx=15, pady=12)
        input_frame.pack(fill=tk.X, side=tk.BOTTOM)

        self.mic_btn = tk.Button(
            input_frame,
            text="🎙️ Speak",
            font=(self.FONT_FAMILY, 11, "bold"),
            bg=self.ACCENT_BLUE,
            fg=self.BG_MAIN,
            activebackground=self.ACCENT_GREEN,
            activeforeground=self.BG_MAIN,
            bd=0,
            padx=16,
            pady=8,
            cursor="hand2",
            command=self._toggle_voice_capture
        )
        self.mic_btn.pack(side=tk.LEFT, padx=(0, 10))

        self.entry_box = tk.Entry(
            input_frame,
            font=(self.FONT_FAMILY, 11),
            bg=self.BG_CARD,
            fg=self.TEXT_LIGHT,
            insertbackground=self.TEXT_LIGHT,
            bd=0,
            relief=tk.FLAT
        )
        self.entry_box.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=6, padx=(0, 10))
        self.entry_box.bind("<Return>", lambda event: self._send_typed_command())

        send_btn = tk.Button(
            input_frame,
            text="Send ➢",
            font=(self.FONT_FAMILY, 10, "bold"),
            bg=self.BG_CARD,
            fg=self.TEXT_LIGHT,
            activebackground=self.ACCENT_BLUE,
            activeforeground=self.BG_MAIN,
            bd=0,
            padx=14,
            pady=8,
            cursor="hand2",
            command=self._send_typed_command
        )
        send_btn.pack(side=tk.RIGHT)

    def _draw_visualizer(self, active: bool):
        """Draws visual waveform simulation."""
        self.anim_canvas.delete("all")
        w = self.anim_canvas.winfo_width() or 750
        h = 28
        mid_y = h / 2

        if not active:
            # Flat subtle line
            self.anim_canvas.create_line(0, mid_y, w, mid_y, fill=self.BG_CARD, width=2)
            return

        import math
        self._anim_phase += 0.25
        points = []
        for x in range(0, int(w), 8):
            y = mid_y + math.sin(x * 0.05 + self._anim_phase) * 10
            points.append((x, y))

        for i in range(len(points) - 1):
            self.anim_canvas.create_line(
                points[i][0], points[i][1], points[i+1][0], points[i+1][1],
                fill=self.ACCENT_BLUE, width=2
            )

        self.root.after(50, lambda: self._draw_visualizer(self.is_listening))

    def _on_assistant_message(self, role: str, text: str):
        """Thread-safe callback to append messages to chat view."""
        self.root.after(0, lambda: self._append_message(role, text))

    def _append_message(self, role: str, text: str):
        self.chat_display.config(state=tk.NORMAL)
        if role == "user":
            self.chat_display.insert(tk.END, "You: ", "user")
        elif role == "assistant":
            self.chat_display.insert(tk.END, f"{self.assistant.assistant_name}: ", "assistant")
        else:
            self.chat_display.insert(tk.END, "[System]: ", "system")

        self.chat_display.insert(tk.END, f"{text}\n\n", "text")
        self.chat_display.see(tk.END)
        self.chat_display.config(state=tk.DISABLED)

    def _set_status(self, text: str, color: str):
        self.status_lbl.config(text=f"● {text}", fg=color)

    def _send_typed_command(self):
        text = self.entry_box.get().strip()
        if not text:
            return
        self.entry_box.delete(0, tk.END)
        self._send_command_async(text)

    def _send_command_async(self, text: str):
        """Processes command in a background thread to keep UI fluid."""
        self._set_status("Processing...", self.ACCENT_BLUE)

        def worker():
            try:
                self.assistant.process_command(text)
            finally:
                self.root.after(0, lambda: self._set_status("Ready", self.ACCENT_GREEN))

        threading.Thread(target=worker, daemon=True).start()

    def _toggle_voice_capture(self):
        """Starts microphone capture in background thread."""
        if self.is_listening:
            return

        if not self.assistant.recognizer.is_microphone_available():
            messagebox.showwarning(
                "Microphone Not Found",
                "No audio input microphone was detected on this device. Please use the text entry box below."
            )
            return

        self.is_listening = True
        self.mic_btn.config(text="Listening...", bg=self.ACCENT_RED)
        self._set_status("Listening to microphone...", self.ACCENT_RED)
        self._draw_visualizer(True)

        def voice_worker():
            try:
                self.assistant.listen_and_respond()
            finally:
                self.is_listening = False
                self.root.after(0, self._reset_mic_button)

        threading.Thread(target=voice_worker, daemon=True).start()

    def _reset_mic_button(self):
        self.mic_btn.config(text="🎙️ Speak", bg=self.ACCENT_BLUE)
        self._set_status("Ready", self.ACCENT_GREEN)
        self._draw_visualizer(False)

    def run(self):
        """Starts the Tkinter mainloop."""
        self.root.mainloop()


def launch_gui(assistant: VoiceAssistant):
    app = VoiceAssistantGUI(assistant)
    app.run()
