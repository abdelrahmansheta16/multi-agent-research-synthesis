"""Synthesizer agent: draft a structured research report from evidence."""
from __future__ import annotations

import json
import re

from app.agents.base import get_llm
from app.core.logging import get_logger

logger = get_logger(__name__)

SYNTHESIZER_SYSTEM_PROMPT = """You are a research synthesis expert. Using the provided evidence,
write a structured research report section by section.

Requirements:
1. Every factual claim MUST be backed by evidence from the provided chunks
2. Use inline citation format: [^1], [^2], etc. with a References section at the end
3. Acknowledge uncertainty when evidence is sparse or conflicting
4. Structure output as requested in the report_structure
5. Do NOT invent or extrapolate beyond the evidence

Evidence coverage by subquestion will be provided. Focus more on well-evidenced subquestions."""


async def run_synthesizer(
    original_query: str,
    subquestions: list[dict],
    report_structure: dict,
    previous_feedback: str | None = None,
    iteration: int = 1,
) -> dict:
    """Draft a structured report with citations.

    Returns: {draft_markdown: str, citations: list[dict]}
    """
    llm = get_llm(temperature=0.2)

    evidence_context = _build_evidence_context(subquestions)

    revision_instruction = ""
    if previous_feedback and iteration > 1:
        revision_instruction = (
            f"\n\nPrevious draft was rejected. Reviewer feedback:\n{previous_feedback}"
            "\n\nRevise accordingly, addressing the gaps and issues identified."
        )

    user_message = f"""Research query: {original_query}

Report structure: {json.dumps(report_structure, indent=2)}

Evidence (grouped by subquestion):
{evidence_context}
{revision_instruction}

Write the full report in markdown format with proper citations."""

    messages = [
        {"role": "system", "content": SYNTHESIZER_SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]

    response = await llm.ainvoke(messages)
    draft = response.content
    citations = _extract_citations_from_draft(draft, subquestions)

    logger.info(
        "Synthesizer: iteration=%d draft_length=%d citations=%d",
        iteration,
        len(draft),
        len(citations),
    )

    return {"draft_markdown": draft, "citations": citations}


def _build_evidence_context(subquestions: list[dict]) -> str:
    """Build a formatted evidence context string grouped by subquestion."""
    parts = []
    citation_index = 1

    for sq in subquestions:
        items = sq.get("evidence_items", [])
        if not items:
            parts.append(f"\n### Subquestion: {sq['text']}\nNo evidence retrieved.\n")
            continue

        chunk_texts = []
        for item in items[:8]:  # Limit to top 8 per subquestion
            chunk_texts.append(
                f"[^{citation_index}] (score: {item.get('relevance_score', item.get('similarity', 0)):.2f}) "
                f"Source: {item.get('metadata', {}).get('source_file', 'unknown')}\n"
                f"{item['content'][:300]}"
            )
            citation_index += 1

        parts.append(
            f"\n### Subquestion: {sq['text']}\n"
            + "\n\n".join(chunk_texts)
        )

    return "\n".join(parts)


def _extract_citations_from_draft(
    draft: str, subquestions: list[dict]
) -> list[dict]:
    """Extract citation references from the draft and map to source chunks."""
    citations = []
    citation_refs = re.findall(r"\[\^(\d+)\]", draft)

    # Build a flat list of all evidence items in citation order
    all_items = []
    for sq in subquestions:
        for item in sq.get("evidence_items", [])[:8]:
            all_items.append(item)

    for ref in citation_refs:
        idx = int(ref) - 1
        if 0 <= idx < len(all_items):
            item = all_items[idx]
            citation = {
                "ref": f"[^{ref}]",
                "chunk_id": item.get("id"),
                "source_file": item.get("metadata", {}).get("source_file", "unknown"),
                "page_number": item.get("metadata", {}).get("page_number"),
                "section": item.get("metadata", {}).get("heading", ""),
            }
            if citation not in citations:
                citations.append(citation)

    return citations
