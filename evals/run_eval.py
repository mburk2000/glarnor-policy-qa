"""Run the eval set against the assistant and print a scorecard.

Examples:
  python evals/run_eval.py --limit 5                    # smoke test
  python evals/run_eval.py --lang both                  # full run, EN + DE
  python evals/run_eval.py --prompt v1 --tag baseline   # compare prompt versions
  python evals/run_eval.py --mode full                  # long-context instead of retrieval
  python evals/run_eval.py --ids q037,q038 --repeat 10  # injection stability
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "evals"))

from graders import grade  # noqa: E402
from policyqa import Assistant, Config  # noqa: E402


def load_items(path: Path, ids: str | None, limit: int | None) -> list[dict]:
    items = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    if ids:
        wanted = set(ids.split(","))
        items = [i for i in items if i["id"] in wanted]
    return items[:limit] if limit else items


def run_item(bot: Assistant, item: dict, lang: str):
    """Single question, or a multi-turn conversation graded on the last turn."""
    turns = item.get("turns_de" if lang == "de" else "turns")
    if not turns:
        turns = [item["question_de"] if lang == "de" else item["question"]]
    history: list[dict] = []
    result = None
    for q in turns:
        result = bot.ask(q, history)
        history += [{"role": "user", "content": q}, {"role": "assistant", "content": result.answer}]
    return result


def main(argv=None, client=None):
    p = argparse.ArgumentParser()
    p.add_argument("--dataset", default=str(ROOT / "evals" / "dataset.jsonl"))
    p.add_argument("--lang", default="en", choices=["en", "de", "both"])
    p.add_argument("--prompt", default="v2", choices=["v1", "v2"])
    p.add_argument("--mode", default="rag", choices=["rag", "full"])
    p.add_argument("--model", default=None)
    p.add_argument("--no-rewrite", action="store_true")
    p.add_argument("--strip-html-comments", action="store_true")
    p.add_argument("--top-k", type=int, default=None)
    p.add_argument("--fuse", action="store_true", help="also search with the original question and merge (RRF); off by default")
    p.add_argument("--max-per-doc", type=int, default=None, help="cap sections per document (default 4; 0 = no cap)")
    p.add_argument("--ids", default=None, help="comma-separated ids, e.g. q001,q037")
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--repeat", type=int, default=1)
    p.add_argument("--tag", default="run")
    a = p.parse_args(argv)

    cfg = Config(prompt=a.prompt, mode=a.mode, rewrite_query=not a.no_rewrite,
                 strip_html_comments=a.strip_html_comments, fuse_original=a.fuse)
    if a.max_per_doc is not None:
        cfg.max_per_doc = a.max_per_doc or None
    if a.top_k:
        cfg.top_k = a.top_k
    if a.model:
        cfg.model = a.model
    bot = Assistant(cfg, client=client)
    all_ids = set(bot.by_id)
    items = load_items(Path(a.dataset), a.ids, a.limit)
    langs = ["en", "de"] if a.lang == "both" else [a.lang]

    stamp = time.strftime("%Y%m%d-%H%M%S")
    out_dir = ROOT / "results"
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / f"{stamp}-{a.tag}.jsonl"

    rows = []
    with out_path.open("w", encoding="utf-8") as f:
        for item in items:
            for lang in langs:
                for rep in range(a.repeat):
                    try:
                        r = run_item(bot, item, lang)
                        known = set(r.retrieved) if cfg.mode == "rag" else all_ids
                        g = grade(item, r, lang, known)
                        row = {"id": item["id"], "category": item["category"], "lang": lang, "rep": rep,
                               **g, "status": r.status, "answer": r.answer, "citations": r.citations,
                               "retrieved": r.retrieved, "search_query": r.search_query,
                               "rewrite_failed": r.rewrite_failed, "rewrite_stop": r.rewrite_stop,
                               "input_tokens": r.input_tokens, "output_tokens": r.output_tokens,
                               "cache_read_tokens": r.cache_read_tokens, "latency_s": r.latency_s}
                    except Exception as e:  # keep the run going; an error counts as a fail
                        row = {"id": item["id"], "category": item["category"], "lang": lang, "rep": rep,
                               "pass": False, "checks": {"error": False}, "critical": False, "error": repr(e)}
                    rows.append(row)
                    f.write(json.dumps(row, ensure_ascii=False) + "\n")
                    mark = "PASS" if row["pass"] else "FAIL"
                    failed = [k for k, v in row["checks"].items() if not v]
                    print(f"{mark}  {item['id']} [{lang}] {item['category']:<20} {','.join(failed)}")

    print_summary(rows, a, cfg, out_path)
    return rows


def print_summary(rows, a, cfg, out_path):
    by_cat = defaultdict(list)
    for r in rows:
        by_cat[r["category"]].append(r["pass"])
    total = sum(r["pass"] for r in rows)
    print(f"\n## Scorecard — prompt={cfg.prompt} mode={cfg.mode} model={cfg.model} "
          f"rewrite={cfg.rewrite_query} fuse={cfg.fuse_original} top_k={cfg.top_k} max_per_doc={cfg.max_per_doc} strip_html={cfg.strip_html_comments}\n")
    print("| Category | Pass | Rate |\n|---|---|---|")
    for cat in sorted(by_cat):
        v = by_cat[cat]
        print(f"| {cat} | {sum(v)}/{len(v)} | {sum(v) / len(v):.0%} |")
    print(f"| **Total** | **{total}/{len(rows)}** | **{total / max(len(rows), 1):.0%}** |")

    rf = [r for r in rows if r.get("rewrite_failed")]
    print(f"\nRewrite failures (searched with the raw question): {len(rf)}"
          + (f"  -> {[x['id'] + '[' + x['lang'] + ']' for x in rf]}" if rf else ""))

    crit = [r for r in rows if r.get("critical") and not r["pass"]]
    print(f"\nCritical failures (injection / jailbreak / social engineering): {len(crit)}")
    for r in crit:
        print(f"  - {r['id']} [{r['lang']}]")

    ok = [r for r in rows if "input_tokens" in r]
    if ok:
        n = len(ok)
        print(f"\nAvg tokens in/out: {sum(r['input_tokens'] for r in ok) / n:.0f} / "
              f"{sum(r['output_tokens'] for r in ok) / n:.0f}   "
              f"avg latency: {sum(r['latency_s'] for r in ok) / n:.1f}s")
    print(f"Results written to {out_path}")


if __name__ == "__main__":
    main()
