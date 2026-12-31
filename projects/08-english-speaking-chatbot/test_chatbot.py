"""Offline checks. This file never sends a real API request."""
from pathlib import Path
from types import SimpleNamespace
import json
import tempfile
import unittest

from chatbot import ChatSession


class FakeResponses:
    def __init__(self):
        self.calls = []
        self.fail = False

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.fail:
            raise RuntimeError("simulated failure")
        return SimpleNamespace(
            status="completed", output_text="What would you like to practice?",
            output=[{"role": "assistant", "content": "What would you like to practice?"}],
            usage=SimpleNamespace(input_tokens=20, output_tokens=10))


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "prompts").mkdir()
        (self.root / "prompts" / "v2.txt").write_text("Tutor test prompt", encoding="utf-8")
        self.responses = FakeResponses()
        self.bot = ChatSession(self.root, client=SimpleNamespace(responses=self.responses))

    def tearDown(self):
        self.temp.cleanup()

    def test_full_history_and_instructions(self):
        self.bot.send("/start")
        self.bot.send("Coffee please")
        second = self.responses.calls[1]
        self.assertEqual(len(second["input"]), 3)
        self.assertEqual(second["instructions"], "Tutor test prompt")
        self.assertFalse(second["store"])
        self.assertEqual(self.bot.usage["input_tokens"], 40)

    def test_failure_preserves_state(self):
        self.bot.send("/start")
        before = list(self.bot.history)
        self.responses.fail = True
        with self.assertRaises(RuntimeError):
            self.bot.send("Another message")
        self.assertEqual(self.bot.history, before)
        self.assertEqual(len(self.bot.messages), 2)
        self.assertEqual(self.bot.request_count, 1)

    def test_export_and_key_redaction(self):
        self.bot.send("Example token " + "sk-proj-" + "test01234567890123456789")
        md, js = self.bot.save()
        for path in (md, js):
            self.assertNotIn("sk-proj-", path.read_text(encoding="utf-8"))
        data = json.loads(js.read_text(encoding="utf-8"))
        self.assertEqual(len(data["messages"]), 2)
        self.assertNotIn("client", data)

    def test_blank_and_length_limits(self):
        for message in ("  ", "x" * 4001):
            with self.assertRaises(ValueError):
                self.bot.send(message)
        self.assertEqual(len(self.responses.calls), 0)

    def test_prompt_version_selection(self):
        self.assertEqual(self.bot.prompt_path.name, "v2.txt")
        older = self.root / "prompts" / "v1.txt"
        older.write_text("Previous prompt", encoding="utf-8")
        session = ChatSession(self.root, prompt_path=older,
                              client=SimpleNamespace(responses=self.responses))
        session.send("Hello there tutor")
        self.assertEqual(self.responses.calls[-1]["instructions"], "Previous prompt")


if __name__ == "__main__":
    unittest.main()
