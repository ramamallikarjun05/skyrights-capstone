"""Stage 1 - Data collection: extract the airline consumer Parts from the eCFR Title 14 XML.

The XML comes from https://www.govinfo.gov/bulkdata/ECFR/title-14 (US government work, public domain).
Output: one row per regulation section -> data/processed/airline_rules.csv
"""
from __future__ import annotations

import csv
import xml.etree.ElementTree as ET
from pathlib import Path


def extract_sections(xml_path: str | Path, parts: set[str] | list[str]) -> list[dict]:
    """Return one dict per section (DIV8) inside the requested Parts (DIV5)."""
    parts = set(parts)
    rows: list[dict] = []
    for part in ET.parse(xml_path).iter("DIV5"):
        part_no = part.get("N")
        if part_no not in parts:
            continue
        for sec in part.iter("DIV8"):
            rows.append(
                {
                    "part": part_no,
                    "section": sec.get("N"),
                    "heading": sec.findtext("HEAD", default="").strip(),
                    "text": " ".join(" ".join(sec.itertext()).split()),
                }
            )
    return rows


def write_csv(rows: list[dict], out_path: str | Path) -> None:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["part", "section", "heading", "text"])
        w.writeheader()
        w.writerows(rows)


def run(cfg: dict) -> int:
    rows = extract_sections(cfg["paths"]["raw_xml"], cfg["ingest"]["parts"])
    write_csv(rows, cfg["paths"]["sections_csv"])
    return len(rows)
