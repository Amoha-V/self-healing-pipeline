"""tests/test_schema.py"""
import pytest
from agents.schema_agent import SchemaAgent


@pytest.fixture
def agent():
    return SchemaAgent()


def test_clean_data_no_issues(agent):
    report = agent.run("data/raw/sales_v1.csv")
    assert report["status"] == "ok"
    assert report["issues"] == []


def test_detects_type_mismatch(agent):
    report = agent.run("data/broken/sales_v2_type.csv")
    assert report["status"] == "issues_found"
    types = [i["issue_type"] for i in report["issues"]]
    assert "type_mismatch" in types


def test_detects_missing_column(agent):
    report = agent.run("data/broken/sales_v3_missing.csv")
    assert report["status"] == "issues_found"
    types = [i["issue_type"] for i in report["issues"]]
    assert "missing_column" in types


def test_detects_null_values(agent):
    report = agent.run("data/broken/sales_v4_nulls.csv")
    assert report["status"] == "issues_found"
    types = [i["issue_type"] for i in report["issues"]]
    assert "null_values" in types


def test_report_includes_row_count(agent):
    report = agent.run("data/raw/sales_v1.csv")
    assert report["row_count"] == 10


def test_issue_has_required_fields(agent):
    report = agent.run("data/broken/sales_v2_type.csv")
    for issue in report["issues"]:
        assert "issue_type" in issue
        assert "column" in issue
        assert "detail" in issue


def test_unknown_schema_returns_error(agent):
    report = agent.run("data/raw/sales_v1.csv", schema_name="nonexistent_schema")
    assert report["status"] == "error"
