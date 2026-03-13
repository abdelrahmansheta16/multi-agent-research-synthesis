"""Tests for agent utilities."""
import pytest

from app.agents.base import extract_json


class TestExtractJson:
    def test_json_in_code_fence(self):
        text = '```json\n{"key": "value"}\n```'
        result = extract_json(text, {"fallback": True})
        assert result == {"key": "value"}

    def test_raw_json(self):
        text = 'Here is the result: {"key": "value"} end.'
        result = extract_json(text, {"fallback": True})
        assert result == {"key": "value"}

    def test_fallback_on_bad_json(self):
        text = "No JSON here at all."
        fallback = {"fallback": True}
        result = extract_json(text, fallback)
        assert result == fallback

    def test_nested_json(self):
        text = '{"outer": {"inner": [1, 2, 3]}}'
        result = extract_json(text, {})
        assert result["outer"]["inner"] == [1, 2, 3]
