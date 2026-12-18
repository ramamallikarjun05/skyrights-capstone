# Data

| File | What it is |
|---|---|
| `processed/airline_rules.csv` | 148 sections from 14 CFR Parts 250, 254, 259, 260, 382, 399 (columns: part, section, heading, text). Included in the repo. |
| `eval/gold_questions.csv` | 36 hand-written test questions: id, question, type (`in_scope`/`out_of_scope`), gold section, key fact expected in the answer. |
| `raw/ECFR-title14.xml` | Not committed (~15 MB). Download from https://www.govinfo.gov/bulkdata/ECFR/title-14 to rebuild the CSV with `python run.py ingest`. |

Source: US Government Publishing Office / eCFR. US federal government work (17 U.S.C. § 105), public domain. No personal data.
