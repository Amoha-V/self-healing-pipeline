"""tests/test_repair.py"""
import pytest
import os
from pathlib import Path
from unittest.mock import patch, MagicMock
from agents.repair_agent import RepairAgent


MOCK_FIX_CODE = '''import pandas as pd

def repair_dataframe(df):
    # Fix type mismatch: 'age' column expected int64 but received object
    # Cast string representations of integers back to int
    try:
        df["age"] = df["age"].str.replace('"', '').astype(int)
    except Exception as e:
        print(f"Warning: Could not cast age to int: {e}")
    return df

if __name__ == "__main__":
    df = pd.read_csv("data/broken/sales_v2_type.csv")
    df = repair_dataframe(df)
    df.to_csv("data/fixed/sales_v2_type_repaired.csv", index=False)
    print("✅ Fix applied. Saved to data/fixed/sales_v2_type_repaired.csv")
'''

MOCK_SCHEMA_REPORT = {
    "status": "issues_found",
    "data_file": "data/broken/sales_v2_type.csv",
    "schema": "sales_schema",
    "issues": [
        {
            "issue_type": "type_mismatch",
            "column": "age",
            "expected_dtype": "int64",
            "actual_dtype": "object",
            "detail": "Column 'age' expected int64, got object",
        }
    ],
}

MOCK_ROOT_CAUSE = {
    "category": "type_mismatch",
    "confidence": 0.95,
    "affected_column": "age",
    "summary": "Age column is string, should be int",
    "suggested_fix_type": "astype(int)",
}


@patch("anthropic.Anthropic")
def test_generates_fix_script(mock_anthropic_cls, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "data" / "fixed").mkdir(parents=True)

    mock_client = MagicMock()
    mock_anthropic_cls.return_value = mock_client
    mock_client.messages.create.return_value = MagicMock(
        content=[MagicMock(text=MOCK_FIX_CODE)]
    )

    agent = RepairAgent()
    result = agent.run(MOCK_SCHEMA_REPORT, MOCK_ROOT_CAUSE, "data/broken/sales_v2_type.csv")

    assert "fix_script" in result
    assert "fix_code" in result
    assert Path(result["fix_script"]).exists()


@patch("anthropic.Anthropic")
def test_fix_script_contains_repair_function(mock_anthropic_cls, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "data" / "fixed").mkdir(parents=True)

    mock_client = MagicMock()
    mock_anthropic_cls.return_value = mock_client
    mock_client.messages.create.return_value = MagicMock(
        content=[MagicMock(text=MOCK_FIX_CODE)]
    )

    agent = RepairAgent()
    result = agent.run(MOCK_SCHEMA_REPORT, MOCK_ROOT_CAUSE, "data/broken/sales_v2_type.csv")

    with open(result["fix_script"]) as f:
        content = f.read()

    assert "repair_dataframe" in content
    assert "import pandas" in content


@patch("anthropic.Anthropic")
def test_strips_markdown_fences(mock_anthropic_cls, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "data" / "fixed").mkdir(parents=True)

    wrapped = f"```python\n{MOCK_FIX_CODE}\n```"
    mock_client = MagicMock()
    mock_anthropic_cls.return_value = mock_client
    mock_client.messages.create.return_value = MagicMock(
        content=[MagicMock(text=wrapped)]
    )

    agent = RepairAgent()
    result = agent.run(MOCK_SCHEMA_REPORT, MOCK_ROOT_CAUSE, "data/broken/sales_v2_type.csv")

    assert "```" not in result["fix_code"]
