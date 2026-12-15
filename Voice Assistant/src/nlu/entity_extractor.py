import re
from typing import Dict, Any, Optional


class EntityExtractor:
    """
    Extracts structured slot values (entities) from natural language utterances,
    including durations, locations, search terms, and email parameters.
    """

    @staticmethod
    def extract_weather_entities(text: str) -> Dict[str, Any]:
        """Extracts target city from weather queries."""
        text = text.strip()
        # Look for prepositions: 'in <city>', 'for <city>', 'at <city>'
        match = re.search(r"\b(?:in|for|at)\s+([a-zA-Z\s]+?)(?:\s+(?:today|tomorrow|now|please|right now))?$", text, re.IGNORECASE)
        if match:
            city = match.group(1).strip()
            # Clean trailing punctuation or helper words
            city = re.sub(r"\b(today|tomorrow|now|right now|please)\b", "", city, flags=re.IGNORECASE).strip()
            if city:
                return {"city": city}

        # If user just said "weather New York" or "weather Chicago"
        match2 = re.search(r"\bweather\s+([a-zA-Z\s]+)$", text, re.IGNORECASE)
        if match2:
            city = match2.group(1).strip()
            city = re.sub(r"\b(today|tomorrow|now|right now|please)\b", "", city, flags=re.IGNORECASE).strip()
            if city:
                return {"city": city}

        return {"city": None}

    @staticmethod
    def extract_reminder_entities(text: str) -> Dict[str, Any]:
        """
        Extracts duration in seconds and the reminder reminder_text.
        Handles phrasing like 'remind me in 5 minutes to call mom'.
        """
        total_seconds = 0
        text_lower = text.lower()

        # Extract hours
        h_match = re.search(r"(\d+|an?|half\s+an?)\s*(?:hours?|hrs?)", text_lower)
        if h_match:
            val = h_match.group(1)
            if val in ("a", "an"):
                total_seconds += 3600
            elif "half" in val:
                total_seconds += 1800
            else:
                total_seconds += int(val) * 3600

        # Extract minutes
        m_match = re.search(r"(\d+|a|an|half\s+an?)\s*(?:minutes?|mins?)", text_lower)
        if m_match:
            val = m_match.group(1)
            if val in ("a", "an"):
                total_seconds += 60
            elif "half" in val:
                total_seconds += 30
            else:
                total_seconds += int(val) * 60

        # Extract seconds
        s_match = re.search(r"(\d+)\s*(?:seconds?|secs?)", text_lower)
        if s_match:
            total_seconds += int(s_match.group(1))

        # Default fallback if no duration found: 60 seconds
        if total_seconds <= 0:
            total_seconds = 60

        # Extract reminder message/task: after 'to <message>' or 'that <message>'
        msg_match = re.search(r"\b(?:to|that|about)\s+(.+)$", text, re.IGNORECASE)
        if msg_match:
            raw_msg = msg_match.group(1).strip()
            # Strip out any remaining duration phrase from message if present
            cleaned_msg = re.sub(r"\b(in|for|after)\s+\d+\s*(hours?|minutes?|seconds?|mins?|secs?)\b", "", raw_msg, flags=re.IGNORECASE).strip()
            message = cleaned_msg if cleaned_msg else "Your reminder time is up!"
        else:
            message = "Your scheduled reminder alert!"

        return {
            "duration_seconds": total_seconds,
            "message": message
        }

    @staticmethod
    def extract_search_query(text: str) -> str:
        """Extracts clean search terms from a query string."""
        cleaned = re.sub(
            r"^(search\s+for|search\s+the\s+web\s+for|search\s+google\s+for|search\s+online\s+for|search|google|look\s+up|find\s+information\s+on|browse\s+for)\s+",
            "",
            text,
            flags=re.IGNORECASE
        ).strip()
        # Clean trailing polite words
        cleaned = re.sub(r"\b(please|on the web|on google|online)$", "", cleaned, flags=re.IGNORECASE).strip()
        return cleaned if cleaned else text

    @staticmethod
    def extract_knowledge_topic(text: str) -> str:
        """Extracts knowledge query / topic from a question sentence."""
        cleaned = re.sub(
            r"^(who\s+was|who\s+is|what\s+was|what\s+is|what\s+are|where\s+is|when\s+did|why\s+is|how\s+does|how\s+do|tell\s+me\s+about|explain|define)\s+",
            "",
            text,
            flags=re.IGNORECASE
        ).strip()
        cleaned = re.sub(r"[?!\.]", "", cleaned).strip()
        return cleaned if cleaned else text

    @staticmethod
    def extract_email_entities(text: str) -> Dict[str, Optional[str]]:
        """Extracts email recipient, subject, and body if present in utterance."""
        # Check for explicit email pattern
        email_pattern = r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"
        recipient = None
        email_match = re.search(email_pattern, text)
        if email_match:
            recipient = email_match.group(0)
        else:
            # Check for name after 'to <name>'
            to_match = re.search(r"\bto\s+([a-zA-Z0-9_.-]+)", text, re.IGNORECASE)
            if to_match and to_match.group(1).lower() not in ("send", "write", "compose"):
                recipient = to_match.group(1).strip()

        # Subject extraction
        subject = None
        subj_match = re.search(r"\bsubject\s+(?:is\s+)?['\"]?(.+?)(?:\s+\b(?:body|message|saying)\b|['\"]?$)", text, re.IGNORECASE)
        if subj_match:
            subject = subj_match.group(1).strip()
            # Clean quotes if any
            subject = subject.strip("'\"")

        # Body/message extraction
        body = None
        body_match = re.search(r"\b(?:saying|body|message)\s+(?:is\s+)?['\"]?(.+)['\"]?$", text, re.IGNORECASE)
        if body_match:
            body = body_match.group(1).strip().strip("'\"")

        return {
            "recipient": recipient,
            "subject": subject,
            "body": body
        }
