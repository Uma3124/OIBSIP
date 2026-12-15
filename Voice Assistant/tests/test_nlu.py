import unittest
from src.nlu.intent_classifier import IntentClassifier
from src.nlu.entity_extractor import EntityExtractor


class TestNLU(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.clf = IntentClassifier()

    def test_greeting_intent(self):
        result = self.clf.predict("hello there")
        self.assertEqual(result.intent, "greeting")

    def test_time_intent(self):
        result = self.clf.predict("could you tell me what time it is")
        self.assertEqual(result.intent, "get_time")

    def test_date_intent(self):
        result = self.clf.predict("what is today's date")
        self.assertEqual(result.intent, "get_date")

    def test_weather_intent(self):
        result = self.clf.predict("what's the weather like in Paris")
        self.assertEqual(result.intent, "weather")

    def test_web_search_intent(self):
        result = self.clf.predict("search Google for python machine learning")
        self.assertEqual(result.intent, "web_search")

    def test_email_intent(self):
        result = self.clf.predict("send an email to my colleague")
        self.assertEqual(result.intent, "send_email")

    def test_reminder_intent(self):
        result = self.clf.predict("remind me in 10 minutes to turn off the oven")
        self.assertEqual(result.intent, "set_reminder")

    def test_knowledge_intent(self):
        result = self.clf.predict("who was Albert Einstein")
        self.assertEqual(result.intent, "qa_knowledge")

    def test_exit_intent(self):
        result = self.clf.predict("goodbye")
        self.assertEqual(result.intent, "exit")

    def test_weather_entity_extraction(self):
        entities = EntityExtractor.extract_weather_entities("how cold is it in London right now")
        self.assertEqual(entities.get("city"), "London")

    def test_reminder_entity_extraction(self):
        entities = EntityExtractor.extract_reminder_entities("remind me in 5 minutes to call mom")
        self.assertEqual(entities.get("duration_seconds"), 300)
        self.assertEqual(entities.get("message"), "call mom")

    def test_search_query_extraction(self):
        query = EntityExtractor.extract_search_query("search for quantum computers please")
        self.assertEqual(query, "quantum computers")

    def test_email_entity_extraction(self):
        entities = EntityExtractor.extract_email_entities("send an email to test@example.com subject Meeting body See you at 3pm")
        self.assertEqual(entities.get("recipient"), "test@example.com")
        self.assertEqual(entities.get("subject"), "Meeting")
        self.assertEqual(entities.get("body"), "See you at 3pm")


if __name__ == "__main__":
    unittest.main()
