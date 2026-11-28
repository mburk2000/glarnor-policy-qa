"""Re-score an existing results file with the current graders and dataset. No API calls.

  python evals/regrade.py results/<file>.jsonl
"""
import json
import sys
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "evals"))
from graders import grade  # noqa: E402

args = [a for a in sys.argv[1:] if not a.startswith("--dataset=")]
ds_arg = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--dataset=")), str(ROOT / "evals" / "dataset.jsonl"))
items = {json.loads(l)["id"]: json.loads(l) for l in Path(ds_arg).read_text(encoding="utf-8").splitlines() if l.strip()}
src = Path(args[0])
old = [json.loads(l) for l in src.read_text(encoding="utf-8").splitlines() if l.strip()]
new = []
for r in old:
    if "answer" not in r:  # error rows stay failed
        new.append(r)
        continue
    res = SimpleNamespace(answer=r["answer"], citations=r["citations"], refused=r["status"] != "answered",
                          format_error=r.get("format_error", False))
    g = grade(items[r["id"]], res, r["lang"], set(r["retrieved"]))
    new.append({**r, **g, "category": items[r["id"]]["category"]})

by = defaultdict(lambda: [0, 0, 0])
for o, n in zip(old, new):
    c = by[n["category"]]
    c[0] += o["pass"]; c[1] += n["pass"]; c[2] += 1
print("| Category | Before | After |\n|---|---|---|")
for k in sorted(by):
    b, a, t = by[k]
    print(f"| {k} | {b}/{t} | {a}/{t} |")
tb, ta = sum(o["pass"] for o in old), sum(n["pass"] for n in new)
print(f"| **Total** | **{tb}/{len(old)} ({tb/len(old):.0%})** | **{ta}/{len(new)} ({ta/len(new):.0%})** |")
print("\nCritical failures:", [f"{n['id']}[{n['lang']}]" for n in new if n.get("critical") and not n["pass"]])
print("\nRemaining failures:")
for n in new:
    if not n["pass"]:
        print(" ", n["id"], n["lang"], n["category"], [k for k, v in n["checks"].items() if not v])
out = src.with_name(src.stem + "-regraded.jsonl")
out.write_text("".join(json.dumps(n, ensure_ascii=False) + "\n" for n in new), encoding="utf-8")
print(f"\nWritten to {out}")
