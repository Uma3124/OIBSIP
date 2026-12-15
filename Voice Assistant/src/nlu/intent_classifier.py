import re
import numpy as np
from typing import Dict, List, Tuple, Optional
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline


class IntentResult:
    """Encapsulates the detected intent, confidence score, and entities."""

    def __init__(self, intent: str, confidence: float, raw_text: str, cleaned_text: str):
        self.intent = intent
        self.confidence = confidence
        self.raw_text = raw_text
        self.cleaned_text = cleaned_text
        self.entities: Dict[str, any] = {}

    def __repr__(self) -> str:
        return f"<IntentResult intent='{self.intent}' conf={self.confidence:.2f} entities={self.entities}>"


TRAINING_DATA: Dict[str, List[str]] = {
    "greeting": [
        "hello",
        "hi",
        "hey there",
        "good morning",
        "good afternoon",
        "good evening",
        "hey astra",
        "hello assistant",
        "how are you doing",
        "greetings",
        "how's it going",
        "hey buddy",
        "what's up",
        "hi assistant",
        "good day to you"
    ],
    "get_time": [
        "what time is it",
        "what time is it right now",
        "tell me the time",
        "current time please",
        "what is the current time",
        "do you have the time",
        "can you tell me what time it is",
        "could you please tell me what time it is",
        "please tell me the time",
        "what is the clock showing",
        "give me the current time",
        "what's the time"
    ],
    "get_date": [
        "what is today's date",
        "tell me the date",
        "what day is it today",
        "what's the date today",
        "which day of the week is it",
        "what year is this",
        "can you tell me today's date",
        "what is the current date",
        "today's date please",
        "which month are we in"
    ],
    "web_search": [
        "search for quantum computing",
        "search the web for pasta recipes",
        "look up machine learning tutorials",
        "google best restaurants nearby",
        "search google for python tips",
        "find information on space exploration",
        "can you search online for the latest news",
        "web search artificial intelligence",
        "look up who won the world cup",
        "search the internet for weather forecast in Miami",
        "search youtube for relax music",
        "browse for python programming books",
        "google electric cars"
    ],
    "weather": [
        "what is the weather like",
        "what's the weather in Seattle",
        "how cold is it in London right now",
        "tell me the weather forecast for Paris",
        "will it rain today in Tokyo",
        "what is the temperature outside",
        "how hot is it in Miami",
        "is it going to snow today",
        "give me the current weather report",
        "what's the temperature in New York",
        "check the weather in Chicago",
        "what is the climate like right now in Berlin",
        "weather update please"
    ],
    "send_email": [
        "send an email",
        "send an email to my colleague",
        "compose an email",
        "write an email to test@example.com",
        "shoot an email to boss",
        "send a message via email",
        "email john regarding the project updates",
        "draft and send an email",
        "dispatch an email to my friend",
        "can you send an email for me"
    ],
    "set_reminder": [
        "set a reminder for 5 minutes",
        "remind me in 10 minutes to take medicine",
        "set a timer for 30 seconds",
        "remind me in 1 hour to join the team meeting",
        "alert me in 15 seconds to check the oven",
        "set a reminder to call mom in 2 minutes",
        "wake me up in 20 minutes",
        "remind me after 45 seconds to stretch",
        "create a timed reminder for 1 minute"
    ],
    "qa_knowledge": [
        "who was Albert Einstein",
        "what is the capital of France",
        "tell me about photosynthesis",
        "who wrote Romeo and Juliet",
        "what is the speed of light",
        "who is the president of the United States",
        "explain the theory of relativity",
        "how tall is Mount Everest",
        "what is a black hole",
        "what does DNA stand for",
        "who painted the Mona Lisa",
        "how far is the moon from Earth"
    ],
    "add_command": [
        "add a custom command",
        "create a custom command",
        "teach you a new command",
        "add a new voice command",
        "create a new shortcut command",
        "register a custom command"
    ],
    "help": [
        "what can you do",
        "help me",
        "what are your features",
        "list your commands",
        "show available skills",
        "how do I use you",
        "what commands do you support"
    ],
    "exit": [
        "exit",
        "quit",
        "goodbye",
        "bye",
        "stop listening",
        "shut down",
        "terminate",
        "close assistant",
        "see you later",
        "have a good day"
    ]
}


