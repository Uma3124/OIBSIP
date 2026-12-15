import queue
import sys
import threading
from typing import Optional, Callable, List, Dict


class TextToSpeech:
    """
    Thread-safe Text-to-Speech Engine utilizing pyttsx3.

    Uses a dedicated worker thread with COM apartment initialization (on Windows)
    so that speech requests from the main thread, GUI worker threads, or
    background reminder timers all execute reliably without COM cross-thread
    deadlocks or silent failures.
    """

    def __init__(self, rate: int = 185, volume: float = 0.95, voice_index: int = 0):
        self.rate = rate
        self.volume = max(0.0, min(1.0, volume))
        self.voice_index = voice_index
        self.engine = None
        self._sapi_fallback = None
        self.is_available = False
        self._voices: List[Dict] = []

        self.on_speak_start: Optional[Callable[[str], None]] = None
        self.on_speak_end: Optional[Callable[[], None]] = None

        self._queue: queue.Queue = queue.Queue()
        self._ready_event = threading.Event()
        self._worker_thread = threading.Thread(
            target=self._tts_worker,
            name="AstraTTSWorker",
            daemon=True,
        )
        self._worker_thread.start()
        self._ready_event.wait(timeout=5.0)

    def _init_com(self) -> bool:
        """Initializes Windows COM apartment for the dedicated TTS thread."""
        if not sys.platform.startswith("win"):
            return False
        try:
            import pythoncom
            pythoncom.CoInitialize()
            return True
        except Exception:
            return False

    def _uninit_com(self, initialized: bool):
        if initialized:
            try:
                import pythoncom
                pythoncom.CoUninitialize()
            except Exception:
                pass

    def _create_engine(self):
        """Initializes pyttsx3 inside the dedicated TTS thread."""
        self.engine = None
        self._sapi_fallback = None
        self.is_available = False

        try:
            import pyttsx3

            # Ensure we do not reuse an engine bound to another thread's COM apartment.
            active_engines = getattr(pyttsx3, "_activeEngines", None)
            if active_engines is not None:
                active_engines.clear()

            engine = pyttsx3.init()
            engine.setProperty("rate", self.rate)
            engine.setProperty("volume", self.volume)

            try:
                voices = engine.getProperty("voices") or []
                self._voices = [
                    {
                        "id": v.id,
                        "name": v.name,
                        "languages": getattr(v, "languages", []),
                    }
                    for v in voices
                ]
                if voices and 0 <= self.voice_index < len(voices):
                    engine.setProperty("voice", voices[self.voice_index].id)
            except Exception:
                self._voices = []

            self.engine = engine
            self.is_available = True
            return
        except Exception as e:
            print(f"[Warning] pyttsx3 TTS initialization failed: {e}")

        # Fallback: direct Windows SAPI5 SpVoice if pyttsx3 failed
        if sys.platform.startswith("win"):
            try:
                import win32com.client
                sapi = win32com.client.Dispatch("SAPI.SpVoice")
                if sapi.GetVoices().Count == 0:
                    raise RuntimeError("No SAPI5 voices available")
                sapi.Volume = int(self.volume * 100)
                # Map typical WPM rate (default ~185) to SAPI (-10..10)
                sapi.Rate = max(-10, min(10, int((self.rate - 180) / 20)))
                self._sapi_fallback = sapi
                self.is_available = True
            except Exception as e:
                print(f"[Warning] Windows SAPI5 fallback unavailable: {e}")

    def _tts_worker(self):
        """Processes queued speech and property updates on a single dedicated thread."""
        com_initialized = self._init_com()
        try:
            self._create_engine()
            self._ready_event.set()

            while True:
                item = self._queue.get()
                if item is None:
                    break

                action, payload, done_event = item
                try:
                    if action == "speak":
                        self._speak_on_worker(payload)
                    elif action == "set_rate":
                        self.rate = payload
                        if self.engine:
                            self.engine.setProperty("rate", self.rate)
                        elif self._sapi_fallback:
                            self._sapi_fallback.Rate = max(-10, min(10, int((self.rate - 180) / 20)))
                    elif action == "set_volume":
                        self.volume = payload
                        if self.engine:
                            self.engine.setProperty("volume", self.volume)
                        elif self._sapi_fallback:
                            self._sapi_fallback.Volume = int(self.volume * 100)
                except Exception as e:
                    print(f"[Warning] TTS worker error ({action}): {e}")
                finally:
                    if done_event is not None:
                        done_event.set()
                    self._queue.task_done()
        finally:
            self._uninit_com(com_initialized)

    def _speak_on_worker(self, text: str):
        """Executes speech synthesis inside the dedicated TTS thread."""
        if self.on_speak_start:
            try:
                self.on_speak_start(text)
            except Exception:
                pass

        print(f"\n🤖 Astra: {text}\n")

        try:
            if self.engine is not None:
                try:
                    self.engine.say(text)
                    self.engine.runAndWait()
                except Exception as e:
                    print(f"[Warning] pyttsx3 playback error, reinitializing engine: {e}")
                    self._create_engine()
                    if self.engine is not None:
                        self.engine.say(text)
                        self.engine.runAndWait()
                    elif self._sapi_fallback is not None:
                        self._sapi_fallback.Speak(text)
            elif self._sapi_fallback is not None:
                self._sapi_fallback.Speak(text)
        except Exception as e:
            print(f"[Warning] Audio playback failed: {e}")
        finally:
            if self.on_speak_end:
                try:
                    self.on_speak_end()
                except Exception:
                    pass

    def get_available_voices(self) -> list:
        """Returns list of installed system voices."""
        return list(self._voices)

    def set_rate(self, rate: int):
        self.rate = rate
        self._queue.put(("set_rate", rate, None))

    def set_volume(self, volume: float):
        clamped = max(0.0, min(1.0, volume))
        self.volume = clamped
        self._queue.put(("set_volume", clamped, None))

    def speak(self, text: str, async_mode: bool = False):
        """
        Speaks the given text using pyttsx3 and prints it to the console.
        If async_mode is True, queues playback without blocking the caller.
        """
        if not text or not text.strip():
            return

        text = text.strip()
        done_event = None if async_mode else threading.Event()
        self._queue.put(("speak", text, done_event))
        if done_event is not None:
            done_event.wait()

    def close(self):
        """Shuts down the dedicated TTS worker thread cleanly."""
        self._queue.put(None)
        if self._worker_thread.is_alive():
            self._worker_thread.join(timeout=2.0)
