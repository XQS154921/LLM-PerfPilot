import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/llm-perfpilot"


class SearchAudit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.ledger = self.root / "search.csv"
        with (SKILL / "templates/search.csv").open(encoding="utf8") as stream:
            self.header, *self.rows = csv.reader(stream)
        for name in ("notes", "near", "restart"):
            (self.root / name).write_text(name, encoding="utf8")
        self.trials()

    def trials(self, count=3, status="ok"):
        header = (SKILL / "templates/runs.csv").read_text().strip()
        with (self.root / "runs.csv").open("w", encoding="utf8") as stream:
            print(header, file=stream)
            for arm in ("baseline", "candidate"):
                for n in range(1, count + 1):
                    print(f"{arm},chat,A,{n},128,0,64,100,500,120,620,{status}", file=stream)

    def fill(self):
        for row in self.rows:
            row[1:] = ["excluded", "notes", "unsupported by test backend"]
        for step in ("threads", "batch", "combine"):
            self.mark(step, "tested")
        for step in ("quality", "context", "sustain"):
            self.mark(step, "pass")
        self.mark("confirm", "pass", "runs.csv")
        self.mark("refine", "flat", "near")
        self.rows.insert(self.index("confirm"), ["refine", "flat", "restart", "alternate"])
        self.mark("stop", "plateau")

    def index(self, step):
        return next(i for i, row in enumerate(self.rows) if row[0] == step)

    def mark(self, step, status, evidence="notes"):
        self.rows[self.index(step)][1:] = [status, evidence, "test finding"]

    def check(self, expected=None):
        with self.ledger.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(self.header)
            writer.writerows(self.rows)
        result = subprocess.run(
            [sys.executable, str(SKILL / "scripts/audit.py"), str(self.ledger)],
            cwd=self.root, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, int(expected is not None), result.stderr)
        if expected:
            self.assertIn(expected, result.stderr)

    def test_empty_template_and_partial_search(self):
        self.check("pending")
        self.fill()
        self.rows.pop(self.index("external"))
        self.check("external: missing")

    def test_plateau_and_reset(self):
        self.fill()
        self.check()
        self.mark("refine", "gain", "near")
        self.check("two consecutive")
        self.mark("refine", "flat", "restart")
        self.check("distinct evidence")

    def test_exhaustive_finite_scope(self):
        self.fill()
        self.rows.pop(self.index("refine"))
        self.mark("stop", "exhausted")
        self.check("exhausted search")
        self.mark("refine", "exhausted")
        self.mark("threads", "excluded")
        self.mark("combine", "excluded")
        self.check()
        self.mark("batch", "excluded")
        self.check("no measured route")

    def test_combinations_and_gates(self):
        self.fill()
        self.mark("combine", "excluded")
        self.check("combine:")
        self.mark("combine", "incompatible")
        self.check()
        for gate in ("quality", "context", "sustain"):
            self.mark(gate, "blocked")
            self.check(gate + ": blocked")
            self.mark(gate, "pass")

    def test_paired_evidence(self):
        self.fill()
        self.trials(2)
        self.check(">=3")
        self.trials(status="oom")
        self.check("invalid paired")
        self.mark("confirm", "pass", "unavailable")
        self.check("evidence file")

    def test_invalid_ledger(self):
        self.fill()
        self.rows.append(self.rows[0])
        self.check("duplicate")
        self.rows[-1] = ["bad"]
        self.check("invalid columns")
        self.rows[-1] = ["refine", "gain", "notes", "new winner"]
        self.check("stop must be the last row")

    def test_bilingual_routes(self):
        for suffix in (".md", ".zh-CN.md"):
            instructions = (SKILL / ("SKILL" + suffix)).read_text(encoding="utf8")
            self.assertIn("references/search" + suffix, instructions)
            self.assertIn("scripts/audit.py", instructions)
            guide = (SKILL / ("references/search" + suffix)).read_text(encoding="utf8")
            for step, *_ in self.rows[:self.index("combine")]:
                self.assertIn("| " + step + " |", guide)
