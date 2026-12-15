import re
from typing import Optional, Dict


LOCAL_KNOWLEDGE_BASE: Dict[str, str] = {
    "albert einstein": (
        "Albert Einstein was a German-born theoretical physicist, widely acknowledged to be one of the greatest "
        "and most influential physicists of all time. He is best known for developing the theory of relativity."
    ),
    "python": (
        "Python is a high-level, interpreted, general-purpose programming language. Its design philosophy emphasizes "
        "code readability with the use of significant indentation. It was created by Guido van Rossum."
    ),
    "speed of light": (
        "The speed of light in vacuum is exactly 299,792,458 meters per second, which is approximately 300,000 "
        "kilometers per second or about 186,282 miles per second."
    ),
    "distance to the moon": (
        "The average distance from the Earth to the Moon is about 384,400 kilometers (238,855 miles)."
    ),
    "capital of france": "The capital of France is Paris.",
    "capital of japan": "The capital of Japan is Tokyo.",
    "capital of the united states": "The capital of the United States is Washington, D.C.",
    "capital of india": "The capital of India is New Delhi.",
    "capital of the uk": "The capital of the United Kingdom is London.",
    "capital of germany": "The capital of Germany is Berlin.",
    "photosynthesis": (
        "Photosynthesis is the biological process used by plants, algae, and certain bacteria to synthesize nutrients "
        "from carbon dioxide and water using light energy, releasing oxygen as a byproduct."
    ),
    "artificial intelligence": (
        "Artificial Intelligence (AI) refers to computer systems capable of performing tasks that typically require human "
        "intelligence, such as visual perception, speech recognition, decision-making, and translation between languages."
    ),
    "black hole": (
        "A black hole is a region of spacetime where gravity is so strong that nothing, including light or other "
        "electromagnetic waves, has enough energy to escape its event horizon."
    ),
    "dna": (
        "DNA, or deoxyribonucleic acid, is the hereditary material in humans and almost all other organisms that carries "
        "genetic instructions for development, functioning, and reproduction."
    ),
    "who created you": (
        "I was created as an intelligent Python voice assistant, powered by natural language understanding, "
        "speech recognition, and smart automation capabilities."
    ),
    "what can you do": (
        "I can answer questions, tell you the time and date, check live weather, set audible reminders, send emails, "
        "perform web searches, execute custom voice shortcuts, and more!"
    )
}


class KnowledgeSkill:
    """
    Answers general knowledge questions using a hybrid system:
    1. Fast offline local knowledge base
    2. Wikipedia API for comprehensive live online queries
    """

    def __init__(self, sentences: int = 2):
        self.sentences = sentences

    def answer(self, query: str) -> str:
        """Finds an answer for the given question or topic."""
        if not query or not query.strip():
            return "What would you like to know?"

        cleaned = query.lower().strip()
        cleaned = re.sub(r"[?!.,]", "", cleaned)

        # 1. Check local knowledge base first
        for key, answer in LOCAL_KNOWLEDGE_BASE.items():
            if key in cleaned:
                return answer

        # 2. Try Wikipedia online API
        try:
            import wikipedia
            wikipedia.set_lang("en")
            summary = wikipedia.summary(query, sentences=self.sentences, auto_suggest=True)
            # Remove any unwanted citation brackets like [1], [2]
            summary = re.sub(r"\[\d+\]", "", summary).strip()
            return summary
        except Exception as e:
            # Check if exception is DisambiguationError
            if "DisambiguationError" in type(e).__name__:
                try:
                    options = getattr(e, "options", [])
                    if options:
                        first_opt = options[0]
                        import wikipedia
                        summary = wikipedia.summary(first_opt, sentences=self.sentences)
                        return f"Regarding {first_opt}: {summary}"
                except Exception:
                    pass

        # 3. Graceful fallback explanation
        return (
            f"I couldn't find a direct answer for '{query}' in my knowledge base. "
            f"Would you like me to perform a web search for '{query}'?"
        )
