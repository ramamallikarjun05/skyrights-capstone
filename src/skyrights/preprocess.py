"""Stage 2 - Preprocessing: load the sections CSV and clean the text for indexing and display."""
from __future__ import annotations

import csv
import re

_FR_CITE = re.compile(r"\[(?:Doc\. No\.|DOT-|\d+ FR)[^\]]*\]")  # trailing Federal Register amendment notes
_SPACES = re.compile(r"\s+")


def clean_text(text: str) -> str:
    """Remove Federal Register amendment notes such as ``[Doc. No. ..., 89 FR 32832, ...]`` and tidy spaces."""
    text = _FR_CITE.sub(" ", text)
    return _SPACES.sub(" ", text).strip()


def clean_heading(heading: str) -> str:
    """'§ 260.6   Refunding fare ...' -> 'Refunding fare ...' (the section number is stored separately)."""
    return _SPACES.sub(" ", re.sub(r"^§+\s*[\d.\-a-z§ ]+?\s{2,}", "", heading)).strip()


def load_sections(csv_path: str) -> list[dict]:
    """Read the CSV and return cleaned section records, skipping '[Reserved]' placeholders."""
    out = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            heading = clean_heading(row["heading"])
            if "[Reserved]" in heading:
                continue
            body = clean_text(row["text"])
            if body.startswith(row["heading"].strip()):
                body = body[len(row["heading"].strip()):].strip()
            out.append(
                {
                    "part": row["part"],
                    "section": row["section"],
                    "heading": heading,
                    "text": body,
                }
            )
    return out
