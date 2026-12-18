"""End-to-end baseline pipeline: sections CSV -> chunks -> BM25 index -> retrieve -> generate."""
from __future__ import annotations

import time
from pathlib import Path

from .chunking import build_chunks
from .config import load_config
from .generator import generate
from .preprocess import load_sections
from .retriever import Retriever


class SkyRightsPipeline:
    def __init__(self, cfg: dict | None = None):
        self.cfg = cfg or load_config()
        csv_path = self.cfg["paths"]["sections_csv"]
        if not Path(csv_path).exists():
            raise FileNotFoundError(
                f"{csv_path} not found. Run `python -m skyrights.cli ingest` (needs data/raw/ECFR-title14.xml) "
                "or restore data/processed/airline_rules.csv from the repository."
            )
        self.sections = load_sections(csv_path)
        self.chunks = build_chunks(self.sections, self.cfg)
        self.retriever = Retriever(self.chunks, self.cfg["retrieval"]["heading_boost"])

    def ask(self, question: str) -> dict:
        t0 = time.perf_counter()
        hits = self.retriever.search(question, self.cfg["retrieval"]["top_k"])
        result = generate(question, hits, self.cfg["generation"])
        result.update({"question": question, "hits": hits, "latency_s": round(time.perf_counter() - t0, 4)})
        return result
