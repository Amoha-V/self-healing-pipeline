"""
scripts/run_demo.py
-------------------
Runs all three break scenarios end-to-end with narration.
Great for demos and portfolio showcasing.
"""

import subprocess
import sys
import time

SCENARIOS = [
    {
        "mode": "type_mismatch",
        "title": "Scenario 1: Type Mismatch",
        "description": "The 'age' column changed from INT to STRING in the upstream source.",
        "file": "data/broken/sales_v2_type.csv",
    },
    {
        "mode": "missing_column",
        "title": "Scenario 2: Missing Column",
        "description": "The 'customer_id' column was dropped from the Kafka payload.",
        "file": "data/broken/sales_v3_missing.csv",
    },
    {
        "mode": "null_values",
        "title": "Scenario 3: Null Values",
        "description": "The 'revenue' column has nulls injected from a source system change.",
        "file": "data/broken/sales_v4_nulls.csv",
    },
]

SEP = "=" * 60


def run():
    print(f"\n{'='*60}")
    print(" 🤖  SELF-HEALING DATA PIPELINE AGENT — DEMO RUN")
    print(f"{'='*60}\n")

    for i, scenario in enumerate(SCENARIOS, 1):
        print(f"\n{SEP}")
        print(f"  {scenario['title']}")
        print(f"  {scenario['description']}")
        print(f"{SEP}\n")
        time.sleep(1)

        result = subprocess.run(
            [sys.executable, "main.py", scenario["file"]],
            capture_output=False,
        )

        if result.returncode != 0:
            print(f"\n⚠️  Scenario {i} exited with code {result.returncode}")

        print()

    print(f"\n{SEP}")
    print("  Demo complete. Check data/fixed/ for generated repair scripts.")
    print(f"{SEP}\n")


if __name__ == "__main__":
    run()
