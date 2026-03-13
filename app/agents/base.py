"""Shared agent utilities: LLM factory and JSON extraction."""
from __future__ import annotations

import json
import re

from langchain_core.language_models import BaseChatModel

from app.core.config import config
from app.core.logging import get_logger

logger = get_logger(__name__)


def get_llm(temperature: float = 0.1) -> BaseChatModel:
    """Return a configured LLM based on LLM_PROVIDER env var."""
    if config.llm_provider == "anthropic":
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(
            model=config.chat_model,
            api_key=config.anthropic_api_key,
            temperature=temperature,
        )

    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=config.chat_model,
        api_key=config.openai_api_key,
        temperature=temperature,
    )


def extract_json(text: str, fallback: dict) -> dict:
    """Extract JSON from an LLM response, handling markdown code fences."""
    # Try ```json ... ``` block first
    match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    # Try raw JSON
    try:
        start = text.find("{")
        end = text.rfind("}") + 1
        if start != -1 and end > start:
            return json.loads(text[start:end])
    except json.JSONDecodeError:
        pass

    logger.warning("JSON extraction failed, using fallback")
    return fallback
