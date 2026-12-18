"""Stage 3 - Knowledge preparation: section-aware chunking.

Chunks never cross a section boundary, so every chunk maps to exactly one citable section.
"""
from __future__ import annotations


def chunk_section(sec: dict, chunk_words: int, overlap_words: int, min_chunk_words: int) -> list[dict]:
    words = sec["text"].split()
    step = max(1, chunk_words - overlap_words)
    pieces: list[list[str]] = []
    for start in range(0, max(len(words), 1), step):
        piece = words[start : start + chunk_words]
        if pieces and len(piece) < min_chunk_words:  # merge tiny tail into previous chunk
            pieces[-1].extend(piece[overlap_words:] if len(piece) > overlap_words else [])
            break
        pieces.append(piece)
        if start + chunk_words >= len(words):
            break
    return [
        {
            "chunk_id": f"{sec['section']}#{i}",
            "part": sec["part"],
            "section": sec["section"],
            "heading": sec["heading"],
            "text": " ".join(p),
        }
        for i, p in enumerate(pieces)
    ]


def build_chunks(sections: list[dict], cfg: dict) -> list[dict]:
    c = cfg["chunking"]
    chunks: list[dict] = []
    for sec in sections:
        chunks.extend(chunk_section(sec, c["chunk_words"], c["overlap_words"], c["min_chunk_words"]))
    return chunks
