"""Prompt design. Used by the optional LLM backend; the extractive baseline shares the same refusal message."""

REFUSAL_MESSAGE = (
    "I could not find this in the US DOT airline passenger-rights regulations I have "
    "(14 CFR Parts 250, 254, 259, 260, 382 and 399), so I will not guess. "
    "Please contact the airline or the DOT Office of Aviation Consumer Protection."
)

SYSTEM_PROMPT = """You are SkyRights, an assistant for airline support agents and passengers.
Answer ONLY from the numbered SOURCES below, which are extracts of US DOT regulations (14 CFR).
Rules:
1. Every factual sentence must end with a citation like [§ 260.6] naming the source section it comes from.
2. If the SOURCES do not contain the answer, reply exactly: "{refusal}"
3. Never invent numbers, deadlines or amounts. Copy them exactly from the SOURCES.
4. Keep the answer under 120 words. This is general information, not legal advice."""

USER_TEMPLATE = """SOURCES:
{sources}

QUESTION: {question}

ANSWER:"""


def build_prompt(question: str, hits: list[dict]) -> tuple[str, str]:
    sources = "\n\n".join(f"[{i + 1}] {h['section']} {h['heading']}\n{h['text']}" for i, h in enumerate(hits))
    return SYSTEM_PROMPT.format(refusal=REFUSAL_MESSAGE), USER_TEMPLATE.format(sources=sources, question=question)
