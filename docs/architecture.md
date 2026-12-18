# SkyRights architecture (Baseline v1)

```
data/raw/ECFR-title14.xml ──ingest──▶ data/processed/airline_rules.csv   (one row per section)
                                              │ preprocess (strip Federal Register notes, drop [Reserved])
                                              ▼
                                   section-aware chunks (180 words, 40 overlap)
                                              │
                                              ▼
 question ──tokenize/stem──▶  BM25 index (heading repeated x2) ──top-5 chunks + signals
                                              │   score · coverage · unseen_terms
                                              ▼
                                       refusal gate ──weak evidence──▶ "I will not guess" message
                                              │ evidence ok
                                              ▼
                     extractive backend (default)   |   Ollama LLM backend (optional)
                                              ▼
                          answer with [§ section] citations
                                              ▼
                    evaluate.py → outputs/eval_metrics.json, eval_details.csv
```

## Design decisions
* **Chunks never cross a section.** Every chunk maps to one citable section, so citations are exact.
* **Heading boost.** Headings such as "Refunding fees for significantly delayed or lost bags" carry most of the meaning, so they are repeated in the indexed text.
* **Refusal gate uses three signals** — BM25 score, IDF-weighted coverage of the question by the top chunk, and the number of question words that never occur in the corpus. Words such as "visa" or "Schengen" are strong evidence that a question is out of scope.
* **Extractive baseline first.** It cannot invent facts, runs offline and is deterministic, so the evaluator can reproduce results without a GPU, a model download or an API key. The LLM backend reuses the same retrieval and refusal gate.
* **Config over constants.** All thresholds live in `config/config.yaml`.
* **Gold set integrity.** `scripts/make_gold.py` fails if an expected key fact does not appear in its gold section.

## Planned architecture (final submission)
BM25 + dense (FAISS) → reciprocal-rank fusion → cross-encoder re-ranker → refusal gate → local LLM with citation-only prompt → Streamlit UI; evaluation adds a keyword-only and a no-retrieval LLM baseline.
