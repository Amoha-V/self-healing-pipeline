# Architecture

## Agent Graph (LangGraph)

```
[data_path]
    │
    ▼
┌─────────────────┐
│ MonitoringAgent │  Loads data, runs type checks, catches exceptions
└────────┬────────┘
         │ status == "failed"?
         ▼
┌─────────────────┐
│ RootCauseAgent  │  Calls Claude → classifies error into a known category
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  SchemaAgent    │  Diffs expected schema (YAML registry) vs actual DataFrame dtypes
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  RepairAgent    │  Calls Claude → generates repair_dataframe() Python function
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ ValidatorAgent  │  Executes the fix script, re-checks schema on repaired data
└────────┬────────┘
         │ passed?
         ▼
┌─────────────────┐
│  GitHubAgent    │  Creates branch + commits fix + opens PR with full context
└─────────────────┘
```

## State Object

Every node reads from and writes to a shared `PipelineState` TypedDict:

```python
{
  "data_path":          str,     # input file
  "monitoring_result":  dict,    # failure event
  "root_cause":         dict,    # LLM classification
  "schema_report":      dict,    # column-level diff
  "repair_result":      dict,    # generated fix + file path
  "validation_result":  dict,    # pass/fail + row count
  "github_result":      dict,    # PR URL or dry-run output
  "aborted":            bool,    # true if validation fails
  "abort_reason":       str,     # why it was aborted
}
```

## Error Categories

| Category | Trigger | Fix Strategy |
|---|---|---|
| `type_mismatch` | int/float column stored as string | `astype()` or `pd.to_numeric()` |
| `missing_column` | expected column absent | `df.get()` with default |
| `null_values` | non-nullable column has NaN | `fillna()` with appropriate default |
| `duplicate_rows` | PK repeated | `drop_duplicates()` |
| `unknown` | no match | escalate to human |

## Key Design Decisions

**Why LangGraph?** State flows linearly here, but LangGraph allows you to add retry loops (e.g. re-run repair if validation fails) with minimal refactoring. It also provides built-in state checkpointing for long-running workflows.

**Why validate before PR?** The validator is what separates a "copilot" from an "autonomous agent." Without it, the system is just generating code. With it, the system is verifying that the fix actually works before committing it.

**Why YAML schema registry?** In a real company this would be Glue Data Catalog, dbt schema.yml, or Great Expectations. YAML is the portable, demonstrable version that requires no external services.
