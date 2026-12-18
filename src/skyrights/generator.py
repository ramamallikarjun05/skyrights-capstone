"""Stage 5 - Response generation.

Two interchangeable backends:
* ``extractive`` (default, offline, deterministic): picks the most relevant sentences from the retrieved
  chunks and quotes them with section citations. It cannot invent text, so it is safe by construction.
* ``ollama`` (optional): sends the numbered sources to a local LLM using the prompt in ``prompts.py``.
Both share one refusal gate so out-of-scope questions get the same "I will not guess" answer.
"""
from __future__ import annotations

import re

from .prompts import REFUSAL_MESSAGE, build_prompt
from .retriever import tokenize

_SENT_SPLIT = re.compile(r"(?<=[.;:])\s+(?=[A-Z(§])")
_MAX_SENT_WORDS = 70


def should_refuse(hits: list[dict], gen_cfg: dict) -> bool:
    """Refuse when retrieval evidence is weak.

    Three signals: (1) top BM25 score too low, (2) the top chunk covers too little of the question's
    IDF-weighted meaning, (3) the question contains several words that appear nowhere in the regulations
    (e.g. 'visa', 'Schengen'), which means it is about something this corpus does not cover.
    """
    if not hits:
        return True
    top = hits[0]
    return (
        top["score"] < gen_cfg["min_score"]
        or top["coverage"] < gen_cfg["min_coverage"]
        or top["unseen_terms"] > gen_cfg["max_unseen_terms"]
    )


def split_sentences(text: str) -> list[str]:
    out = []
    for s in _SENT_SPLIT.split(text):
        words = s.split()
        if len(words) < 5 or s.lstrip().startswith("§"):  # fragments and section-heading lines are not rules
            continue
        out.append(" ".join(words[:_MAX_SENT_WORDS]) + (" ..." if len(words) > _MAX_SENT_WORDS else ""))
    return out


def extractive_answer(question: str, hits: list[dict], max_sentences: int) -> str:
    qset = set(tokenize(question))
    scored = []
    for rank, h in enumerate(hits):
        for sent in split_sentences(h["text"]):
            overlap = len(qset & set(tokenize(sent)))
            if overlap:
                scored.append((overlap - 0.3 * rank, rank, sent, h["section"]))
    scored.sort(key=lambda x: (-x[0], x[1]))
    picked: list[tuple[str, str]] = []
    for _, _, sent, sec in scored:
        toks = set(tokenize(sent))
        if any(len(toks & set(tokenize(p))) / max(len(toks | set(tokenize(p))), 1) > 0.6 for p, _ in picked):
            continue  # near-duplicate of a sentence already chosen (chunks overlap)
        picked.append((sent, sec))
        if len(picked) == max_sentences:
            break
    if not picked:
        return REFUSAL_MESSAGE
    return " ".join(f"{s} [{sec}]" for s, sec in picked)


def ollama_answer(question: str, hits: list[dict], gen_cfg: dict) -> str:
    import requests  # optional dependency, imported lazily

    system, user = build_prompt(question, hits)
    o = gen_cfg["ollama"]
    r = requests.post(
        o["url"],
        json={"model": o["model"], "system": system, "prompt": user, "stream": False, "options": {"temperature": 0}},
        timeout=o["timeout_s"],
    )
    r.raise_for_status()
    return r.json()["response"].strip()


def generate(question: str, hits: list[dict], gen_cfg: dict) -> dict:
    """Return {'answer', 'refused', 'citations'}; citations are the section numbers named in the answer."""
    if should_refuse(hits, gen_cfg):
        return {"answer": REFUSAL_MESSAGE, "refused": True, "citations": []}
    if gen_cfg["backend"] == "ollama":
        answer = ollama_answer(question, hits, gen_cfg)
    else:
        answer = extractive_answer(question, hits, gen_cfg["max_sentences"])
    refused = answer == REFUSAL_MESSAGE
    citations = [] if refused else sorted(set(re.findall(r"\[(§+ [\d.]+[a-z]?)\]", answer)))
    return {"answer": answer, "refused": refused, "citations": citations}
