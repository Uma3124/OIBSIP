import time
import threading
import datetime
from typing import Dict, List, Optional, Callable


class ReminderItem:
    """Represents a scheduled reminder."""

    def __init__(self, reminder_id: int, message: str, duration_seconds: int, trigger_time: datetime.datetime):
        self.reminder_id = reminder_id
        self.message = message
        self.duration_seconds = duration_seconds
        self.trigger_time = trigger_time
        self.timer: Optional[threading.Timer] = None
        self.is_active = True


class ReminderSkill:
    """
    Manages timed reminders and audible alerts using non-blocking background threads.
    """

    def __init__(self, tts_instance=None, on_alert_callback: Optional[Callable[[str], None]] = None):
        self.tts = tts_instance
        self.on_alert_callback = on_alert_callback
        self.reminders: Dict[int, ReminderItem] = {}
        self._next_id = 1
        self._lock = threading.Lock()

    def set_reminder(self, duration_seconds: int, message: str = "Your reminder is due!") -> str:
        """
        Schedules a reminder to fire after `duration_seconds`.
        Returns confirmation message.
        """
        if duration_seconds <= 0:
            duration_seconds = 10

        trigger_time = datetime.datetime.now() + datetime.timedelta(seconds=duration_seconds)

        with self._lock:
            reminder_id = self._next_id
            self._next_id += 1

            item = ReminderItem(reminder_id, message, duration_seconds, trigger_time)
            timer = threading.Timer(duration_seconds, self._trigger_alert, args=(reminder_id,))
            timer.daemon = True
            item.timer = timer
            self.reminders[reminder_id] = item
            timer.start()

        # Human friendly format
        if duration_seconds < 60:
            dur_str = f"{duration_seconds} second{'s' if duration_seconds != 1 else ''}"
        elif duration_seconds < 3600:
            mins = duration_seconds // 60
            secs = duration_seconds % 60
            dur_str = f"{mins} minute{'s' if mins != 1 else ''}" + (f" and {secs} seconds" if secs else "")
        else:
            hrs = duration_seconds // 3600
            mins = (duration_seconds % 3600) // 60
            dur_str = f"{hrs} hour{'s' if hrs != 1 else ''}" + (f" and {mins} minutes" if mins else "")

        return f"Reminder set for {dur_str} from now: '{message}'."

    def _trigger_alert(self, reminder_id: int):
        """Called when a timer expires."""
        with self._lock:
            item = self.reminders.get(reminder_id)
            if not item or not item.is_active:
                return
            item.is_active = False

        message = item.message

        # 1. Print visual banner
        banner = (
            "\n" + "🔔" * 25 + "\n"
            f"⏰ REMINDER ALERT: {message}\n"
            f"Triggered at: {datetime.datetime.now().strftime('%I:%M:%S %p')}\n"
            + "🔔" * 25 + "\n"
        )
        print(banner)

        # 2. Trigger audible alert (Windows beep or console bell)
        self._play_sound_alert()

        # 3. Trigger UI callback if registered
        if self.on_alert_callback:
            try:
                self.on_alert_callback(message)
            except Exception:
                pass

        # 4. Spoken alert via TTS
        if self.tts:
            self.tts.speak(f"Reminder Alert! It is time to: {message}", async_mode=True)

    def _play_sound_alert(self):
        """Emits an audible buzzer/beep."""
        try:
            import winsound
            # Play a pleasant 3-tone chime: 800Hz -> 1000Hz -> 1200Hz
            for freq in (800, 1000, 1200):
                winsound.Beep(freq, 250)
                time.sleep(0.05)
        except Exception:
            # Fallback to standard ASCII bell
            try:
                print("\a", end="", flush=True)
            except Exception:
                pass

    def list_active_reminders(self) -> List[dict]:
        """Returns list of currently active reminders."""
        with self._lock:
            active = []
            for item in self.reminders.values():
                if item.is_active:
                    remaining = max(0, int((item.trigger_time - datetime.datetime.now()).total_seconds()))
                    active.append({
                        "id": item.reminder_id,
                        "message": item.message,
                        "remaining_seconds": remaining,
                        "trigger_time": item.trigger_time.strftime("%I:%M:%S %p")
                    })
            return active

    def cancel_reminder(self, reminder_id: int) -> bool:
        """Cancels a scheduled reminder."""
        with self._lock:
            item = self.reminders.get(reminder_id)
            if item and item.is_active:
                if item.timer:
                    item.timer.cancel()
                item.is_active = False
                return True
        return False
