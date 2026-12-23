"""Check search coverage and paired evidence. Never run an inference engine."""
import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

import compare

ROUTES = "backend placement experts threads kernels batch kv reuse mtp external lookup".split()
STAGES = ["combine", "refine", "confirm", "quality", "context", "sustain", "stop"]
HEADER = ["step", "status", "evidence", "finding"]


def check_trials(path):
    for workload, arms in compare.load(path).items():
        if not compare.compare(workload, arms):
            raise ValueError(f"{workload}: invalid paired evidence")
        counts = Counter(case for case, _ in arms["baseline"])
        if min(counts.values()) < 3:
            raise ValueError(f"{workload}: need >=3 matched trials per case")


def audit(path):
    errors = []
    seen = set()
    measured = set()
    excluded = set()
    rounds = []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != HEADER:
            raise ValueError("use templates/search.csv header")
        for row in reader:
            if None in row or None in row.values():
                errors.append(f"line {reader.line_num}: invalid columns")
                continue
            step, status, evidence, finding = (row[k].strip() for k in HEADER)
            if step not in ROUTES + STAGES or (step in seen and step != "refine"):
                errors.append(f"line {reader.line_num}: unknown or duplicate step {step}")
                continue
            if "stop" in seen:
                errors.append("stop must be the last row")
            seen.add(step)
            if status in ("pending", "blocked", ""):
                errors.append(f"{step}: {status or 'pending'} {finding}")
                continue
            allowed = {"tested", "excluded", "failed"} if step in ROUTES else {"pass"}
            if step == "combine":
                allowed = {"tested", "excluded", "incompatible"}
            elif step == "refine":
                allowed = {"gain", "flat", "exhausted"}
            elif step == "stop":
                allowed = {"plateau", "exhausted"}
            if status not in allowed:
                errors.append(f"{step}: expected {'/'.join(sorted(allowed))}")
                continue
            if not evidence or not finding:
                errors.append(f"{step}: supply evidence and finding")
                continue
            proof = (path.parent / evidence).resolve()
            if (path.parent.resolve() not in proof.parents or proof == path.resolve()
                    or not proof.is_file() or not proof.stat().st_size):
                errors.append(f"{step}: need a nonempty evidence file in this workspace")
                continue
            if step in ROUTES and status == "tested":
                measured.add(step)
            if status == "excluded":
                excluded.add(step)
            if step == "refine":
                rounds.append((status, proof))
            if step == "confirm":
                check_trials(proof)
            if step == "stop":
                if status == "plateau":
                    tail = rounds[-2:]
                    if [s for s, _ in tail] != ["flat", "flat"] or len({p for _, p in tail}) != 2:
                        errors.append("stop: need two consecutive flat rounds with distinct evidence")
                elif not rounds or rounds[-1][0] != "exhausted":
                    errors.append("stop: document the exhausted search space in refine")
    errors.extend(f"{s}: missing" for s in ROUTES + STAGES if s not in seen)
    if not measured:
        errors.append("no measured route")
    if len(measured) >= 2 and "combine" in excluded:
        errors.append("combine: test interactions or document incompatible routes")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    args = parser.parse_args()
    try:
        errors = audit(args.ledger)
    except (OSError, ValueError, csv.Error, RuntimeError) as exc:
        errors = [str(exc)]
    if errors:
        print("INCOMPLETE", *errors, sep="\n", file=sys.stderr)
        return 1
    print("Coverage recorded. Review findings, quality and effective settings before recommending.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
