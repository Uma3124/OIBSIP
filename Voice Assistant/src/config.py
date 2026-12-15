import os
import json
from pathlib import Path
from dotenv import load_dotenv

# Base Paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = PROJECT_ROOT / "config.json"
CUSTOM_COMMANDS_PATH = PROJECT_ROOT / "custom_commands.json"
ENV_PATH = PROJECT_ROOT / ".env"

# Load environment variables
load_dotenv(dotenv_path=ENV_PATH)

DEFAULT_CONFIG = {
    "assistant_name": "Astra",
    "wake_words": ["astra", "alexa", "hey astra", "assistant"],
    "tts": {
        "engine": "sapi5",
        "rate": 185,
        "volume": 0.95,
        "voice_index": 0
    },
    "speech": {
        "energy_threshold": 300,
        "dynamic_energy_threshold": True,
        "pause_threshold": 0.8,
        "phrase_time_limit": 8,
        "language": "en-US"
    },
    "weather": {
        "default_city": "New York",
        "units": "metric",
        "api_key_env": "OPENWEATHER_API_KEY"
    },
    "email": {
        "smtp_server": "smtp.gmail.com",
        "smtp_port": 587,
        "use_tls": True,
        "simulation_mode": True,
        "dummy_sender": "test_voice_assistant@example.com"
    },
    "reminder": {
        "sound_enabled": True,
        "beep_freq": 1000,
        "beep_duration_ms": 700
    },
    "general": {
        "input_mode": "voice",
        "save_chat_history": True,
        "history_file": "chat_history.json"
    }
}


class ConfigManager:
    """Manages application configurations and environment variables."""

    def __init__(self, config_path: Path = CONFIG_PATH):
        self.config_path = config_path
        self._config = self._load_config()

    def _load_config(self) -> dict:
        if self.config_path.exists():
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    # Merge with default config to ensure all keys exist
                    merged = DEFAULT_CONFIG.copy()
                    merged.update(data)
                    return merged
            except Exception as e:
                print(f"[Warning] Failed to load config.json: {e}. Using defaults.")
                return DEFAULT_CONFIG.copy()
        return DEFAULT_CONFIG.copy()

    def save(self):
        """Persists current configuration to config.json."""
        try:
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self._config, f, indent=2)
        except Exception as e:
            print(f"[Error] Failed to save config: {e}")

    def get(self, key: str, default=None):
        return self._config.get(key, default)

    def set(self, key: str, value):
        self._config[key] = value
        self.save()

    @property
    def assistant_name(self) -> str:
        return os.getenv("ASSISTANT_NAME", self._config.get("assistant_name", "Astra"))

    @property
    def openweather_api_key(self) -> str:
        return os.getenv("OPENWEATHER_API_KEY", "").strip()

    @property
    def email_address(self) -> str:
        return os.getenv("EMAIL_ADDRESS", "").strip()

    @property
    def email_password(self) -> str:
        return os.getenv("EMAIL_PASSWORD", "").strip()

    @property
    def email_simulation_mode(self) -> bool:
        env_val = os.getenv("EMAIL_SIMULATION_MODE", "").lower()
        if env_val in ("true", "1", "yes"):
            return True
        if env_val in ("false", "0", "no"):
            return False
        return self._config.get("email", {}).get("simulation_mode", True)

    @property
    def default_city(self) -> str:
        return os.getenv("DEFAULT_CITY", self._config.get("weather", {}).get("default_city", "New York"))

    @property
    def tts_settings(self) -> dict:
        return self._config.get("tts", DEFAULT_CONFIG["tts"])

    @property
    def speech_settings(self) -> dict:
        return self._config.get("speech", DEFAULT_CONFIG["speech"])

    @property
    def reminder_settings(self) -> dict:
        return self._config.get("reminder", DEFAULT_CONFIG["reminder"])


# Singleton configuration instance
config = ConfigManager()
