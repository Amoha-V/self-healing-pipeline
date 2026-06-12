"""
mcp_servers/airflow_mcp.py
--------------------------
Simulates an Airflow MCP server.
In production this would connect to Airflow's REST API.
Agent asks questions; MCP returns structured responses.
"""

from datetime import datetime


class AirflowMCP:
    """
    Simulated MCP server for Airflow.
    Mirrors what a real Airflow MCP would return.
    """

    def __init__(self, log_dir: str = "data/broken"):
        self.log_dir = log_dir
        # Simulated in-memory DAG run history
        self._dag_runs = {
            "sales_etl": [
                {
                    "dag_id": "sales_etl",
                    "run_id": "scheduled__2026-06-07T02:00:00",
                    "status": "failed",
                    "start_date": "2026-06-07T02:00:00",
                    "end_date": "2026-06-07T02:15:21",
                    "failed_task": "validate_schema",
                    "error": "Unable to parse string at position 0",
                },
                {
                    "dag_id": "sales_etl",
                    "run_id": "scheduled__2026-06-06T02:00:00",
                    "status": "success",
                    "start_date": "2026-06-06T02:00:00",
                    "end_date": "2026-06-06T02:12:10",
                    "failed_task": None,
                    "error": None,
                },
            ]
        }

    def get_failed_dag_runs(self, dag_id: str = None) -> dict:
        """
        Agent asks: 'Show failed DAG runs'
        MCP returns: list of failed runs with error context
        """
        runs = []
        for did, dag_runs in self._dag_runs.items():
            if dag_id and did != dag_id:
                continue
            for run in dag_runs:
                if run["status"] == "failed":
                    runs.append(run)
        return {"dag_runs": runs, "count": len(runs)}

    def get_task_logs(self, dag_id: str, task_id: str) -> dict:
        """
        Agent asks: 'Get logs for task validate_schema in sales_etl'
        MCP returns: raw log text with error
        """
        log = f"""
[2026-06-07 02:15:10] INFO - Starting task: {task_id}
[2026-06-07 02:15:15] INFO - Loading data from source
[2026-06-07 02:15:20] ERROR - Schema validation failed
[2026-06-07 02:15:21] ERROR - Unable to parse string "twenty-eight" at position 0
[2026-06-07 02:15:21] CRITICAL - Task {task_id} failed with exit code 1
        """.strip()
        return {
            "dag_id": dag_id,
            "task_id": task_id,
            "log": log,
            "timestamp": "2026-06-07T02:15:21",
        }

    def trigger_dag(self, dag_id: str) -> dict:
        """Trigger a DAG run (used after fix is applied)."""
        return {
            "dag_id": dag_id,
            "run_id": f"manual__{datetime.utcnow().isoformat()}",
            "status": "queued",
        }
