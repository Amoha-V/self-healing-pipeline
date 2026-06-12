"""
Root Cause Agent - Using Ollama (local, free, no rate limits)
Run: ollama pull llama3.2
"""

import os
import json
import urllib.request
from dotenv import load_dotenv

load_dotenv()

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")

ERROR_CATEGORIES = {
    "type_mismatch": "A column has the wrong data type (e.g. int stored as string)",
    "missing_column": "One or more expected columns are absent from the data",
    "null_values": "Required (non-nullable) columns contain null/NaN values",
    "duplicate_rows": "Duplicate rows exist on the primary key",
    "value_out_of_range": "Numeric values fall outside expected bounds",
    "unknown": "Error does not match known categories",
}


class RootCauseAgent:
    def __init__(self):
        pass  # No API key needed

    def run(self, failure_event: dict) -> dict:
        print("[RootCauseAgent] Classifying root cause...")

        error_message = failure_event.get("error_message", "")
        traceback_text = failure_event.get("traceback", "")
        columns_present = failure_event.get("columns", [])

        prompt = self._build_prompt(error_message, traceback_text, columns_present)
        response = self._call_ollama(prompt)
        result = self._parse_response(response)

        print(f"[RootCauseAgent] Category: {result['category']} (confidence: {result['confidence']})")
        return result

    def _build_prompt(self, error: str, tb: str, columns: list) -> str:
        categories_str = "\n".join(f"- {k}: {v}" for k, v in ERROR_CATEGORIES.items())
        return f"""You are a data engineering assistant analyzing a pipeline failure.

Error message:
{error}

Traceback:
{tb}

Columns present in data:
{columns}

Classify this failure into exactly one of these categories:
{categories_str}

Respond ONLY with valid JSON in this exact format:
{{
  "category": "<category_name>",
  "confidence": <float between 0.0 and 1.0>,
  "affected_column": "<column name or null if not applicable>",
  "summary": "<one sentence explanation>",
  "suggested_fix_type": "<short description of what kind of fix is needed>"
}}

Do not include any text outside the JSON."""

    def _call_ollama(self, prompt: str) -> str:
        payload = json.dumps({
            "model": MODEL,
            "prompt": prompt,
            "stream": False,
            "format": "json",
        }).encode("utf-8")

        req = urllib.request.Request(
            OLLAMA_URL,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["response"]

    def _parse_response(self, response: str) -> dict:
        try:
            clean = response.strip()
            if clean.startswith("```"):
                clean = clean.split("```")[1]
                if clean.startswith("json"):
                    clean = clean[4:]
            clean = clean.strip()
            return json.loads(clean)
        except Exception as e:
            print(f"[RootCauseAgent] Warning: could not parse response: {e}")
            return {
                "category": "unknown",
                "confidence": 0.0,
                "affected_column": None,
                "summary": "Could not parse response",
                "suggested_fix_type": "manual_review",
            }