"""Compare cold starts and follow-ups when prefix reuse IS the intervention."""
import csv
import math
import sys
from collections import defaultdict
from statistics import median


def summarize(rows):
    groups = defaultdict(dict)
    for r in rows:
        arm = r["arm"]
        trial, turn, size, reused = (int(r[k]) for k in ("trial", "turn", "input", "reused"))
        ttft, total = float(r["ttft_ms"]), float(r["total_ms"])
        if (arm not in ("baseline", "candidate") or trial < 1 or turn < 0
                or not 0 <= reused < size or not 0 < ttft <= total
                or not math.isfinite(total) or r["status"] != "ok"):
            raise ValueError("invalid timing, counts or failed request")
        if turn == 0 and reused:
            raise ValueError("first request already cached")
        key = (trial, turn)
        if key in groups[arm]:
            raise ValueError("duplicate turn")
        groups[arm][key] = (size, reused, ttft, total)
    a, b = groups["baseline"], groups["candidate"]
    if not a or a.keys() != b.keys() or any(a[k][0] != b[k][0] for k in a):
        raise ValueError("unmatched inputs")
    trials = sorted({t for t, _ in a})
    turns = sorted({i for _, i in a})
    if (len(trials) < 3 or len(turns) < 2 or turns != list(range(len(turns)))
            or len(a) != len(trials) * len(turns)):
        raise ValueError("need three or more complete paired sequences")
    report = {}
    for arm, data in groups.items():
        report[arm] = dict(
            first_ms=median(data[t, 0][2] for t in trials),
            follow_ms=median(v[2] for (_, i), v in data.items() if i),
            reused=median(v[1] for (_, i), v in data.items() if i),
            sequence_ms=median(sum(data[t, i][3] for i in turns) for t in trials))
    return report


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8-sig", newline="") as f:
        for name, result in summarize(csv.DictReader(f)).items():
            print(name, result)
