"""Stage 6 - Initial system evaluation on the gold question set (data/eval/gold_questions.csv)."""
from __future__ import annotations

import csv
import json
import re
import statistics
from pathlib import Path

from .pipeline import SkyRightsPipeline
from .retriever import tokenize


def load_gold(path: str) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["gold_sections"] = [s for s in r["gold_sections"].split("|") if s]
        r["key_facts"] = [s for s in r["key_facts"].split("|") if s]
    return rows


def faithfulness(answer: str, hits: list[dict], threshold: float = 0.8) -> float:
    """Share of answer sentences whose content words are (>= threshold) covered by the retrieved text.

    NOTE: the extractive baseline quotes retrieved text, so this is ~1.0 by construction. The metric becomes
    informative for the LLM backend planned for the final submission.
    """
    support = set()
    for h in hits:
        support |= set(tokenize(h["text"]))
    body = re.sub(r"\[§+ [\d.]+[a-z]?\]", " ", answer)
    sents = [s for s in re.split(r"(?<=[.;])\s+", body) if len(s.split()) >= 5]
    if not sents:
        return 1.0
    ok = 0
    for s in sents:
        toks = tokenize(s)
        if toks and sum(t in support for t in toks) / len(toks) >= threshold:
            ok += 1
    return ok / len(sents)


def evaluate(pipe: SkyRightsPipeline, gold: list[dict]) -> dict:
    k_max = pipe.cfg["retrieval"]["top_k"]
    rows, lat = [], []
    for g in gold:
        res = pipe.ask(g["question"])
        lat.append(res["latency_s"])
        ranked_secs = []
        for h in res["hits"]:
            if h["section"] not in ranked_secs:
                ranked_secs.append(h["section"])
        row = {"id": g["id"], "type": g["type"], "question": g["question"], "refused": res["refused"],
               "citations": res["citations"], "answer": res["answer"], "gold_sections": g["gold_sections"]}
        if g["type"] == "in_scope":
            gold_set = set(g["gold_sections"])
            first = next((i + 1 for i, s in enumerate(ranked_secs) if s in gold_set), None)
            row.update(
                hit_at_1=bool(first and first <= 1), hit_at_3=bool(first and first <= 3),
                hit_at_5=bool(first and first <= k_max), rr=(1 / first) if first else 0.0,
                citation_correct=bool(gold_set & set(res["citations"])),
                key_facts_found=all(f.lower() in res["answer"].lower() for f in g["key_facts"]) if g["key_facts"] else None,
                faithfulness=faithfulness(res["answer"], res["hits"]),
            )
        rows.append(row)

    ins = [r for r in rows if r["type"] == "in_scope"]
    oos = [r for r in rows if r["type"] == "out_of_scope"]
    mean = lambda xs: round(sum(xs) / len(xs), 3) if xs else None
    kf = [r["key_facts_found"] for r in ins if r["key_facts_found"] is not None]
    metrics = {
        "n_questions": len(rows), "n_in_scope": len(ins), "n_out_of_scope": len(oos),
        "recall_at_1": mean([r["hit_at_1"] for r in ins]),
        "recall_at_3": mean([r["hit_at_3"] for r in ins]),
        f"recall_at_{k_max}": mean([r["hit_at_5"] for r in ins]),
        "mrr": mean([r["rr"] for r in ins]),
        "citation_accuracy": mean([r["citation_correct"] for r in ins]),
        "key_fact_accuracy": mean(kf),
        "faithfulness_sentence_support": mean([r["faithfulness"] for r in ins]),
        "false_refusal_rate": mean([r["refused"] for r in ins]),
        "correct_refusal_rate": mean([r["refused"] for r in oos]),
        "median_latency_s": round(statistics.median(lat), 4),
        "backend": pipe.cfg["generation"]["backend"],
    }
    return {"metrics": metrics, "rows": rows}


def save_report(report: dict, outputs_dir: str) -> tuple[Path, Path]:
    out = Path(outputs_dir)
    out.mkdir(parents=True, exist_ok=True)
    jp, cp = out / "eval_metrics.json", out / "eval_details.csv"
    jp.write_text(json.dumps(report["metrics"], indent=2), encoding="utf-8")
    with open(cp, "w", newline="", encoding="utf-8") as f:
        cols = ["id", "type", "question", "refused", "citations", "gold_sections", "hit_at_1", "hit_at_5",
                "citation_correct", "key_facts_found", "faithfulness", "answer"]
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in report["rows"]:
            w.writerow({**r, "citations": "|".join(r["citations"]), "gold_sections": "|".join(r["gold_sections"])})
    return jp, cp
