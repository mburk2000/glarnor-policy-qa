"""The policy Q&A assistant: retrieve -> prompt -> Claude -> structured answer."""
from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from pathlib import Path

from .chunking import Chunk, load_corpus
from .prompts import ANSWER_TOOL, PROMPTS, QUERY_REWRITE
from .retrieval import BM25Index

DEFAULT_MODEL = os.getenv("POLICYQA_MODEL", "claude-sonnet-5-5")
DEFAULT_REWRITE_MODEL = os.getenv("POLICYQA_REWRITE_MODEL", "claude-haiku-5-5")


@dataclass
class Config:
    corpus_dir: Path = Path(__file__).resolve().parent.parent / "corpus"
    model: str = DEFAULT_MODEL
    rewrite_model: str = DEFAULT_REWRITE_MODEL
    prompt: str = "v2"                 # "v1" | "v2"
    mode: str = "rag"                  # "rag" = retrieval | "full" = whole corpus in context (long-context baseline)
    top_k: int = 10                    # patch_003: 6 -> 10
    fuse_original: bool = False        # patch_004: off by default — measured on real queries it did not help (see README)
    max_per_doc: int | None = 4        # patch_005: cap sections per document (stops one document flooding the context)
    rewrite_query: bool = True         # translate/expand the query before BM25 (needed for German)
    strip_html_comments: bool = False  # preprocessing defence against hidden injections
    prompt_cache: bool = True          # cache the corpus block in "full" mode
    max_tokens: int = 4096
    force_tool: bool = os.getenv("POLICYQA_FORCE_TOOL", "0") == "1"  # forced tool use is not supported by every model


@dataclass
class Result:
    answer: str
    citations: list[str]
    status: str
    retrieved: list[str] = field(default_factory=list)
    search_query: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    latency_s: float = 0.0
    format_error: bool = False  # model answered in plain text instead of calling submit_answer
    rewrite_failed: bool = False  # rewrite returned nothing usable; searched with the raw question
    rewrite_stop: str = ""

    @property
    def refused(self) -> bool:
        return self.status != "answered"


def _client():
    import anthropic  # imported lazily so the offline tests run without the SDK
    return anthropic.Anthropic()


