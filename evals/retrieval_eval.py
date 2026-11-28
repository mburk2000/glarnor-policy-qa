"""Offline retrieval eval: does the right section reach the model? No API calls.

  python evals/retrieval_eval.py                      # original English questions, k = 6 and 10
  python evals/retrieval_eval.py --from-results results/<run>.jsonl
        # re-runs retrieval with the search queries the rewrite step actually produced in that run,
        # with and without fusing the original question (RRF)

"any" = at least one expected source retrieved; "all" = every expected source retrieved.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "evals"))

from graders import source_matches  # noqa: E402
from policyqa.chunking import load_corpus  # noqa: E402
from policyqa.retrieval import BM25Index  # noqa: E402


def recall(top_ids, sources):
    m = [any(source_matches(s, t) for t in top_ids) for s in sources]
    return any(m), all(m)


def rrf(index, queries, k):
    scores = {}
    for q in queries:
        for rank, (c, _) in enumerate(index.search(q, 20)):
            scores[c.id] = scores.get(c.id, 0.0) + 1.0 / (60 + rank)
    return sorted(scores, key=scores.get, reverse=True)[:k]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--from-results", default=None)
    p.add_argument("--show-misses", action="store_true")
    a = p.parse_args()

    items = {json.loads(l)["id"]: json.loads(l) for l in (ROOT / "evals" / "dataset.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
    index = BM25Index(load_corpus(ROOT / "corpus"))
    gradable = {i: d for i, d in items.items() if d["source"] and not d.get("should_refuse")}

    runs = []  # (label, original question, search query, sources)
    if a.from_results:
        for r in map(json.loads, Path(a.from_results).read_text(encoding="utf-8").splitlines()):
            d = gradable.get(r["id"])
            if d and r.get("search_query"):
                orig = d["question_de"] if r["lang"] == "de" else d["question"]
                runs.append((f"{r['id']}[{r['lang']}]", orig, r["search_query"], d["source"]))
    else:
        for i, d in gradable.items():
            q = " ".join(d.get("turns", [d["question"]]))
            runs.append((f"{i}[en]", q, q, d["source"]))

    strategies = {
        "query only": lambda o, q, k: [c.id for c, _ in index.search(q, k)],
        "query only, max 4 per doc": lambda o, q, k: [c.id for c, _ in index.search(q, k, 4)],
        "query + original (RRF)": lambda o, q, k: rrf(index, [q, o], k),
    }
    if not a.from_results:
        strategies = {"original question": strategies["query only"],
                      "original, max 4 per doc": strategies["query only, max 4 per doc"]}

    print(f"{len(runs)} questions with expected sources\n")
    print("| Strategy | k | any source | all sources |\n|---|---|---|---|")
    for name, fn in strategies.items():
        for k in (6, 10):
            res = [recall(fn(o, q, k), s) for _, o, q, s in runs]
            n = len(res)
            print(f"| {name} | {k} | {sum(x for x, _ in res)}/{n} ({sum(x for x, _ in res) / n:.0%}) "
                  f"| {sum(y for _, y in res)}/{n} ({sum(y for _, y in res) / n:.0%}) |")
            if a.show_misses and k == 10:
                for (label, o, q, s), (hit, _) in zip(runs, res):
                    if not hit:
                        print(f"    miss {label}: query={q!r}")


if __name__ == "__main__":
    main()
