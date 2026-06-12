"""
pipeline/transforms.py
----------------------
ETL transform steps that run inside the DAG.
Each function accepts a DataFrame and returns a (possibly modified) DataFrame.
Raises on validation failures so DAGRunner can catch and log them.

In production these would be Spark jobs, dbt models, or Airflow operators.
Here they are plain pandas functions — portable and testable without any infra.
"""

import pandas as pd

# Expected schema for the sales pipeline (mirrors schema_registry.yaml)
REQUIRED_COLUMNS = [
    "customer_id",
    "customer_name",
    "age",
    "product",
    "quantity",
    "revenue",
    "sale_date",
]

INT_COLUMNS = ["customer_id", "age", "quantity"]
NON_NULLABLE = ["customer_id", "revenue"]


# ── Transforms ────────────────────────────────────────────────────────────────

def validate_types(df: pd.DataFrame) -> pd.DataFrame:
    """
    Task: validate_types
    Checks that required columns are present and int columns hold numeric values.
    Raises KeyError on missing columns, ValueError on bad types.
    """
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise KeyError(f"Missing required columns: {missing}")

    for col in INT_COLUMNS:
        if col in df.columns:
            try:
                pd.to_numeric(df[col], errors="raise")
            except Exception:
                raise ValueError(
                    f"Column '{col}' expected numeric, got non-numeric values: "
                    f"{df[col].head(3).tolist()}"
                )

    for col in NON_NULLABLE:
        if col in df.columns and df[col].isnull().any():
            null_count = df[col].isnull().sum()
            raise ValueError(
                f"Column '{col}' is not nullable but contains {null_count} null value(s)"
            )

    return df


def drop_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """
    Task: drop_duplicates
    Removes duplicate rows on the primary key (customer_id).
    Logs how many rows were dropped.
    """
    before = len(df)
    if "customer_id" in df.columns:
        df = df.drop_duplicates(subset=["customer_id"])
    else:
        df = df.drop_duplicates()

    dropped = before - len(df)
    if dropped:
        print(f"[drop_duplicates] Removed {dropped} duplicate row(s)")
    return df


def fill_nulls(df: pd.DataFrame) -> pd.DataFrame:
    """
    Task: fill_nulls
    Fills nulls with sensible defaults for nullable columns.
    Non-nullable columns are left alone (validate_types catches those earlier).
    """
    nullable_defaults = {
        "age": 0,
        "quantity": 1,
        "product": "Unknown",
        "customer_name": "Unknown",
        "sale_date": "1970-01-01",
    }
    for col, default in nullable_defaults.items():
        if col in df.columns and df[col].isnull().any():
            before = df[col].isnull().sum()
            df[col] = df[col].fillna(default)
            print(f"[fill_nulls] Filled {before} null(s) in '{col}' with {default!r}")

    return df
