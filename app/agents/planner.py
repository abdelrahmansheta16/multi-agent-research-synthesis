"""Planner agent: decompose a research query into subquestions and report structure."""
from __future__ import annotations

from app.agents.base import extract_json, get_llm
from app.core.logging import get_logger

logger = get_logger(__name__)

PLANNER_SYSTEM_PROMPT = """You are a research planning expert. Given a research query, you:
1. Decompose it into {max_subquestions} focused, non-overlapping subquestions
2. Determine the report structure (sections, format)
3. Identify the type of research needed

Respond ONLY with valid JSON in this exact structure:
{{
    "report_structure": {{
        "title": "string",
        "format": "academic|executive|technical|comparative",
        "sections": ["Introduction", "...", "Conclusion"]
    }},
    "subquestions": [
        {{
            "id": "sq_1",
            "text": "specific subquestion",
            "order_index": 0,
            "rationale": "why this subquestion matters"
        }}
    ]
}}"""


async def run_planner(query: str, max_subquestions: int = 5) -> dict:
    """Decompose a research query into subquestions and plan report structure."""
    llm = get_llm(temperature=0.2)
    prompt = PLANNER_SYSTEM_PROMPT.format(max_subquestions=max_subquestions)
    messages = [
        {"role": "system", "content": prompt},
        {"role": "user", "content": f"Research query: {query}"},
    ]
    response = await llm.ainvoke(messages)

    fallback = {
        "report_structure": {
            "title": query,
            "format": "academic",
            "sections": ["Overview", "Findings", "Conclusion"],
        },
        "subquestions": [
            {"id": "sq_1", "text": query, "order_index": 0, "rationale": "primary query"}
        ],
    }
    result = extract_json(response.content, fallback)
    logger.info(
        "Planner produced %d subquestions for query: %s",
        len(result.get("subquestions", [])),
        query[:60],
    )
    return result
