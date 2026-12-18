# SkyRights — Baseline (Version 1)

A citation-grounded question-answering assistant for US airline passenger-rights regulations.
Capstone: upGrad *Bring Your Own Capstone*, Generative AI track — **Parupugalla Rama**.

> **Status: Version 1 (Baseline).** This submission establishes a working, modular, reproducible end-to-end
> system and its evaluation. The generative (LLM) layer, embeddings and re-ranking are planned for the final
> submission — see [Planned improvements](#planned-improvements-for-the-final-submission).

## 1. Project overview
Airline support agents and passengers must answer questions about refunds, cancellations, denied boarding,
tarmac delays, baggage and disability accessibility using long, cross-referenced US DOT regulations (14 CFR).
SkyRights retrieves the relevant regulation text and returns an answer that **always names the section it came
from**, or **refuses** when the regulations do not cover the question.

Pipeline: `XML → sections CSV → clean → section-aware chunks → BM25 index → retrieve → refusal gate → answer + citations → evaluation`

## 2. Business objective
Reduce time and risk in answering passenger-rights queries:
* fast answers that point to the exact legal section (verifiable by the agent);
* no invented rules, amounts or deadlines (an ungrounded chatbot is a legal and trust risk — in *Moffatt v. Air Canada* (2024) the airline was held liable for wrong chatbot information);
* clear refusal for questions outside the regulations.

**Success metrics** (from the proposal): primary = faithfulness (answers supported by retrieved text);
secondary = Recall@5, correct section citation, correct refusal of out-of-scope questions, response time.

## 3. Dataset source and licence
* **Electronic Code of Federal Regulations (eCFR), Title 14**, published by the US Government Publishing Office:
  <https://www.govinfo.gov/bulkdata/ECFR/title-14> (`ECFR-title14.xml`, ~15 MB, amended through 23 Nov 2026).
* **Parts used:** 250 (oversales / denied boarding), 254 (baggage liability), 259 (passenger protections),
  260 (refunds), 382 (disability), 399 (policy statements).
* **Licence / legal status:** US federal government work, not protected by copyright in the United States
  (17 U.S.C. § 105). eCFR is an editorial compilation, not the official legal edition; SkyRights gives general
  information, **not legal advice**.
* **PII:** none — the data is published regulation text.
* **Included in this repo:** `data/processed/airline_rules.csv` (148 sections extracted from the XML, ~52k words
  after cleaning; 145 usable sections because 3 `[Reserved]` placeholders are skipped). The 15 MB source XML is not
  committed; see [Rebuilding the dataset](#rebuilding-the-dataset-optional).

## 4. Repository structure
```
skyrights/
├── README.md                 this file
├── requirements.txt          dependencies (pinned core, optional extras commented)
├── pyproject.toml            package metadata + pytest settings
├── run.py                    run without installing:  python run.py <command>
├── config/config.yaml        every tunable setting (chunking, retrieval, refusal thresholds, backend)
├── data/
│   ├── raw/                  put ECFR-title14.xml here only if you want to rebuild the CSV
│   ├── processed/airline_rules.csv   sample/working dataset (included)
│   └── eval/gold_questions.csv       36 hand-written test questions (28 in scope, 8 out of scope)
├── src/skyrights/
│   ├── ingest.py             XML → sections CSV
│   ├── preprocess.py         cleaning
│   ├── chunking.py           section-aware chunking with overlap
│   ├── retriever.py          BM25 retrieval + coverage signals
│   ├── prompts.py            system / user prompts and refusal message
│   ├── generator.py          refusal gate + extractive backend + optional Ollama backend
│   ├── pipeline.py           end-to-end orchestration
│   ├── evaluate.py           metrics
│   └── cli.py                command line interface
├── scripts/make_gold.py      builds the gold set and checks facts exist in the cited sections
├── scripts/eda.py            exploratory data analysis (writes assets/eda_overview.png)
├── tests/                    pytest unit and end-to-end tests
├── docs/architecture.md      architecture and design decisions
├── assets/eda_overview.png   EDA figure
└── outputs/                  generated artifacts: eval_metrics.json, eval_details.csv, eda_summary.csv
```

## 5. Installation
Python 3.9+ is required. No GPU, no API key and no model download are needed for the baseline.
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate        macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## 6. Execution steps
Run from the repository root. No file edits are needed.
```bash
python run.py demo                                   # answers 5 example questions
python run.py ask "Can the airline keep a processing fee when it refunds my ticket?" --show-sources
python run.py evaluate                               # runs all 36 gold questions -> outputs/eval_*.{json,csv}
python run.py chat                                   # interactive prompt
python scripts/eda.py                                # data statistics and figure
python -m pytest -q                                  # 10 tests
```

### Rebuilding the dataset (optional)
```bash
# download ECFR-title14.xml from https://www.govinfo.gov/bulkdata/ECFR/title-14 into data/raw/
python run.py ingest                                 # rewrites data/processed/airline_rules.csv
```

### Optional local LLM backend
If [Ollama](https://ollama.com) is installed and running with `qwen2.5:7b-instruct` pulled, and `requests` is
installed: `python run.py --backend ollama ask "..."`. This path is provided to show the planned design; the
reported results below use the default offline `extractive` backend.

## 7. Current implementation status — baseline results
Evaluated on `data/eval/gold_questions.csv` (28 in-scope + 8 out-of-scope questions), extractive backend:

| Metric | Result |
|---|---|
| Retrieval Recall@1 / @3 / @5 | 60.7% / 92.9% / 92.9% |
| MRR | 0.744 |
| Correct section cited in answer | 78.6% |
| Key fact present in answer | 78.6% |
| Sentence-support ("faithfulness") | 100% — *by construction*, because the baseline only quotes retrieved text |
| Correct refusal of out-of-scope questions | 87.5% (7 of 8) |
| False refusal of in-scope questions | 0% |
| Median response time | ~2 ms |

Implemented: ingestion, cleaning, section-aware chunking, BM25 retrieval, refusal gate, extractive answers with
citations, optional LLM prompt/backend, evaluation, CLI, tests, EDA. Per-question results:
`outputs/eval_details.csv`.

## 8. Known limitations
* **Answers are quoted regulation sentences, not fluent explanations.** They can be long, start mid-paragraph, or include a neighbouring clause (e.g. the wheelchair-fee demo question cites § 250.6 and § 382.3 rather than the best section).
* **Keyword retrieval misses paraphrases.** Two in-scope questions had their gold section outside the top 5 (Q11 bumping priority, Q21 terminal assistance charges), and Recall@1 is only 60.7%.
* **Refusal thresholds were chosen after looking at these 36 questions**, so the 87.5% refusal rate is optimistic. The weather question (Q30) is not refused.
* **The "faithfulness" number is not informative for this baseline** (it quotes the sources). It becomes meaningful once an LLM generates the text.
* **Small test set** (36 questions); scores have wide uncertainty.
* **US regulations only**; not applicable to other countries. Not legal advice. eCFR is not the official legal edition.
* Regulations change; the data reflects eCFR as downloaded (amended through 23 Nov 2026).

## 9. Planned improvements for the final submission
1. Dense embeddings (BAAI/bge-small-en-v1.5) + FAISS, fused with BM25 (hybrid retrieval) and a cross-encoder re-ranker to fix paraphrase misses.
2. Local LLM generation (Qwen2.5-7B-Instruct via Ollama) with mandatory citations and the refusal prompt already in `prompts.py`; faithfulness then measured against the retrieved text.
3. Expand the gold set from 36 to 60 questions and tune thresholds on a separate dev split.
4. Baseline comparison table: keyword-only vs no-retrieval LLM vs hybrid RAG.
5. Streamlit interface showing the answer next to its source sections.
6. Error analysis and the technical report / executive presentation.
