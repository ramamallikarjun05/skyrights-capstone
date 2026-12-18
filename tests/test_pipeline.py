from skyrights.chunking import chunk_section
from skyrights.config import load_config
from skyrights.generator import should_refuse, split_sentences
from skyrights.pipeline import SkyRightsPipeline
from skyrights.preprocess import clean_heading, clean_text
from skyrights.retriever import stem, tokenize


def test_clean_text_removes_federal_register_notes():
    assert "FR" not in clean_text("Refunds are due. [Doc. No. DOT-OST-2022-0089, 89 FR 32832, Apr. 26, 2024]")


def test_clean_heading_drops_section_number():
    assert clean_heading("§ 260.6   Refunding fare for flights") == "Refunding fare for flights"


def test_tokenizer_stems_and_drops_stopwords():
    assert stem("refunds") == stem("refunded") == "refund"
    assert "the" not in tokenize("the refund")


def test_chunks_stay_inside_one_section_and_overlap():
    sec = {"part": "260", "section": "§ 260.6", "heading": "H", "text": " ".join(f"w{i}" for i in range(500))}
    chunks = chunk_section(sec, 180, 40, 25)
    assert len(chunks) >= 3
    assert all(c["section"] == "§ 260.6" for c in chunks)
    assert chunks[0]["text"].split()[-40:] == chunks[1]["text"].split()[:40]


def test_split_sentences_skips_fragments():
    assert split_sentences("Yes. The carrier must refund the fare promptly; it may not keep a fee.")


def test_refusal_gate_rules():
    cfg = load_config()["generation"]
    assert should_refuse([], cfg)
    weak = [{"score": 1.0, "coverage": 0.9, "unseen_terms": 0}]
    far = [{"score": 20.0, "coverage": 0.9, "unseen_terms": 5}]
    good = [{"score": 20.0, "coverage": 0.6, "unseen_terms": 0}]
    assert should_refuse(weak, cfg) and should_refuse(far, cfg) and not should_refuse(good, cfg)


def test_end_to_end_refund_question_cites_refund_section():
    res = SkyRightsPipeline().ask("Can the airline keep a processing fee when it refunds my ticket?")
    assert not res["refused"]
    assert "§ 260.10" in res["citations"]


def test_out_of_scope_question_is_refused():
    res = SkyRightsPipeline().ask("Do I need a Schengen visa to travel from India to France?")
    assert res["refused"] and res["citations"] == []
