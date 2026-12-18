"""Stage 4 - Retrieval: BM25 keyword retrieval over section-aware chunks (baseline).

Planned for the final submission: embeddings + FAISS hybrid search and a cross-encoder re-ranker.
"""
from __future__ import annotations

import math
import re

from rank_bm25 import BM25Okapi

STOPWORDS = set(
    """a an and are as at be been by can do does for from has have how i if in is it its may me my of on or
    our shall should so that the their them then there these they this to under up us was we what when which
    who will with would you your any must not no am get got""".split()
)
_TOKEN = re.compile(r"[a-z0-9$%]+")


def stem(tok: str) -> str:
    """Very small suffix stripper so 'refunds', 'refunded' and 'refunding' all match 'refund'."""
    for suf in ("ations", "ation", "ings", "ing", "edly", "ed", "es", "s"):
        if tok.endswith(suf) and len(tok) - len(suf) >= 4:
            return tok[: -len(suf)]
    return tok


def tokenize(text: str) -> list[str]:
    return [stem(t) for t in _TOKEN.findall(text.lower()) if t not in STOPWORDS]


class Retriever:
    def __init__(self, chunks: list[dict], heading_boost: int = 2):
        self.chunks = chunks
        docs = [tokenize((c["heading"] + " ") * heading_boost + c["text"]) for c in chunks]
        self.doc_sets = [set(d) for d in docs]
        self.bm25 = BM25Okapi(docs)
        self.df: dict[str, int] = {}
        for ds in self.doc_sets:
            for t in ds:
                self.df[t] = self.df.get(t, 0) + 1

    def _idf(self, term: str) -> float:
        return math.log((len(self.doc_sets) + 1) / (self.df.get(term, 0) + 0.5))

    def search(self, query: str, top_k: int = 5) -> list[dict]:
        q = tokenize(query)
        if not q:
            return []
        scores = self.bm25.get_scores(q)
        order = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:top_k]
        qset = set(q)
        total_idf = sum(self._idf(t) for t in qset)
        unseen = sum(1 for t in qset if t not in self.df)  # query words that appear nowhere in the corpus
        return [
            {
                **self.chunks[i],
                "score": float(scores[i]),
                "matched_terms": len(qset & self.doc_sets[i]),
                # share of the question's (IDF-weighted) meaning that this chunk covers
                "coverage": sum(self._idf(t) for t in qset if t in self.doc_sets[i]) / total_idf,
                "unseen_terms": unseen,
            }
            for i in order
        ]
