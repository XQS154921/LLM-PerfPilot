import csv
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "llm-perfpilot"
HEADER = (SKILL / "templates/runs.csv").read_text(encoding="utf-8").strip()
SCRIPT = SKILL / "scripts/compare.py"
A = "baseline,chat,case,1,100,20,10,400,500,600,1100,ok"
B = "candidate,chat,case,1,100,20,10,200,250,300,550,ok"


class Comparisons(unittest.TestCase):
    def run_csv(self, *rows, expected=0):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "runs.csv"
            path.write_text("\n".join([HEADER, *rows]), encoding="utf-8")
            p = subprocess.run([sys.executable, str(SCRIPT), str(path)],
                               text=True, capture_output=True)
            self.assertEqual(p.returncode, expected, p.stdout + p.stderr)
            return p.stdout + p.stderr

    def test_rates_and_latency(self):
        output = self.run_csv(A, B)
        self.assertEqual(output.count("2.00x"), 4)
        self.assertIn("200.0 -> 400.0 tok/s", output)
        self.assertIn("fewer than three", output)

    def test_failures_and_unmatched_trials(self):
        for row in ["candidate,chat,case,1,,,,,,,,oom",
                    B.replace("case,1", "case,2"), B.replace(",20,", ",0,")]:
            self.assertIn("blocked", self.run_csv(A, row, expected=1))

    def test_invalid_data(self):
        for row in [A, B.replace(",250,", ",nan,"), B.replace(",250,", ",0,"),
                    B.replace(",20,", ",101,"), B + ",extra"]:
            self.run_csv(A, row, expected=2)

    def test_cautions(self):
        output = self.run_csv(A.replace("20,10,400", ",10,"),
                              B.replace("20,10,200", ",20,"))
        self.assertIn("cache reuse unknown", output)
        self.assertIn("output lengths differ", output)
        self.assertIn("skipped", output)

    def test_example(self):
        path = ROOT / "examples/strata.csv"
        with path.open(encoding="utf-8", newline="") as f:
            self.assertEqual(next(csv.reader(f)), HEADER.split(","))
        output = self.run_csv(*path.read_text(encoding="utf-8").splitlines()[1:])
        self.assertIn("19.6 -> 55.3 tok/s  (2.82x)", output)
        self.assertNotIn("caution", output)


class Documentation(unittest.TestCase):
    def test_links_and_skill_portability(self):
        for f in ROOT.rglob("*.md"):
            if ".git" in f.parts or ".local" in f.parts:
                continue
            text = f.read_text(encoding="utf-8")
            for href in re.findall(r"\]\(([^)]+)\)", text):
                if href.startswith("https://"):
                    continue
                name, _, anchor = href.partition("#")
                dest = (f.parent / name).resolve() if name else f
                self.assertTrue(dest.is_file() or dest == SKILL, (f, href))
                boundary = SKILL if SKILL in f.parents else ROOT
                self.assertIn(boundary, dest.parents, (f, href))
                if anchor:
                    self.assertIn(f'id="{anchor}"', dest.read_text(encoding="utf-8"))

    def test_language_switches(self):
        for folder in (ROOT, ROOT / "examples", SKILL, SKILL / "references", SKILL / "templates"):
            for en in folder.glob("*.md"):
                if en.name == "AGENTS.md" or en.name.endswith(".zh-CN.md"):
                    continue
                zh = en.with_suffix(".zh-CN.md")
                for source, destination in [(en, zh), (zh, en)]:
                    self.assertIn(f"]({destination.name})", source.read_text(encoding="utf-8"))

    def test_skill_metadata(self):
        meta = (SKILL / "SKILL.md").read_text(encoding="utf-8").split("---", 2)[1]
        self.assertIn("name: " + SKILL.name, meta)
        self.assertIn("description: ", meta)


if __name__ == "__main__":
    unittest.main()
