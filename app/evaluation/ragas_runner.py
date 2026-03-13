"""RAGAS v0.2 evaluation pipeline for research runs."""
from __future__ import annotations

import re

from app.agents.base import get_llm
from app.core.logging import get_logger

logger = get_logger(__name__)


async def run_ragas_evaluation(
    research_run_id: str,
    report: dict,
    subquestions: list[dict],
) -> dict:
    """Build a RAGAS EvaluationDataset and compute metrics.

    Each subquestion becomes one SingleTurnSample:
      - user_input: subquestion text
      - response: relevant section of the final report
      - retrieved_contexts: evidence items for that subquestion
    """
    from ragas import EvaluationDataset, SingleTurnSample, evaluate
    from ragas.llms import LangchainLLMWrapper
    from ragas.metrics import (
        AnswerRelevancy,
        AspectCritic,
        FactualCorrectness,
        Faithfulness,
    )

    evaluator_llm = LangchainLLMWrapper(get_llm(temperature=0))

    samples = []
    for sq in subquestions:
        evidence_texts = [
            item["content"] for item in sq.get("evidence_items", [])[:5]
        ]
        if not evidence_texts:
            continue

        response_text = _extract_section_for_subquestion(
            report.get("body_markdown", ""), sq["text"]
        )
        if not response_text:
            response_text = report.get("body_markdown", "")[:2000]

        sample = SingleTurnSample(
            user_input=sq["text"],
            response=response_text,
            retrieved_contexts=evidence_texts,
        )
        samples.append(sample)

    if not samples:
        return {"error": "No samples to evaluate", "sample_count": 0}

    dataset = EvaluationDataset(samples=samples)

    metrics = [
        Faithfulness(llm=evaluator_llm),
        AnswerRelevancy(llm=evaluator_llm),
        FactualCorrectness(llm=evaluator_llm),
        AspectCritic(
            name="evidence_grounding",
            definition="Does the response only make claims supported by the retrieved contexts?",
            llm=evaluator_llm,
        ),
    ]

    result = evaluate(dataset=dataset, metrics=metrics)

    scores = result.to_pandas().to_dict(orient="records")
    aggregated = {
        "faithfulness": _safe_mean(scores, "faithfulness"),
        "answer_relevancy": _safe_mean(scores, "answer_relevancy"),
        "factual_correctness": _safe_mean(scores, "factual_correctness"),
        "evidence_grounding": _safe_mean(scores, "evidence_grounding"),
        "sample_count": len(samples),
        "per_sample": scores,
    }

    logger.info(
        "RAGAS evaluation: faithfulness=%.2f relevancy=%.2f correctness=%.2f grounding=%.2f",
        aggregated["faithfulness"],
        aggregated["answer_relevancy"],
        aggregated["factual_correctness"],
        aggregated["evidence_grounding"],
    )

    return aggregated


def _extract_section_for_subquestion(body_markdown: str, subquestion: str) -> str:
    """Try to find the section of the report most relevant to a subquestion."""
    # Use keywords from the subquestion to find relevant sections
    keywords = [
        w.lower()
        for w in re.findall(r"\b\w{4,}\b", subquestion)
        if w.lower() not in {"what", "which", "where", "when", "does", "that", "this", "from", "with", "have", "been"}
    ]

    sections = re.split(r"\n#{1,3}\s+", body_markdown)
    best_section = ""
    best_score = 0

    for section in sections:
        section_lower = section.lower()
        score = sum(1 for kw in keywords if kw in section_lower)
        if score > best_score:
            best_score = score
            best_section = section

    return best_section[:3000] if best_section else ""


def _safe_mean(scores: list[dict], key: str) -> float:
    """Compute mean of a key across score dicts, ignoring missing values."""
    values = [s[key] for s in scores if key in s and s[key] is not None]
    return sum(values) / len(values) if values else 0.0
