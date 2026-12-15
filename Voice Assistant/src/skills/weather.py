import requests
from typing import Optional, Dict, Any


class WeatherSkill:
    """
    Fetches real-time weather reports using OpenWeatherMap API,
    with an automatic fallback to Open-Meteo / wttr.in for out-of-the-box live updates.
    """

    def __init__(self, api_key: Optional[str] = None, default_city: str = "New York", units: str = "metric"):
        self.api_key = api_key
        self.default_city = default_city
        self.units = units

    def get_weather(self, city: Optional[str] = None) -> str:
        """
        Retrieves weather for the specified city (or default city).
        Returns a human-readable spoken readout.
        """
        target_city = city if city and city.strip() else self.default_city
        target_city = target_city.strip().title()

        # 1. Try OpenWeatherMap API if API key is provided
        if self.api_key and len(self.api_key.strip()) > 5:
            try:
                owm_result = self._fetch_openweathermap(target_city)
                if owm_result:
                    return owm_result
            except Exception as e:
                # Log and proceed to fallback
                pass

        # 2. Free live fallback API (Open-Meteo / wttr.in) - works instantly without API key
        try:
            fallback_result = self._fetch_wttr_in(target_city)
            if fallback_result:
                return fallback_result
        except Exception:
            pass

        return f"Sorry, I was unable to retrieve live weather data for {target_city}. Please check your internet connection or verify your OpenWeatherMap API key."

    def _fetch_openweathermap(self, city: str) -> Optional[str]:
        """Queries OpenWeatherMap 2.5 Current Weather endpoint."""
        url = "https://api.openweathermap.org/data/2.5/weather"
        params = {
            "q": city,
            "appid": self.api_key,
            "units": self.units
        }
        resp = requests.get(url, params=params, timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            temp = round(data["main"]["temp"])
            feels_like = round(data["main"]["feels_like"])
            desc = data["weather"][0]["description"]
            humidity = data["main"]["humidity"]
            wind_speed = round(data["wind"]["speed"] * 3.6, 1)  # m/s to km/h
            unit_sym = "°C" if self.units == "metric" else "°F"

            return (
                f"The current weather in {city} is {desc} with a temperature of {temp}{unit_sym}, "
                f"feels like {feels_like}{unit_sym}. Humidity is at {humidity}%, and wind speed is {wind_speed} kilometers per hour."
            )
        elif resp.status_code == 401:
            # Invalid or unactivated key
            return None
        elif resp.status_code == 404:
            return f"I could not find weather information for the city '{city}'. Please make sure the city name is spelled correctly."
        return None

    def _fetch_wttr_in(self, city: str) -> Optional[str]:
        """Zero-configuration fallback to wttr.in JSON API."""
        url = f"https://wttr.in/{requests.utils.quote(city)}?format=j1"
        headers = {"User-Agent": "AstraVoiceAssistant/1.0"}
        resp = requests.get(url, headers=headers, timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            current = data["current_condition"][0]
            temp = current.get("temp_C" if self.units == "metric" else "temp_F", "N/A")
            feels_like = current.get("FeelsLikeC" if self.units == "metric" else "FeelsLikeF", "N/A")
            desc = current["weatherDesc"][0]["value"].lower()
            humidity = current.get("humidity", "N/A")
            wind_speed = current.get("windspeedKmph", "N/A")
            unit_sym = "°C" if self.units == "metric" else "°F"

            return (
                f"In {city}, the weather is currently {desc} with a temperature of {temp}{unit_sym}, "
                f"feeling like {feels_like}{unit_sym}. Humidity is {humidity}%, and wind speed is {wind_speed} kilometers per hour."
            )
        return None
