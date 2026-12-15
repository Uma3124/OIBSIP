import unittest
import time
from pathlib import Path
from src.skills.greetings import GreetingSkill
from src.skills.datetime_skill import DateTimeSkill
from src.skills.web_search import WebSearchSkill
from src.skills.weather import WeatherSkill
from src.skills.email_skill import EmailSkill
from src.skills.reminder import ReminderSkill
from src.skills.knowledge import KnowledgeSkill
from src.skills.custom_command import CustomCommandSkill


class TestSkills(unittest.TestCase):

    def test_greeting_skill(self):
        simple = GreetingSkill.get_simple_hello()
        self.assertIn("Hello", simple)
        greeting = GreetingSkill.get_greeting("Astra")
        self.assertIn("Astra", greeting)

    def test_datetime_skill(self):
        time_str = DateTimeSkill.get_time()
        self.assertTrue(time_str.startswith("The current time is"))
        date_str = DateTimeSkill.get_date()
        self.assertTrue(date_str.startswith("Today is"))
        self.assertIn("2026", DateTimeSkill.get_year())

    def test_web_search_skill(self):
        # Test without opening browser
        result = WebSearchSkill.search("Python tutorials", auto_open=False)
        self.assertIn("Python tutorials", result)
        self.assertIn("Google", result)

    def test_email_skill_dummy_mode(self):
        email_skill = EmailSkill(simulation_mode=True)
        success, message = email_skill.send_email(
            recipient="test@example.com",
            subject="Automated Test",
            body="This is a test email message."
        )
        self.assertTrue(success)
        self.assertIn("simulated and dispatched", message)

    def test_reminder_skill(self):
        alerts = []
        reminder = ReminderSkill(on_alert_callback=lambda msg: alerts.append(msg))
        confirmation = reminder.set_reminder(1, "Test Quick Alert")
        self.assertIn("Reminder set for 1 second", confirmation)
        # Wait 1.3 seconds for timer callback
        time.sleep(1.3)
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0], "Test Quick Alert")

    def test_knowledge_skill(self):
        knowledge = KnowledgeSkill()
        answer = knowledge.answer("what is the capital of France")
        self.assertIn("Paris", answer)
        answer_einstein = knowledge.answer("who was Albert Einstein")
        self.assertIn("Einstein", answer_einstein)

    def test_custom_command_skill(self, tmp_path=None):
        import tempfile
        temp_file = Path(tempfile.gettempdir()) / "test_commands.json"
        try:
            skill = CustomCommandSkill(temp_file)
            skill.add_command("test trigger", "text_response", "", "Custom Response Executed")
            match = skill.find_match("please test trigger now")
            self.assertIsNotNone(match)
            success, resp = skill.execute(match)
            self.assertTrue(success)
            self.assertEqual(resp, "Custom Response Executed")
        finally:
            if temp_file.exists():
                temp_file.unlink()

    def test_tts_thread_safety(self):
        import threading
        from src.speech.tts import TextToSpeech

        spoken = []
        tts = TextToSpeech()
        tts.on_speak_start = lambda msg: spoken.append(msg)
        try:
            tts.speak("First utterance")
            worker = threading.Thread(target=lambda: tts.speak("Worker utterance"))
            worker.start()
            worker.join(timeout=5.0)
            self.assertEqual(spoken, ["First utterance", "Worker utterance"])
        finally:
            tts.close()


if __name__ == "__main__":
    unittest.main()
