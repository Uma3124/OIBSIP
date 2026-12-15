import os
import json
import datetime
from pathlib import Path
from typing import Optional, Dict, Any, Callable

from ..config import config, CUSTOM_COMMANDS_PATH
from ..speech.recognizer import SpeechRecognizer, SpeechResult
from ..speech.tts import TextToSpeech
from ..nlu.intent_classifier import IntentClassifier, IntentResult
from ..nlu.entity_extractor import EntityExtractor
from ..skills.greetings import GreetingSkill
from ..skills.datetime_skill import DateTimeSkill
from ..skills.web_search import WebSearchSkill
from ..skills.weather import WeatherSkill
from ..skills.email_skill import EmailSkill
from ..skills.reminder import ReminderSkill
from ..skills.knowledge import KnowledgeSkill
from ..skills.custom_command import CustomCommandSkill


class VoiceAssistant:
    """
    Central Orchestrator for Astra Voice Assistant.
    Coordinates audio I/O, natural language intent resolution, and skill execution.
    """

    def __init__(self, on_message_callback: Optional[Callable[[str, str], None]] = None):
        self.config = config
        self.assistant_name = self.config.assistant_name
        self.on_message_callback = on_message_callback  # Callback for GUI (role, message)

        # Initialize Speech & Audio
        tts_cfg = self.config.tts_settings
        self.tts = TextToSpeech(
            rate=tts_cfg.get("rate", 185),
            volume=tts_cfg.get("volume", 0.95),
            voice_index=tts_cfg.get("voice_index", 0)
        )

        sp_cfg = self.config.speech_settings
        self.recognizer = SpeechRecognizer(
            energy_threshold=sp_cfg.get("energy_threshold", 300),
            dynamic_energy_threshold=sp_cfg.get("dynamic_energy_threshold", True),
            pause_threshold=sp_cfg.get("pause_threshold", 0.8),
            language=sp_cfg.get("language", "en-US")
        )

        # Initialize NLU
        self.intent_classifier = IntentClassifier(confidence_threshold=0.35)

        # Initialize Skills
        self.custom_commands = CustomCommandSkill(CUSTOM_COMMANDS_PATH)
        self.reminder = ReminderSkill(
            tts_instance=self.tts,
            on_alert_callback=self._handle_reminder_alert
        )
        self.weather = WeatherSkill(
            api_key=self.config.openweather_api_key,
            default_city=self.config.default_city,
            units=self.config.get("weather", {}).get("units", "metric")
        )
        self.email = EmailSkill(
            smtp_server=self.config.get("email", {}).get("smtp_server", "smtp.gmail.com"),
            smtp_port=self.config.get("email", {}).get("smtp_port", 587),
            use_tls=self.config.get("email", {}).get("use_tls", True),
            sender_email=self.config.email_address,
            sender_password=self.config.email_password,
            simulation_mode=self.config.email_simulation_mode,
            dummy_sender=self.config.get("email", {}).get("dummy_sender", "test_voice_assistant@example.com")
        )
        self.knowledge = KnowledgeSkill()

        # Conversation History
        self.history = []
        self.is_running = True

    def _handle_reminder_alert(self, message: str):
        """Dispatches reminder alert to GUI/callbacks if present."""
        if self.on_message_callback:
            self.on_message_callback("assistant", f"⏰ [REMINDER ALERT] {message}")

    def speak(self, text: str, async_mode: bool = False):
        """Speaks output and logs to conversation history."""
        self.history.append({"role": "assistant", "text": text, "timestamp": str(datetime.datetime.now())})
        if self.on_message_callback:
            self.on_message_callback("assistant", text)
        self.tts.speak(text, async_mode=async_mode)

    def listen(self) -> SpeechResult:
        """Captures voice input via the speech recognizer."""
        return self.recognizer.listen()

    def process_command(self, raw_input: str) -> str:
        """
        Takes raw spoken or typed text, resolves intent, executes the relevant skill,
        and provides audio feedback.
        """
        if not raw_input or not raw_input.strip():
            return "No input provided."

        user_text = raw_input.strip()
        self.history.append({"role": "user", "text": user_text, "timestamp": str(datetime.datetime.now())})
        if self.on_message_callback:
            self.on_message_callback("user", user_text)

        # 1. First priority: Check custom commands
        custom_match = self.custom_commands.find_match(user_text)
        if custom_match:
            success, response = self.custom_commands.execute(custom_match)
            self.speak(response)
            return response

        # 2. Predict intent via NLU
        result = self.intent_classifier.predict(user_text)
        intent = result.intent

        # 3. Dispatch to Skill Handler
        response = ""

        if intent == "greeting":
            response = GreetingSkill.get_greeting(self.assistant_name)

        elif intent == "get_time":
            response = DateTimeSkill.get_time()

        elif intent == "get_date":
            response = DateTimeSkill.get_date()

        elif intent == "web_search":
            query = EntityExtractor.extract_search_query(user_text)
            response = WebSearchSkill.search(query)

        elif intent == "weather":
            entities = EntityExtractor.extract_weather_entities(user_text)
            city = entities.get("city")
            response = self.weather.get_weather(city)

        elif intent == "send_email":
            entities = EntityExtractor.extract_email_entities(user_text)
            recipient = entities.get("recipient")
            subject = entities.get("subject") or "Voice Assistant Message"
            body = entities.get("body") or f"This is an automated message sent via {self.assistant_name} Voice Assistant."

            # If recipient wasn't detected in single sentence, provide smart guidance
            if not recipient:
                response = (
                    "To send an email, please specify the recipient. For example: "
                    "'Send an email to user@example.com subject Project Updates message Hello world'."
                )
            else:
                success, status_msg = self.email.send_email(recipient, subject, body)
                response = status_msg

        elif intent == "set_reminder":
            entities = EntityExtractor.extract_reminder_entities(user_text)
            duration = entities.get("duration_seconds", 60)
            message = entities.get("message", "Reminder alert!")
            response = self.reminder.set_reminder(duration, message)

        elif intent == "qa_knowledge":
            topic = EntityExtractor.extract_knowledge_topic(user_text)
            response = self.knowledge.answer(topic)

        elif intent == "add_command":
            response = (
                "You can add custom commands directly in custom_commands.json, or configure shortcuts "
                "with actions: text_response, open_url, open_app, or run_command."
            )

        elif intent == "help":
            response = (
                f"I am {self.assistant_name}, your personal voice assistant. Here is what I can do:\n"
                "- Greet you and chat\n"
                "- Tell you the current time and date\n"
                "- Perform web searches on Google and YouTube\n"
                "- Read out live weather reports\n"
                "- Send emails via SMTP or test dummy mode\n"
                "- Set timed reminders with audible alarms\n"
                "- Answer general knowledge questions\n"
                "- Execute and manage custom voice commands\n"
                "- Say 'exit' or 'goodbye' to quit."
            )

        elif intent == "exit":
            response = GreetingSkill.get_farewell()
            self.is_running = False

        else:
            # Fallback to QA or graceful repetition request
            qa_res = self.knowledge.answer(user_text)
            if not qa_res.startswith("I couldn't find a direct answer"):
                response = qa_res
            else:
                response = "I'm sorry, I didn't quite catch that. Could you please repeat or rephrase your request?"

        self.speak(response)
        return response

    def listen_and_respond(self) -> Optional[str]:
        """
        Executes a single cycle of:
        1. Capture voice from microphone
        2. Handle any recognition or network errors gracefully
        3. If understood, process and speak response
        """
        speech_res = self.listen()

        if speech_res.is_success:
            print(f"\n👤 You said: '{speech_res.text}'")
            return self.process_command(speech_res.text)

        # Graceful error handling as required by Feature Checklist
        if speech_res.error_type == "timeout":
            # Don't annoy user with speech on pure silence timeout, just return
            print("⏳ Listening timed out. (No speech detected)")
            return None

        elif speech_res.error_type == "unintelligible":
            msg = "I'm sorry, I didn't quite catch that. Could you please repeat?"
            self.speak(msg)
            return msg

        elif speech_res.error_type == "network_error":
            msg = "I'm having trouble connecting to the speech recognition service. Please check your internet connection."
            self.speak(msg)
            return msg

        elif speech_res.error_type == "no_mic":
            msg = "No audio input microphone was detected on this device. Please connect a microphone or use text input mode."
            print(f"[Warning] {msg}")
            return msg

        else:
            msg = "An unexpected error occurred while capturing audio. Please try again."
            self.speak(msg)
            return msg
