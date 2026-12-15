import datetime
import random


class GreetingSkill:
    """Handles conversational greetings, time-aware greetings, and assistant identity."""

    GREETINGS = [
        "Hello! How can I assist you today?",
        "Hi there! What can I do for you?",
        "Greetings! I'm listening, how may I help?",
        "Hello! Ready for your commands."
    ]

    @classmethod
    def get_greeting(cls, assistant_name: str = "Astra") -> str:
        """Returns a friendly, time-aware greeting."""
        hour = datetime.datetime.now().hour
        if 5 <= hour < 12:
            time_greeting = "Good morning!"
        elif 12 <= hour < 17:
            time_greeting = "Good afternoon!"
        elif 17 <= hour < 22:
            time_greeting = "Good evening!"
        else:
            time_greeting = "Hello!"

        choice = random.choice(cls.GREETINGS)
        return f"{time_greeting} I am {assistant_name}. {choice}"

    @classmethod
    def get_simple_hello(cls) -> str:
        """Predefined standard greeting for 'Hello'."""
        return "Hello! How can I help you today?"

    @classmethod
    def get_farewell(cls) -> str:
        """Farewell response when exiting."""
        farewells = [
            "Goodbye! Have a productive and wonderful day!",
            "See you later! Feel free to call me whenever you need help.",
            "Shutting down voice interface. Have a great day!"
        ]
        return random.choice(farewells)
