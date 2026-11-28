"""Compare two result files question by question. No API calls.

  python evals/compare.py results/<before>.jsonl results/<after>.jsonl

Only questions present in both files are compared (so a partial re-run can be compared with a full run).
Tip: compare against a *-regraded.jsonl file so both sides use the same graders.
"""
import json
import sys
from pathlib import Path


def load(path):
    rows = {}
    for r in map(json.loads, Path(path).read_text(encoding="utf-8").splitlines()):
        rows[(r["id"], r["lang"])] = r  # last repetition wins
    return rows


def failed(r):
    return [k for k, v in r.get("checks", {}).items() if not v]


before, after = load(sys.argv[1]), load(sys.argv[2])
keys = sorted(set(before) & set(after))
groups = {"fixed": [], "regressed": [], "still failing": [], "still passing": []}
for k in keys:
    b, a = before[k]["pass"], after[k]["pass"]
    g = "fixed" if (not b and a) else "regressed" if (b and not a) else "still passing" if a else "still failing"
    groups[g].append(k)

nb, na = sum(before[k]["pass"] for k in keys), sum(after[k]["pass"] for k in keys)
print(f"{len(keys)} answers compared: {nb} -> {na} passing ({nb / len(keys):.0%} -> {na / len(keys):.0%})\n")
for g in ("fixed", "regressed", "still failing"):
    print(f"## {g}: {len(groups[g])}")
    for k in groups[g]:
        extra = f"  now failing: {failed(after[k])}" if g != "fixed" else ""
        print(f"  {k[0]} [{k[1]}] {after[k]['category']}{extra}")
    print()

def avg(rows, f):
    vals = [rows[k].get(f) for k in keys if rows[k].get(f) is not None]
    return sum(vals) / len(vals) if vals else 0

print(f"Avg output tokens: {avg(before, 'output_tokens'):.0f} -> {avg(after, 'output_tokens'):.0f}   "
      f"avg latency: {avg(before, 'latency_s'):.1f}s -> {avg(after, 'latency_s'):.1f}s")
