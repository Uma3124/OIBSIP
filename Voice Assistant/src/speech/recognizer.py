import speech_recognition as sr
from typing import Optional, Tuple


class SpeechResult:
    """Represents the outcome of a voice recognition attempt."""

    def __init__(self, text: Optional[str] = None, error_type: Optional[str] = None, message: str = ""):
        self.text = text
        self.error_type = error_type  # 'timeout', 'unintelligible', 'network_error', 'no_mic', 'none'
        self.message = message

    @property
    def is_success(self) -> bool:
        return self.text is not None and len(self.text.strip()) > 0

    def __repr__(self) -> str:
        return f"<SpeechResult success={self.is_success} text={repr(self.text)} error={self.error_type}>"


class SpeechRecognizer:
    """
    Manages audio capture and transcription via the speech_recognition library,
    handling ambient noise calibration, timeouts, and network errors gracefully.
    """

    def __init__(
        self,
        energy_threshold: int = 300,
        dynamic_energy_threshold: bool = True,
        pause_threshold: float = 0.8,
        language: str = "en-US"
    ):
        self.recognizer = sr.Recognizer()
        self.recognizer.energy_threshold = energy_threshold
        self.recognizer.dynamic_energy_threshold = dynamic_energy_threshold
        self.recognizer.pause_threshold = pause_threshold
        self.language = language
        self.microphone_index = None
        self._calibrated = False

    def is_microphone_available(self) -> bool:
        """Checks if at least one audio input device is available."""
        try:
            mic_names = sr.Microphone.list_microphone_names()
            return len(mic_names) > 0
        except Exception:
            return False

    def calibrate_ambient_noise(self, duration: float = 1.0):
        """Adjusts the recognizer for ambient room noise."""
        if not self.is_microphone_available():
            return

        try:
            with sr.Microphone(device_index=self.microphone_index) as source:
                print("🎙️  Calibrating microphone for ambient noise... Please wait a second.")
                self.recognizer.adjust_for_ambient_noise(source, duration=duration)
                self._calibrated = True
                print(f"✅ Microphone calibrated (Energy threshold: {self.recognizer.energy_threshold:.1f})")
        except Exception as e:
            print(f"[Warning] Ambient noise calibration failed: {e}")

    def listen(self, timeout: float = 6.0, phrase_time_limit: float = 8.0) -> SpeechResult:
        """
        Listens for audio from the microphone and recognizes it using Google Speech Recognition.
        Returns a SpeechResult object detailing the text or specific error condition.
        """
        if not self.is_microphone_available():
            return SpeechResult(
                error_type="no_mic",
                message="No audio input microphone detected on this system."
            )

        if not self._calibrated:
            self.calibrate_ambient_noise(duration=0.6)

        try:
            with sr.Microphone(device_index=self.microphone_index) as source:
                print("🎧 Listening...")
                audio = self.recognizer.listen(
                    source,
                    timeout=timeout,
                    phrase_time_limit=phrase_time_limit
                )

                print("🧠 Processing speech...")
                text = self.recognizer.recognize_google(audio, language=self.language)
                text = text.strip()
                return SpeechResult(text=text, error_type=None, message="Success")

        except sr.WaitTimeoutError:
            return SpeechResult(
                error_type="timeout",
                message="Listening timed out without detecting speech."
            )
        except sr.UnknownValueError:
            return SpeechResult(
                error_type="unintelligible",
                message="Could not understand the audio. Please speak clearly and repeat."
            )
        except sr.RequestError as e:
            return SpeechResult(
                error_type="network_error",
                message=f"Speech recognition service unreachable: {e}"
            )
        except Exception as e:
            return SpeechResult(
                error_type="device_error",
                message=f"Audio hardware or capture error: {e}"
            )
