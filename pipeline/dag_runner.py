"""
pipeline/dag_runner.py
----------------------
Simulates an Airflow DAG runner.
In production this would submit tasks to the Airflow scheduler.
Here it runs transforms sequentially in-process and returns a
structured run result that mirrors what Airflow's REST API returns.
"""

from datetime import datetime
from pathlib import Path
from typing import Callable

from pipeline.transforms import (
    validate_types,
    drop_duplicates,
    fill_nulls,
)

# Registry of available transforms, matching names in pipeline_config.yaml
TRANSFORM_REGISTRY: dict[str, Callable] = {
    "validate_types": validate_types,
    "drop_duplicates": drop_duplicates,
    "fill_nulls": fill_nulls,
}


class DAGRunner:
    """
    Simulates an Airflow DAG.
    Each transform is a 'task'. Tasks run in order; the first failure
    short-circuits the run and returns a structured error event.
    """

    def __init__(self, pipeline_config: dict):
        self.config = pipeline_config
        self.dag_id = pipeline_config.get("name", "unnamed_dag")

    def run(self, data_path: str) -> dict:
        """
        Execute all transforms defined in the pipeline config.
        Returns a run result dict (success or failure).
        """
        import pandas as pd

        run_id = f"manual__{datetime.utcnow().isoformat()}"
        start = datetime.utcnow()
        print(f"[DAGRunner] Starting DAG '{self.dag_id}' | run_id={run_id}")

        try:
            df = pd.read_csv(data_path)
        except Exception as e:
            return self._failure_event(run_id, start, "load_data", str(e))

        transforms = self.config.get("transforms", [])
        for task_name in transforms:
            fn = TRANSFORM_REGISTRY.get(task_name)
            if fn is None:
                print(f"[DAGRunner] ⚠️  Unknown transform '{task_name}', skipping")
                continue

            print(f"[DAGRunner]   → Running task: {task_name}")
            try:
                df = fn(df)
            except Exception as e:
                return self._failure_event(run_id, start, task_name, str(e))

        end = datetime.utcnow()
        duration = (end - start).total_seconds()
        print(f"[DAGRunner] ✅ DAG '{self.dag_id}' succeeded in {duration:.2f}s")
        return {
            "dag_id": self.dag_id,
            "run_id": run_id,
            "status": "success",
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "duration_seconds": duration,
            "row_count": len(df),
            "failed_task": None,
            "error": None,
        }

    # ── helpers ────────────────────────────────────────────────────────────

    def _failure_event(
        self, run_id: str, start: datetime, failed_task: str, error: str
    ) -> dict:
        end = datetime.utcnow()
        print(f"[DAGRunner] ❌ Task '{failed_task}' failed: {error}")
        return {
            "dag_id": self.dag_id,
            "run_id": run_id,
            "status": "failed",
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "duration_seconds": (end - start).total_seconds(),
            "failed_task": failed_task,
            "error": error,
        }
