import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/llm-perfpilot/scripts/context_probe.py"
spec = importlib.util.spec_from_file_location("probe", SCRIPT)
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class ContextProbeTests(unittest.TestCase):
    def setUp(self):
        self.prompt, self.answer = probe.fixture(101, 823)
        self.response = {"usage": {"prompt_tokens": 65012, "completion_tokens": 20},
                         "choices": [{"finish_reason": "stop",
                                      "message": {"content": self.answer}}]}

    def passed(self):
        return all(probe.check(self.response, self.answer, 65000, 65536, 512).values())

    def test_positions(self):
        lines = self.prompt.splitlines()
        self.assertEqual(self.answer.split(), [lines[i].split("=")[1] for i in (0, 50, 100)])
        self.assertNotIn(self.answer, lines[-1])
        self.assertNotEqual(self.answer, probe.fixture(101, 824)[1])
        self.assertTrue(self.passed())

    def test_usage(self):
        for n in (64999, 65025):
            self.response["usage"]["prompt_tokens"] = n
            self.assertFalse(self.passed())
        self.response["usage"]["prompt_tokens"] = 65012
        self.response["usage"]["completion_tokens"] = 513
        self.assertFalse(self.passed())
        self.response["usage"]["completion_tokens"] = True
        with self.assertRaises(ValueError):
            self.passed()

    def test_truncation_and_wrong_answer(self):
        choice = self.response["choices"][0]
        choice["finish_reason"] = "length"
        self.assertFalse(self.passed())
        choice["finish_reason"] = "stop"
        choice["message"]["content"] = self.answer.split()[-1]
        self.assertFalse(self.passed())
