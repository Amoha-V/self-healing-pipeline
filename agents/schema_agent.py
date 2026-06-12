"""
Schema Agent
------------
Loads the schema registry and compares the expected schema against
the actual data to produce a structured schema diff report.
"""

import pandas as pd
import yaml
from pathlib import Path


class SchemaAgent:
    def __init__(self, schema_registry_path: str = "config/schema_registry.yaml"):
        with open(schema_registry_path) as f:
            self.registry = yaml.safe_load(f)

    def run(self, data_path: str, schema_name: str = "sales_schema") -> dict:
        """
        Compare data at data_path against the named schema.
        Returns a schema diff report.
        """
        print(f"[SchemaAgent] Comparing schema for: {data_path}")

        expected = self.registry["schemas"].get(schema_name, {})
        if not expected:
            return {"status": "error", "message": f"Schema '{schema_name}' not found in registry"}

        df = pd.read_csv(data_path)
        expected_cols = expected["columns"]

        issues = []

        # 1. Check for missing columns
        for col_name, col_def in expected_cols.items():
            if col_name not in df.columns:
                issues.append({
                    "issue_type": "missing_column",
                    "column": col_name,
                    "expected_dtype": col_def["dtype"],
                    "actual_dtype": None,
                    "detail": f"Column '{col_name}' is missing entirely from the data",
                })

        # 2. Check dtypes for present columns
        for col_name, col_def in expected_cols.items():
            if col_name not in df.columns:
                continue

            actual_dtype = str(df[col_name].dtype)
            expected_dtype = col_def["dtype"]

            if not self._dtype_compatible(actual_dtype, expected_dtype, df[col_name]):
                issues.append({
                    "issue_type": "type_mismatch",
                    "column": col_name,
                    "expected_dtype": expected_dtype,
                    "actual_dtype": actual_dtype,
                    "sample_values": df[col_name].head(3).tolist(),
                    "detail": f"Column '{col_name}' expected {expected_dtype}, got {actual_dtype}",
                })

        # 3. Check nullability
        for col_name, col_def in expected_cols.items():
            if col_name not in df.columns:
                continue
            if not col_def.get("nullable", True):
                null_count = df[col_name].isnull().sum()
                if null_count > 0:
                    issues.append({
                        "issue_type": "null_values",
                        "column": col_name,
                        "expected_dtype": col_def["dtype"],
                        "actual_dtype": str(df[col_name].dtype),
                        "null_count": int(null_count),
                        "detail": f"Column '{col_name}' is not nullable but has {null_count} null(s)",
                    })

        report = {
            "status": "issues_found" if issues else "ok",
            "data_file": data_path,
            "schema": schema_name,
            "row_count": len(df),
            "columns_in_data": list(df.columns),
            "columns_expected": list(expected_cols.keys()),
            "issues": issues,
        }

        print(f"[SchemaAgent] Found {len(issues)} issue(s)")
        for issue in issues:
            print(f"  → [{issue['issue_type']}] {issue['detail']}")

        return report

    def _dtype_compatible(self, actual: str, expected: str, series: pd.Series) -> bool:
        """
        Check if actual dtype is compatible with expected.
        For string columns that should be int, try numeric coercion.
        """
        if actual == expected:
            return True

        # pandas StringDtype ('string') and 'object' are both text — compatible
        if expected == "object" and actual in ("object", "string", "str"):
            return True

        # object columns might be castable to int/float
        if actual == "object" and expected in ("int64", "float64"):
            try:
                pd.to_numeric(series, errors="raise")
                # Values are numeric but stored as string — this is a fixable mismatch
                return False
            except Exception:
                return False

        # int64 ↔ float64 is acceptable
        if set([actual, expected]) == {"int64", "float64"}:
            return True

        return False