class IntentClassifier:
    """
    NLP Intent Classifier utilizing TF-IDF vectorization and Logistic Regression
    with confidence estimation, free-form text normalization, and fallback heuristics.
    """

    def __init__(self, confidence_threshold: float = 0.35):
        self.confidence_threshold = confidence_threshold
        self.pipeline: Optional[Pipeline] = None
        self.classes: List[str] = []
        self._train_model()

    def _train_model(self):
        """Trains the internal intent classification model from synthetic corpus."""
        texts = []
        labels = []
        for intent, examples in TRAINING_DATA.items():
            for text in examples:
                texts.append(self._preprocess(text))
                labels.append(intent)

        self.pipeline = Pipeline([
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
            ("clf", LogisticRegression(C=1.0, max_iter=200, random_state=42))
        ])
        self.pipeline.fit(texts, labels)
        self.classes = list(self.pipeline.classes_)

    def _preprocess(self, text: str) -> str:
        """Cleans and standardizes input sentence."""
        text = text.lower().strip()
        # Remove common assistant wake words
        text = re.sub(r"^(hey\s+|okay\s+|ok\s+)?(astra|alexa|assistant|siri)[,\s]*", "", text).strip()
        # Normalize punctuation
        text = re.sub(r"[^\w\s@\.]", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text

    def predict(self, raw_text: str) -> IntentResult:
        """
        Predicts intent for free-form spoken text.
        Returns IntentResult with predicted intent and confidence.
        """
        cleaned = self._preprocess(raw_text)
        if not cleaned:
            return IntentResult("unknown", 0.0, raw_text, "")

        # Quick rule-based overrides for clear edge-cases
        # 1. Exit words
        if cleaned in ["exit", "quit", "bye", "goodbye", "close", "stop"]:
            return IntentResult("exit", 1.0, raw_text, cleaned)

        # 2. Add custom command
        if any(phrase in cleaned for phrase in ["add custom command", "create custom command", "add a command", "create a command", "teach you a new command"]):
            return IntentResult("add_command", 0.95, raw_text, cleaned)

        # 3. Email explicit triggers (take precedence over greetings in message/subject)
        if re.search(r"\b(send|write|compose|dispatch)\b.*\bemail\b", cleaned):
            return IntentResult("send_email", 0.95, raw_text, cleaned)

        # 4. Reminder explicit triggers
        if re.search(r"\b(remind me|set a (timer|reminder)|alert me)\b", cleaned):
            return IntentResult("set_reminder", 0.95, raw_text, cleaned)

        # 5. Search explicit triggers
        if re.search(r"^(search|google|look up|find information on)\b", cleaned):
            return IntentResult("web_search", 0.95, raw_text, cleaned)

        # 6. Time / Date explicit triggers
        if re.search(r"\b(what\s+time|current\s+time|the\s+time|time\s+is\s+it|clock\s+showing)\b", cleaned):
            return IntentResult("get_time", 0.95, raw_text, cleaned)
        if re.search(r"\b(the\s+date|today\s*'?s\s+date|current\s+date|what\s+day\s+is\s+it|which\s+day|what\s+year|date\s+today)\b", cleaned):
            return IntentResult("get_date", 0.95, raw_text, cleaned)

        # 7. Weather explicit triggers
        if re.search(r"\b(weather|temperature|forecast|how cold|how hot|will it rain|is it raining)\b", cleaned):
            return IntentResult("weather", 0.95, raw_text, cleaned)

        # 8. Greetings triggers (at beginning of utterance or standalone)
        if re.search(r"^(hello|hi|hey|good\s+morning|good\s+afternoon|good\s+evening|greetings|howdy|what's\s+up)\b", cleaned) or cleaned in ["hello", "hi", "hey"]:
            return IntentResult("greeting", 0.95, raw_text, cleaned)

        # Model inference
        probs = self.pipeline.predict_proba([cleaned])[0]
        max_idx = int(np.argmax(probs))
        confidence = float(probs[max_idx])
        predicted_intent = self.classes[max_idx]

        # Heuristic QA fallback if confidence is low but sentence looks like a question
        if confidence < self.confidence_threshold:
            if re.match(r"^(who|what|where|when|why|how|explain|define|tell me about)\b", cleaned):
                return IntentResult("qa_knowledge", 0.65, raw_text, cleaned)
            return IntentResult("unknown", confidence, raw_text, cleaned)

        return IntentResult(predicted_intent, confidence, raw_text, cleaned)