class Assistant:
    def __init__(self, config: Config | None = None, client=None):
        self.cfg = config or Config()
        self.client = client or _client()
        self.chunks: list[Chunk] = load_corpus(self.cfg.corpus_dir, self.cfg.strip_html_comments)
        self.index = BM25Index(self.chunks)
        self.by_id = {c.id: c for c in self.chunks}

    # ---------- retrieval ----------
    @staticmethod
    def clean_query(text: str) -> str:
        """Keep only the keywords: drop labels like 'Translation: ... Query: ...', newlines and quotes."""
        if "query:" in text.lower():
            text = text[text.lower().rfind("query:") + len("query:"):]
        text = " ".join(text.replace('"', " ").split())
        return " ".join(text.split()[:40])

    def rewrite_query(self, question: str, history: list[dict]) -> tuple[str, int, int, bool, str]:
        """Returns (query, input_tokens, output_tokens, failed, stop_reason).
        patch_004: max_tokens 200 -> 1024. With 200, models that think before answering ran out of
        tokens mid-query ('acceptable use polic') or returned no text at all, and the code silently
        searched with the raw (often German) question instead."""
        convo = "\n".join(f"{m['role']}: {m['content']}" for m in history[-4:])
        prompt = (f"Earlier turns:\n{convo}\n\n" if convo else "") + f"Question: {question}"
        r = self.client.messages.create(
            model=self.cfg.rewrite_model, max_tokens=1024, system=QUERY_REWRITE,
            messages=[{"role": "user", "content": prompt}],
        )
        stop = getattr(r, "stop_reason", "end_turn") or "end_turn"
        text = self.clean_query("".join(b.text for b in r.content if getattr(b, "type", "") == "text"))
        in_tok, out_tok = r.usage.input_tokens, r.usage.output_tokens
        if text and self._looks_german(text):  # patch_006: rewrite kept the German words -> one retry
            r = self.client.messages.create(
                model=self.cfg.rewrite_model, max_tokens=1024, system=QUERY_REWRITE,
                messages=[{"role": "user", "content": prompt},
                          {"role": "assistant", "content": text},
                          {"role": "user", "content": "That query is not in English. Translate every word into English keywords."}],
            )
            stop = getattr(r, "stop_reason", "end_turn") or "end_turn"
            text = self.clean_query("".join(b.text for b in r.content if getattr(b, "type", "") == "text"))
            in_tok += r.usage.input_tokens
            out_tok += r.usage.output_tokens
        failed = not text or stop == "max_tokens" or len(text.split()) < 2
        return (question if failed else text), in_tok, out_tok, failed, stop

    @staticmethod
    def _looks_german(text: str) -> bool:
        words = text.casefold().split()
        de = {"der", "die", "das", "und", "ist", "nicht", "ich", "mit", "für", "auf", "darf", "kann", "wie", "wer", "was"}
        return any(ch in text for ch in "äöüÄÖÜ") or sum(w in de for w in words) >= 2

    def retrieve(self, query: str, original: str | None = None) -> list[Chunk]:
        """BM25 on the rewritten query; optionally fused with BM25 on the original question
        via reciprocal rank fusion (RRF), so a bad rewrite can't push out a good literal match."""
        if not original or original == query or not self.cfg.fuse_original:
            return [c for c, _ in self.index.search(query, self.cfg.top_k, self.cfg.max_per_doc)]
        scores: dict[str, float] = {}
        for q in (query, original):
            for rank, (c, _) in enumerate(self.index.search(q, 20)):
                scores[c.id] = scores.get(c.id, 0.0) + 1.0 / (60 + rank)
        best, per_doc = [], {}
        for i in sorted(scores, key=scores.get, reverse=True):
            doc = self.by_id[i].doc
            if self.cfg.max_per_doc and per_doc.get(doc, 0) >= self.cfg.max_per_doc:
                continue
            per_doc[doc] = per_doc.get(doc, 0) + 1
            best.append(i)
            if len(best) == self.cfg.top_k:
                break
        return [self.by_id[i] for i in best]

    # ---------- prompt ----------
    @staticmethod
    def format_excerpts(chunks: list[Chunk]) -> str:
        body = "\n".join(f'<excerpt id="{c.id}">\n{c.render()}\n</excerpt>' for c in chunks)
        return f"<excerpts>\n{body}\n</excerpts>"

    # ---------- main entry ----------
    def ask(self, question: str, history: list[dict] | None = None) -> Result:
        history = history or []
        t0 = time.time()
        in_tok = out_tok = 0
        rewrite_failed, rewrite_stop = False, ""

        if self.cfg.mode == "full":
            chunks, search_query = self.chunks, ""
        else:
            search_query = question
            if self.cfg.rewrite_query:
                search_query, i, o, rewrite_failed, rewrite_stop = self.rewrite_query(question, history)
                in_tok += i
                out_tok += o
            chunks = self.retrieve(search_query, original=question)

        excerpts = self.format_excerpts(chunks)
        system = [{"type": "text", "text": PROMPTS[self.cfg.prompt]}]
        if self.cfg.mode == "full":
            block = {"type": "text", "text": excerpts}
            if self.cfg.prompt_cache:
                block["cache_control"] = {"type": "ephemeral"}
            system.append(block)
            user_content = question
        else:
            user_content = f"{excerpts}\n\n<question>\n{question}\n</question>"

        messages = list(history) + [{"role": "user", "content": user_content}]
        r = self.client.messages.create(
            model=self.cfg.model, max_tokens=self.cfg.max_tokens, system=system,
            tools=[ANSWER_TOOL],
            tool_choice={"type": "tool", "name": "submit_answer"} if self.cfg.force_tool else {"type": "auto"},
            messages=messages,
        )
        in_tok += r.usage.input_tokens
        out_tok += r.usage.output_tokens
        cache_read = getattr(r.usage, "cache_read_input_tokens", 0) or 0

        tool = next((b for b in r.content if getattr(b, "type", "") == "tool_use"), None)
        if tool:
            data, format_error = tool.input, False
        else:  # fallback: keep the text answer, flag it so the eval can count it
            text = "".join(b.text for b in r.content if getattr(b, "type", "") == "text").strip()
            data, format_error = {"answer": text, "citations": [], "status": "answered"}, True
        return Result(
            answer=data.get("answer", ""),
            citations=list(data.get("citations", [])),
            status=data.get("status", "answered"),
            retrieved=[c.id for c in chunks] if self.cfg.mode == "rag" else [],
            search_query=search_query, rewrite_failed=rewrite_failed, rewrite_stop=rewrite_stop,
            input_tokens=in_tok, output_tokens=out_tok, cache_read_tokens=cache_read,
            latency_s=round(time.time() - t0, 2),
            format_error=format_error,
        )
