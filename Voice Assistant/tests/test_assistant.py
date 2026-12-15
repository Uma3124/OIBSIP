import unittest
from src.core.assistant import VoiceAssistant


class TestVoiceAssistant(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.assistant = VoiceAssistant()

    def test_hello_command(self):
        resp = self.assistant.process_command("Hello")
        self.assertTrue(len(resp) > 0)
        self.assertIn("Astra", resp)

    def test_time_command(self):
        resp = self.assistant.process_command("what time is it")
        self.assertIn("The current time is", resp)

    def test_date_command(self):
        resp = self.assistant.process_command("tell me the date")
        self.assertIn("Today is", resp)

    def test_custom_command_execution(self):
        resp = self.assistant.process_command("tell me a joke")
        self.assertIn("bugs", resp)

    def test_reminder_command(self):
        resp = self.assistant.process_command("remind me in 30 seconds to test assistant")
        self.assertIn("Reminder set", resp)

    def test_email_command(self):
        resp = self.assistant.process_command(
            "send an email to dummy@example.com subject Hello message Testing assistant email"
        )
        self.assertIn("Email successfully simulated", resp)

    def test_knowledge_command(self):
        resp = self.assistant.process_command("what is python")
        self.assertIn("Python", resp)

    def test_unintelligible_graceful_handling(self):
        resp = self.assistant.process_command("xyzqwe random gibberish 1238912")
        self.assertTrue(
            "repeat" in resp.lower() or "search" in resp.lower() or "catch that" in resp.lower()
        )


if __name__ == "__main__":
    unittest.main()
