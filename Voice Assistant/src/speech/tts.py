import threading
import sys
from typing import Optional, Callable


class TextToSpeech:
    """
    Text-to-Speech Engine utilizing pyttsx3 with thread safety
    and graceful fallback for headless/muted environments.
    """

    def __init__(self, rate: int = 185, volume: float = 0.95, voice_index: int = 0):
        self.rate = rate
        self.volume = volume
        self.voice_index = voice_index
        self.lock = threading.Lock()
        self.engine = None
        self.is_available = False
        self.on_speak_start: Optional[Callable[[str], None]] = None
        self.on_speak_end: Optional[Callable[[], None]] = None

        self._init_engine()

    def _init_engine(self):
        """Initializes pyttsx3 engine safely."""
        try:
            import pyttsx3
            self.engine = pyttsx3.init()
            self.engine.setProperty("rate", self.rate)
            self.engine.setProperty("volume", self.volume)

            # Try to select configured voice
            try:
                voices = self.engine.getProperty("voices")
                if voices and 0 <= self.voice_index < len(voices):
                    self.engine.setProperty("voice", voices[self.voice_index].id)
            except Exception:
                pass

            self.is_available = True
        except Exception as e:
            # Headless or sound-service disabled environments
            self.engine = None
            self.is_available = False
            # We don't crash, we log and fall back to visual speech

    def get_available_voices(self) -> list:
        """Returns list of installed system voices."""
        if not self.engine:
            return []
        try:
            voices = self.engine.getProperty("voices")
            return [{"id": v.id, "name": v.name, "languages": getattr(v, "languages", [])} for v in voices]
        except Exception:
            return []

    def set_rate(self, rate: int):
        self.rate = rate
        if self.engine:
            try:
                self.engine.setProperty("rate", rate)
            except Exception:
                pass

    def set_volume(self, volume: float):
        self.volume = max(0.0, min(1.0, volume))
        if self.engine:
            try:
                self.engine.setProperty("volume", self.volume)
            except Exception:
                pass

    def speak(self, text: str, async_mode: bool = False):
        """
        Speaks the given text using pyttsx3 and prints it to the console.
        If async_mode is True, runs in a background thread.
        """
        if not text or not text.strip():
            return

        text = text.strip()

        if async_mode:
            thread = threading.Thread(target=self._speak_sync, args=(text,), daemon=True)
            thread.start()
        else:
            self._speak_sync(text)

    def _speak_sync(self, text: str):
        if self.on_speak_start:
            try:
                self.on_speak_start(text)
            except Exception:
                pass

        with self.lock:
            # Visual output
            print(f"\n🤖 Astra: {text}\n")

            if self.is_available and self.engine:
                try:
                    self.engine.say(text)
                    self.engine.runAndWait()
                except Exception as e:
                    # If pyttsx3 engine encountered an audio playback error,
                    # mark as temporarily unavailable for this session
                    pass

        if self.on_speak_end:
            try:
                self.on_speak_end()
            except Exception:
                pass
