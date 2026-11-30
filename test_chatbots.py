import unittest
from unittest.mock import patch
from urllib.error import URLError

from chatbots import ROOT, answer


class ChatbotTests(unittest.TestCase):
    def test_questions_open_the_right_section(self):
        cases_for_project = {'When is Cedar House open?': 'hours', 'How do I book a workshop?': 'booking', 'Is there colour printing?': 'printing', 'Is there a wheelchair ramp?': 'location', 'How do I cancel a workshop booking?': 'cancel', 'Can we reserve a study room?': 'rooms'}
        project = "website-chatbot"
        for question, key in cases_for_project.items():
            with self.subTest(question=question):
                response = answer(project, question)
                self.assertEqual(response["topic"], key)
                path, anchor = response["source"]["url"].split("#")
                self.assertIn(f'id="{anchor}"', (ROOT / project / path).read_text())

    def test_unknown_topic(self):
        self.assertIsNone(answer("website-chatbot", "distance to Jupiter?")["source"])

    @patch("chatbots.explain", side_effect=URLError("offline"))
    def test_model_offline(self, _):
        result = answer("website-chatbot", 'When is Cedar House open?', generate=True)
        self.assertIn("unavailable", result["mode"])
        self.assertEqual(result["topic"], "hours")
