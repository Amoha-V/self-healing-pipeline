"""
Monitoring Agent
----------------
Watches pipeline logs and emits a structured failure event.
In production this would tail Airflow task logs or read from a log sink.
Here we simulate it by running a transform against the data and catching errors.
"""

import pandas as pd
import yaml
import traceback
from pathlib import Path
from datetime import datetime
from typing import Optional


class MonitoringAgent:
    """
    Simulates an Airflow/pipeline monitor.
    Attempts to load and validate incoming data.
    On failure, returns a structured PipelineFailureEvent.
    """

    def __init__(self, config_path: str = "config/pipeline_config.yaml"):
        with open(config_path) as f:
            self.config = yaml.safe_load(f)

    def run(self, data_path: str) -> dict:
        """
        Attempt to load data and run basic type enforcement.
        Returns a failure event dict if something goes wrong, else a success dict.
        """
        print(f"[MonitoringAgent] Checking pipeline for: {data_path}")

        try:
            df = pd.read_csv(data_path)
            self._enforce_types(df)

            return {
                "status": "ok",
                "pipeline": self.config["pipeline_id"],
                "file": data_path,
                "timestamp": datetime.utcnow().isoformat(),
                "row_count": len(df),
                "columns": list(df.columns),
            }

        except Exception as e:
            tb = traceback.format_exc()
            print(f"[MonitoringAgent] ❌ Failure detected: {e}")

            return {
                "status": "failed",
                "pipeline": self.config["pipeline_id"],
                "file": data_path,
                "timestamp": datetime.utcnow().isoformat(),
                "error_message": str(e),
                "traceback": tb,
                "columns": self._safe_columns(data_path),
            }

    def _enforce_types(self, df: pd.DataFrame):
        """Quick type check — raises on obvious issues."""
        required_int_cols = ["customer_id", "age", "quantity"]
        for col in required_int_cols:
            if col in df.columns:
                # This will raise if values can't be coerced
                pd.to_numeric(df[col], errors="raise")

        required_cols = [
            "customer_id", "customer_name", "age",
            "product", "quantity", "revenue", "sale_date"
        ]
        missing = [c for c in required_cols if c not in df.columns]
        if missing:
            raise KeyError(f"Missing required columns: {missing}")

        null_check = ["customer_id", "revenue"]
        for col in null_check:
            if col in df.columns and df[col].isnull().any():
                raise ValueError(f"Column '{col}' contains null values (not nullable)")

    def _safe_columns(self, data_path: str) -> list:
        try:
            return list(pd.read_csv(data_path, nrows=0).columns)
        except Exception:
            return []
