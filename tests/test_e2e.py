"""
tests/test_e2e.py
-----------------
End-to-end integration test. Runs the full orchestrator against each broken
data file using mocked LLM calls (so no API key required in CI).
"""

import pytest
import json
from unittest.mock import patch, MagicMock
from pathlib import Path


# ── Fixtures ─────────────────────────────────────────────────────────────────

ROOT_CAUSE_RESPONSE = json.dumps({
    "category": "type_mismatch",
    "confidence": 0.92,
    "affected_column": "age",
    "summary": "The age column contains strings instead of integers.",
    "suggested_fix_type": "Cast column to integer",
})

REPAIR_RESPONSE = '''import pandas as pd

def repair_dataframe(df):
    # Fix type mismatch: cast age to int
    try:
        df["age"] = df["age"].str.replace('"', '').astype(int)
    except Exception:
        df["age"] = pd.to_numeric(df["age"], errors="coerce").fillna(0).astype(int)
    return df

if __name__ == "__main__":
    df = pd.read_csv("data/broken/sales_v2_type.csv")
    df = repair_dataframe(df)
    df.to_csv("data/fixed/sales_v2_type_repaired.csv", index=False)
    print("✅ Fix applied. Saved to data/fixed/sales_v2_type_repaired.csv")
'''


@pytest.fixture
def mock_claude():
    """Mock all Claude API calls to avoid needing a real API key in tests."""
    with patch("anthropic.Anthropic") as mock_cls:
        mock_client = MagicMock()
        mock_cls.return_value = mock_client

        def side_effect(*args, **kwargs):
            messages = kwargs.get("messages", [])
            prompt = messages[0]["content"] if messages else ""
            if "Classify this failure" in prompt:
                text = ROOT_CAUSE_RESPONSE
            else:
                text = REPAIR_RESPONSE
            return MagicMock(content=[MagicMock(text=text)])

        mock_client.messages.create.side_effect = side_effect
        yield mock_client


# ── Tests ────────────────────────────────────────────────────────────────────

def test_e2e_type_mismatch(mock_claude, tmp_path, monkeypatch):
    """Full pipeline run on type-mismatch scenario."""
    import os
    monkeypatch.setenv("DRY_RUN", "true")
    monkeypatch.setenv("GITHUB_TOKEN", "fake-token")
    monkeypatch.setenv("GITHUB_REPO", "user/repo")

    # Need data/fixed dir to exist
    (Path("data/fixed")).mkdir(parents=True, exist_ok=True)

    from orchestrator import run_pipeline
    state = run_pipeline("data/broken/sales_v2_type.csv")

    assert state["monitoring_result"]["status"] == "failed"
    assert state["root_cause"]["category"] == "type_mismatch"
    assert state["schema_report"]["status"] == "issues_found"
    assert state["repair_result"]["fix_script"] is not None
    # Validator may pass or fail depending on whether fix runs correctly
    assert state["validation_result"] is not None


def test_e2e_clean_data_short_circuits(mock_claude):
    """Clean data should stop at monitoring with status ok — no agents run after."""
    from orchestrator import run_pipeline
    state = run_pipeline("data/raw/sales_v1.csv")

    assert state["monitoring_result"]["status"] == "ok"
    # These should never be populated if monitoring passes
    assert state["root_cause"] is None
    assert state["schema_report"] is None
    assert state["repair_result"] is None


def test_e2e_missing_column(mock_claude, monkeypatch):
    monkeypatch.setenv("DRY_RUN", "true")
    monkeypatch.setenv("GITHUB_TOKEN", "fake-token")
    monkeypatch.setenv("GITHUB_REPO", "user/repo")

    Path("data/fixed").mkdir(parents=True, exist_ok=True)

    from orchestrator import run_pipeline
    state = run_pipeline("data/broken/sales_v3_missing.csv")

    assert state["monitoring_result"]["status"] == "failed"
    issues = state["schema_report"]["issues"]
    types = [i["issue_type"] for i in issues]
    assert "missing_column" in types
