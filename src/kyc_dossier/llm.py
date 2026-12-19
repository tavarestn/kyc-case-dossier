"""Optional: ask an LLM to write a short narrative summary of a dossier.

The model only summarises facts already in the dossier. It is explicitly told
not to recommend a decision, so the analyst stays accountable. Requires the
`anthropic` package and an ANTHROPIC_API_KEY environment variable.
"""
from __future__ import annotations

import os

SYSTEM_PROMPT = (
    "You are assisting a KYC analyst. Summarise the case dossier you receive in at most 120 words, "
    "in neutral, factual language. Mention the red flags and the evidence for each. "
    "Do not invent facts, do not speculate about intent and do not recommend approving, "
    "rejecting or offboarding the customer: that decision belongs to the analyst."
)


def summarise(dossier_markdown: str, model: str = "claude-sonnet-4-5") -> str:
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise RuntimeError("Set ANTHROPIC_API_KEY to enable LLM summaries.")
    import anthropic  # imported lazily so the core pipeline has no LLM dependency

    client = anthropic.Anthropic()
    msg = client.messages.create(
        model=model,
        max_tokens=400,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": dossier_markdown}],
    )
    return msg.content[0].text
