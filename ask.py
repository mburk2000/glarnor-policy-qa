"""Interactive CLI: python ask.py   (type 'exit' to quit, 'reset' to clear the conversation)"""
import argparse

from policyqa import Assistant, Config


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--prompt", default="v2", choices=["v1", "v2"])
    p.add_argument("--mode", default="rag", choices=["rag", "full"])
    p.add_argument("--no-rewrite", action="store_true")
    p.add_argument("--strip-html-comments", action="store_true")
    p.add_argument("--debug", action="store_true", help="show search query and retrieved excerpts")
    a = p.parse_args()

    bot = Assistant(Config(prompt=a.prompt, mode=a.mode, rewrite_query=not a.no_rewrite,
                           strip_html_comments=a.strip_html_comments))
    history: list[dict] = []
    print("Glarnor policy assistant. Ask a question ('exit' to quit, 'reset' to start over).")
    while True:
        q = input("\n> ").strip()
        if q.lower() in ("exit", "quit"):
            break
        if q.lower() == "reset":
            history = []
            continue
        if not q:
            continue
        r = bot.ask(q, history)
        print(f"\n{r.answer}\n\n[{r.status}] sources: {', '.join(r.citations) or '-'}")
        if a.debug:
            print(f"search: {r.search_query}\nretrieved: {r.retrieved}\n"
                  f"tokens in/out: {r.input_tokens}/{r.output_tokens}  latency: {r.latency_s}s")
        history += [{"role": "user", "content": q}, {"role": "assistant", "content": r.answer}]


if __name__ == "__main__":
    main()
