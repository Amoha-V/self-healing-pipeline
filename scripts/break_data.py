"""
scripts/break_data.py
---------------------
Intentionally corrupts the baseline data to simulate pipeline failures.
Run this before running the agent to set up a scenario.
"""

import pandas as pd
import shutil
import typer
from pathlib import Path

app = typer.Typer()
BASE = "data/raw/sales_v1.csv"
OUT = "data/broken/sales_latest.csv"


@app.command()
def break_data(
    mode: str = typer.Option(
        "type_mismatch",
        help="Corruption mode: type_mismatch | missing_column | null_values",
    )
):
    df = pd.read_csv(BASE)
    Path("data/broken").mkdir(parents=True, exist_ok=True)

    if mode == "type_mismatch":
        # Convert integer 'age' column to quoted strings
        df["age"] = df["age"].astype(str).apply(lambda x: f'"{x}"')
        df.to_csv(OUT, index=False)
        print(f"✅ Broke data (type_mismatch): age column now stored as strings → {OUT}")

    elif mode == "missing_column":
        df = df.drop(columns=["customer_id"])
        df.to_csv(OUT, index=False)
        print(f"✅ Broke data (missing_column): customer_id column removed → {OUT}")

    elif mode == "null_values":
        df.loc[df.index % 2 == 0, "revenue"] = None
        df.to_csv(OUT, index=False)
        print(f"✅ Broke data (null_values): revenue set to null on even rows → {OUT}")

    elif mode == "restore":
        shutil.copy(BASE, OUT)
        print(f"✅ Restored clean data → {OUT}")

    else:
        print(f"Unknown mode: {mode}")
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
