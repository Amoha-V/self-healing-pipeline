"""tests/test_monitoring.py"""
import pytest
from agents.monitoring_agent import MonitoringAgent


@pytest.fixture
def agent():
    return MonitoringAgent()


def test_clean_data_passes(agent):
    result = agent.run("data/raw/sales_v1.csv")
    assert result["status"] == "ok"
    assert result["row_count"] == 10


def test_type_mismatch_fails(agent):
    result = agent.run("data/broken/sales_v2_type.csv")
    assert result["status"] == "failed"
    assert "error_message" in result


def test_missing_column_fails(agent):
    result = agent.run("data/broken/sales_v3_missing.csv")
    assert result["status"] == "failed"
    assert "Missing required columns" in result["error_message"]


def test_null_values_fail(agent):
    result = agent.run("data/broken/sales_v4_nulls.csv")
    assert result["status"] == "failed"
    assert "null" in result["error_message"].lower()


def test_result_always_has_timestamp(agent):
    result = agent.run("data/raw/sales_v1.csv")
    assert "timestamp" in result


def test_nonexistent_file_fails(agent):
    result = agent.run("data/broken/does_not_exist.csv")
    assert result["status"] == "failed"
