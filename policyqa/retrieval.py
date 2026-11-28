"""BM25 keyword retrieval in pure Python (no extra dependencies).

Deliberately simple for v1: it gives you a baseline to beat. Known weakness,
which the German questions will expose: BM25 only matches words, so a German
question will not match English policy text unless the query is rewritten first
(see Assistant.rewrite_query).
"""
from __future__ import annotations

import math
import re
from collections import Counter

from .chunking import Chunk

TOKEN = re.compile(r"[a-z0-9äöüéèà]+(?:[.\-][a-z0-9]+)*")
STOPWORDS = set("""
a an and are as at be by can could do does for from has have how i if in is it its
me my of on or our should so that the their them there these this to was we what
when where which who why will with would you your am any all about after before
""".split())


def stem(t: str) -> str:
    """Very light suffix stripping (patch_005): 'passwords' -> 'password', 'changed' -> 'chang', 'changes' -> 'chang'.
    Measured: lifts 'all sources' recall 64% -> 67% and fixes the 2019-guideline history question."""
    for suf in ("ing", "ed", "es", "s"):
        if len(t) > len(suf) + 3 and t.endswith(suf) and not t.endswith("ss"):
            return t[: -len(suf)]
    return t


def tokenize(text: str) -> list[str]:
    return [stem(t) for t in TOKEN.findall(text.lower()) if t not in STOPWORDS]


class BM25Index:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75):
        self.chunks = chunks
        self.k1, self.b = k1, b
        self.docs = [tokenize(c.render()) for c in chunks]
        self.tf = [Counter(d) for d in self.docs]
        self.avgdl = sum(len(d) for d in self.docs) / max(len(self.docs), 1)
        df = Counter(t for d in self.docs for t in set(d))
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def search(self, query: str, k: int = 6, max_per_doc: int | None = None) -> list[tuple[Chunk, float]]:
        """Top-k sections. max_per_doc caps how many sections one document may take (patch_005):
        without it, the third-party document with the prompt injection took 7 of 10 slots."""
        q = tokenize(query)
        scores = []
        for i, tf in enumerate(self.tf):
            dl = len(self.docs[i])
            s = 0.0
            for t in q:
                if t in tf:
                    f = tf[t]
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * dl / self.avgdl))
            scores.append((s, i))
        scores.sort(reverse=True)
        out, per_doc = [], {}
        for s, i in scores:
            if s <= 0 or len(out) == k:
                break
            doc = self.chunks[i].doc
            if max_per_doc and per_doc.get(doc, 0) >= max_per_doc:
                continue
            per_doc[doc] = per_doc.get(doc, 0) + 1
            out.append((self.chunks[i], s))
        return out
