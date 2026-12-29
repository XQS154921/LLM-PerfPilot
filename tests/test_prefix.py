import importlib.util
from pathlib import Path
import unittest

path = Path(__file__).resolve().parents[1] / "skills/llm-perfpilot/scripts/prefix.py"
spec = importlib.util.spec_from_file_location("prefix", path)
prefix = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prefix)


class PrefixTests(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(arm=a, trial=t, turn=i, input=100,
                          reused=80 if i and a == "candidate" else 0,
                          ttft_ms=10 if i and a == "candidate" else 20,
                          total_ms=30, status="ok")
                     for a in ("baseline", "candidate") for t in (1, 2, 3) for i in (0, 1)]

    def test_reuse_is_allowed(self):
        r = prefix.summarize(self.rows)
        self.assertEqual(r["candidate"], dict(first_ms=20, follow_ms=10, reused=80, sequence_ms=60))

    def test_incomplete_or_invalid(self):
        for rows in (self.rows[:-1], self.rows * 2, []):
            with self.assertRaises(ValueError):
                prefix.summarize(rows)
        for change in (dict(input=99), dict(reused=1), dict(ttft_ms="nan"), dict(status="error")):
            with self.assertRaises(ValueError):
                prefix.summarize([dict(self.rows[0], **change)] + self.rows[1:])
