import csv

from skyrights.config import load_config

EXPECTED_PARTS = {"250", "254", "259", "260", "382", "399"}


def test_sections_csv_has_expected_parts_and_size():
    cfg = load_config()
    rows = list(csv.DictReader(open(cfg["paths"]["sections_csv"], encoding="utf-8")))
    assert {r["part"] for r in rows} == EXPECTED_PARTS
    assert len(rows) == 148
    assert all(r["text"].strip() for r in rows)


def test_gold_questions_reference_existing_sections():
    cfg = load_config()
    secs = {r["section"] for r in csv.DictReader(open(cfg["paths"]["sections_csv"], encoding="utf-8"))}
    gold = list(csv.DictReader(open(cfg["paths"]["gold_questions"], encoding="utf-8")))
    assert len(gold) >= 30
    for g in gold:
        if g["type"] == "in_scope":
            assert g["gold_sections"] in secs
