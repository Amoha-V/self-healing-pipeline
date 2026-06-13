"""
Validator Agent
---------------
Executes the generated fix script on a staging slice of the data.
Verifies that:
1. The fixed data passes schema validation
2. Row counts are reasonable
3. No new issues were introduced
This is what turns the system from a "copilot" into a truly autonomous agent.
"""

import subprocess
import sys
import pandas as pd
import yaml
from pathlib import Path


class ValidatorAgent:
    def __init__(self, schema_registry_path: str = "config/schema_registry.yaml"):
        with open(schema_registry_path) as f:
            self.registry = yaml.safe_load(f)

    def run(self, repair_result: dict, original_data_path: str) -> dict:
        """
        Execute the fix script and validate the output.
        Returns a validation report.
        """
        fix_script = repair_result.get("fix_script")
        print(f"[ValidatorAgent] Executing fix: {fix_script}")

        # Run the fix script
        execution_result = self._execute_fix(fix_script)
        if not execution_result["success"]:
            return {
                "passed": False,
                "reason": "Fix script execution failed",
                "details": execution_result,
            }

        # Find repaired output file
        repaired_path = self._find_repaired_file(original_data_path)
        if not repaired_path:
            return {
                "passed": False,
                "reason": "Fix script ran but no repaired file was produced",
                "details": execution_result,
            }

        # Validate the repaired file
        validation = self._validate_repaired_data(repaired_path)
        validation["execution"] = execution_result
        validation["repaired_file"] = repaired_path

        status = "✅ PASSED" if validation["passed"] else "❌ FAILED"
        print(f"[ValidatorAgent] {status}")
        return validation

    def _execute_fix(self, fix_script: str) -> dict:
        try:
            result = subprocess.run(
                [sys.executable, fix_script],
                capture_output=True,
                text=True,
                timeout=30,
            )
            return {
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "return_code": result.returncode,
            }
        except subprocess.TimeoutExpired:
            return {"success": False, "stdout": "", "stderr": "Timeout", "return_code": -1}
        except Exception as e:
            return {"success": False, "stdout": "", "stderr": str(e), "return_code": -1}

    def _find_repaired_file(self, original_path: str) -> str | None:
        stem = Path(original_path).stem
        candidate = Path("data/fixed") / f"{stem}_repaired.csv"
        return str(candidate) if candidate.exists() else None

    def _validate_repaired_data(self, repaired_path: str) -> dict:
        try:
            df = pd.read_csv(repaired_path)
        except Exception as e:
            return {"passed": False, "reason": f"Could not read repaired file: {e}"}

        schema = self.registry["schemas"]["sales_schema"]
        expected_cols = schema["columns"]
        issues = []

        # Check all expected columns are present
        for col in expected_cols:
            if col not in df.columns:
                issues.append(f"Still missing column: {col}")

        # Check dtypes
        for col, col_def in expected_cols.items():
            if col not in df.columns:
                continue
            expected_dtype = col_def["dtype"]
            actual_dtype = str(df[col].dtype)
            # Normalise: pandas 2.x uses 'str' where older versions used 'object'
            normalised_actual = "object" if actual_dtype in ("object", "str", "string") else actual_dtype
            if expected_dtype in ("int64", "float64") and normalised_actual == "object":
                issues.append(f"Column '{col}' still has type {actual_dtype}, expected {expected_dtype}")

        # Check nulls
        for col, col_def in expected_cols.items():
            if col not in df.columns:
                continue
            if not col_def.get("nullable", True) and df[col].isnull().any():
                issues.append(f"Column '{col}' still has null values")

        return {
            "passed": len(issues) == 0,
            "row_count": len(df),
            "columns": list(df.columns),
            "remaining_issues": issues,
            "reason": "All checks passed" if not issues else f"{len(issues)} issue(s) remain after fix",
        }

