"""Offline retrieval fixture for text chat completions. Never sends a request."""
import argparse
import json
import random
import sys
from pathlib import Path


def fixture(rows, seed):
    rng = random.Random(seed)
    targets = (0, rows // 2, rows - 1)
    values = rng.sample(range(10000000, 100000000), rows)
    records = [f"R{i:06d}={value}" for i, value in enumerate(values)]
    keys = ", ".join(f"R{i:06d}" for i in targets)
    records.append(f"Return only the values for {keys} in order, separated by spaces.")
    return "\n".join(records), " ".join(str(values[i]) for i in targets)


def check(response, expected, minimum, capacity, reserve):
    usage = response["usage"]
    count = usage["prompt_tokens"]
    output = usage["completion_tokens"]
    if any(type(n) is not int or n <= 0 for n in (count, output)):
        raise ValueError("invalid token counts")
    choice = response["choices"][0]
    return {
        "prompt_tokens": count,
        "completion_tokens": output,
        "input_in_range": minimum <= count <= capacity - reserve,
        "output_in_range": output <= reserve and count + output <= capacity,
        "finished": choice["finish_reason"] == "stop",
        "retrieved": choice["message"]["content"].strip() == expected,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--response", type=Path, help="check saved non-streaming JSON")
    parser.add_argument("--minimum", type=int, default=65000)
    parser.add_argument("--capacity", type=int, default=65536)
    parser.add_argument("--reserve", type=int, default=512)
    args = parser.parse_args()
    if not 3 <= args.rows <= 1000000:
        parser.error("rows must be in [3, 1000000]")
    if args.reserve <= 0 or not 0 < args.minimum <= args.capacity - args.reserve:
        parser.error("check minimum, capacity and reserve")
    prompt, expected = fixture(args.rows, args.seed)
    if args.response is None:
        print(json.dumps({"messages": [{"role": "user", "content": prompt}],
                          "max_tokens": args.reserve, "stream": False}))
        return 0
    try:
        result = check(json.loads(args.response.read_text(encoding="utf-8-sig")),
                       expected, args.minimum, args.capacity, args.reserve)
    except (OSError, ValueError, KeyError, IndexError, AttributeError, TypeError):
        parser.error("unreadable response or missing chat completion fields")
    print(json.dumps(result))
    return 0 if all(result.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
