"""Shared test fixtures."""
import pytest


@pytest.fixture
def sample_text():
    return (
        "Artificial intelligence is transforming healthcare delivery. "
        "Machine learning models can now detect diseases from medical imaging "
        "with accuracy comparable to trained radiologists. However, deployment "
        "challenges remain significant, including regulatory compliance, "
        "data privacy concerns, and the need for model interpretability."
    )


@pytest.fixture
def sample_subquestions():
    return [
        {
            "id": "sq_1",
            "text": "What are the main applications of AI in healthcare?",
            "order_index": 0,
            "search_queries": ["AI applications healthcare", "machine learning medical"],
            "evidence_items": [],
            "coverage_score": 0.0,
        },
        {
            "id": "sq_2",
            "text": "What are the deployment challenges?",
            "order_index": 1,
            "search_queries": ["AI deployment challenges healthcare"],
            "evidence_items": [],
            "coverage_score": 0.0,
        },
    ]
