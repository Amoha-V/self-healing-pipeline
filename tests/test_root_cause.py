"""tests/test_root_cause.py"""
import pytest
from unittest.mock import patch, MagicMock
from agents.root_cause_agent import RootCauseAgent


@pytest.fixture
def agent():
    return RootCauseAgent()


MOCK_LLM_RESPONSE = """{
  "category": "type_mismatch",
  "confidence": 0.95,
  "affected_column": "age",
  "summary": "The age column contains string values where integers are expected.",
  "suggested_fix_type": "Cast column to integer using astype(int)"
}"""

MOCK_FAILURE_EVENT = {
    "status": "failed",
    "pipeline": "sales_etl",
    "file": "data/broken/sales_v2_type.csv",
    "error_message": "could not convert string to float: '\"28\"'",
    "traceback": "ValueError: could not convert string to float: '\"28\"'",
    "columns": ["customer_id", "customer_name", "age", "product", "quantity", "revenue", "sale_date"],
}


@patch("anthropic.Anthropic")
def test_classifies_type_mismatch(mock_anthropic_cls):
    mock_client = MagicMock()
    mock_anthropic_cls.return_value = mock_client
    mock_client.messages.create.return_value = MagicMock(
        content=[MagicMock(text=MOCK_LLM_RESPONSE)]
    )
    agent = RootCauseAgent()
    result = agent.run(MOCK_FAILURE_EVENT)
    assert result["category"] == "type_mismatch"
    assert result["confidence"] == 0.95
    assert result["affected_column"] == "age"


@patch("anthropic.Anthropic")
def test_handles_malformed_llm_response(mock_anthropic_cls):
    mock_client = MagicMock()
    mock_anthropic_cls.return_value = mock_client
    mock_client.messages.create.return_value = MagicMock(
        content=[MagicMock(text="This is not JSON at all.")]
    )
    agent = RootCauseAgent()
    result = agent.run(MOCK_FAILURE_EVENT)
    # Should fall back gracefully
    assert result["category"] == "unknown"
    assert result["confidence"] == 0.0


@patch("anthropic.Anthropic")
def test_result_has_required_keys(mock_anthropic_cls):
    mock_client = MagicMock()
    mock_anthropic_cls.return_value = mock_client
    mock_client.messages.create.return_value = MagicMock(
        content=[MagicMock(text=MOCK_LLM_RESPONSE)]
    )
    agent = RootCauseAgent()
    result = agent.run(MOCK_FAILURE_EVENT)
    for key in ["category", "confidence", "affected_column", "summary", "suggested_fix_type"]:
        assert key in result
