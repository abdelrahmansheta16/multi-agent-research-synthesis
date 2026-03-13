"""Formatter agent: normalize citations and produce multi-format output."""
from __future__ import annotations

import re
from datetime import datetime, timezone

from app.agents.base import get_llm
from app.core.logging import get_logger

logger = get_logger(__name__)

FORMATTER_SYSTEM_PROMPT = """You are a technical report formatter. Transform the draft research report into a polished final report.

Requirements:
1. Normalize all citations to a consistent [Source N] format
2. Generate an executive summary (3-5 bullet points) at the very top
3. Ensure section headings are clear and parallel
4. Add a properly formatted References section at the end
5. Fix any markdown formatting issues

Return the full polished report in markdown."""


async def run_formatter(
    draft_markdown: str,
    draft_citations: list[dict],
    report_structure: dict,
    original_query: str,
) -> dict:
    """Polish the draft and produce multi-format output."""
    llm = get_llm(temperature=0.1)

    messages = [
        {"role": "system", "content": FORMATTER_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": f"Report title: {report_structure.get('title', original_query)}\n\n"
            f"Draft to polish:\n{draft_markdown}",
        },
    ]

    response = await llm.ainvoke(messages)
    finalized_markdown = response.content

    html_output = _markdown_to_html(finalized_markdown)
    json_output = _parse_report_to_json(finalized_markdown, draft_citations)
    executive_summary = _extract_executive_summary(finalized_markdown)
    sections = _extract_sections(finalized_markdown)

    result = {
        "title": report_structure.get("title", original_query),
        "executive_summary": executive_summary,
        "body_markdown": finalized_markdown,
        "body_html": html_output,
        "body_json": json_output,
        "citations": _normalize_citations(draft_citations),
        "sections": sections,
        "word_count": len(finalized_markdown.split()),
    }

    logger.info(
        "Formatter: %d words, %d sections, %d citations",
        result["word_count"],
        len(sections),
        len(result["citations"]),
    )

    return result


def _markdown_to_html(md: str) -> str:
    """Convert markdown to HTML."""
    try:
        import markdown as md_lib

        return md_lib.markdown(md, extensions=["tables", "toc", "fenced_code"])
    except ImportError:
        # Fallback: wrap in pre tags
        return f"<pre>{md}</pre>"


def _parse_report_to_json(md: str, citations: list[dict]) -> dict:
    """Structured JSON representation of the report."""
    return {
        "sections": _extract_sections(md),
        "citations": citations,
        "metadata": {
            "word_count": len(md.split()),
            "generated_at": datetime.now(timezone.utc).isoformat(),
        },
    }


def _extract_executive_summary(md: str) -> str:
    """Extract the executive summary section from the markdown."""
    patterns = [
        r"(?:##?\s*Executive Summary\s*\n)(.*?)(?=\n##?\s|\Z)",
        r"(?:##?\s*Summary\s*\n)(.*?)(?=\n##?\s|\Z)",
    ]
    for pattern in patterns:
        match = re.search(pattern, md, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1).strip()

    # Fallback: first paragraph
    paragraphs = md.split("\n\n")
    for p in paragraphs:
        stripped = p.strip()
        if stripped and not stripped.startswith("#"):
            return stripped[:500]

    return "No executive summary available."


def _extract_sections(md: str) -> list[dict]:
    """Extract section headings and their content from markdown."""
    sections = []
    current_heading = ""
    current_content_lines = []

    for line in md.split("\n"):
        heading_match = re.match(r"^(#{1,3})\s+(.+)$", line)
        if heading_match:
            if current_heading or current_content_lines:
                sections.append({
                    "heading": current_heading,
                    "content": "\n".join(current_content_lines).strip(),
                })
            current_heading = heading_match.group(2).strip()
            current_content_lines = []
        else:
            current_content_lines.append(line)

    if current_heading or current_content_lines:
        sections.append({
            "heading": current_heading,
            "content": "\n".join(current_content_lines).strip(),
        })

    return sections


def _normalize_citations(citations: list[dict]) -> list[dict]:
    """Deduplicate and normalize citation entries."""
    seen = set()
    normalized = []
    for cite in citations:
        key = cite.get("chunk_id", "")
        if key and key in seen:
            continue
        seen.add(key)
        normalized.append(cite)
    return normalized
