"""Compare two matched inference runs using only Python's standard library."""

import argparse
import csv
import math
import statistics
import sys
from collections import Counter
from pathlib import Path

HEADER = (
    "config workload case_id trial input_tokens reused_tokens output_tokens "
    "prefill_ms decode_ms ttft_ms total_ms status"
).split()
STATUSES = {"ok", "error", "oom", "timeout", "invalid"}
ARMS = ("baseline", "candidate")


def number(row, name, *, integer=False, optional=False, minimum=0):
    raw = row[name]
    if optional and not raw:
        return None
    value = int(raw) if integer else float(raw)
    if not math.isfinite(value) or value < minimum or (not integer and value <= 0):
        raise ValueError(f"invalid {name} {raw!r}")
    return value


def parse(row):
    if None in row or None in row.values():
        raise ValueError("unexpected number of fields")
    row = {k: v.strip() for k, v in row.items()}
    if row["config"] not in ARMS or row["status"] not in STATUSES:
        raise ValueError("invalid config or status")
    if not row["workload"] or not row["case_id"]:
        raise ValueError("missing workload or case_id")
    key = (row["case_id"], number(row, "trial", integer=True, minimum=1))
    if row["status"] == "ok":
        n = number(row, "input_tokens", integer=True)
        reused = number(row, "reused_tokens", integer=True, optional=True)
        if reused is not None and reused > n:
            raise ValueError("reused_tokens exceeds input_tokens")
        count = number(row, "output_tokens", integer=True, minimum=1)
        prefill = number(row, "prefill_ms", optional=True)
        if prefill is not None and (reused is None or n == reused):
            raise ValueError("prefill_ms needs a known positive fresh token count")
        row.update(
            inputs=(n, reused),
            count=count,
            decode=count * 1000 / number(row, "decode_ms"),
            prefill=(n - reused) * 1000 / prefill if prefill else None,
            ttft=number(row, "ttft_ms", optional=True),
            total=number(row, "total_ms", optional=True),
        )
    return row["workload"], row["config"], key, row


def load(path):
    groups = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != HEADER:
            raise ValueError("use the exact header in templates/runs.csv")
        for data in reader:
            try:
                group, arm, key, row = parse(data)
                runs = groups.setdefault(group, {k: {} for k in ARMS})[arm]
                if key in runs:
                    raise ValueError(f"duplicate trial {key}")
                runs[key] = row
            except (ValueError, OverflowError) as exc:
                raise ValueError(f"line {reader.line_num} - {exc}") from exc
    if not groups:
        raise ValueError("no trials")
    return groups


def compare(name, arms):
    left, right = (arms[k] for k in ARMS)
    print(f"\n{name}  (baseline {len(left)}, candidate {len(right)})")
    failures = [
        (arm, key, r["status"]) for arm, rows in arms.items()
        for key, r in rows.items() if r["status"] != "ok"
    ]
    if failures:
        print(f"  blocked - failed trials {failures}")
        return False
    if left.keys() != right.keys():
        print(f"  blocked - unmatched trials {sorted(left.keys() ^ right.keys())}")
        return False
    pairs = [(left[k], right[k]) for k in left]
    if any(a["inputs"] != b["inputs"] for a, b in pairs):
        print("  blocked - unmatched input or reuse counts")
        return False
    if any(a["inputs"][1] is None for a, _ in pairs):
        print("  caution - cache reuse unknown")
    if any(a["count"] != b["count"] for a, b in pairs):
        print("  caution - output lengths differ, review latency and quality")
    if min(Counter(case for case, _ in left).values()) < 3:
        print("  caution - fewer than three trials for at least one case")
    for field, unit in (("decode", "tok/s"), ("prefill", "tok/s"),
                        ("ttft", "ms"), ("total", "ms")):
        values = [[r[field] for r in arm.values()] for arm in (left, right)]
        if any(None in v for v in values):
            print(f"  {field:<8} skipped - missing measurements")
            continue
        a, b = map(statistics.median, values)
        speedup = a / b if unit == "ms" else b / a
        print(f"  {field:<8} {a:.1f} -> {b:.1f} {unit}  ({speedup:.2f}x)")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    try:
        groups = load(args.csv)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    results = [compare(name, group) for name, group in groups.items()]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
