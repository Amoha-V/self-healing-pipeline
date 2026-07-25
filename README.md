# Self-Healing Data Pipeline Agent

An autonomous multi-agent system that monitors data pipelines, detects schema failures, generates code fixes, validates them on staging data, and opens a GitHub Pull Request — all without human intervention.

## What It Does

```
Pipeline Failure Detected
        ↓
Monitoring Agent   →  Reads pipeline logs, emits failure event
        ↓
Root Cause Agent   →  Classifies error type (schema mismatch, null values, type error…)
        ↓
Schema Agent       →  Diffs expected vs actual schema, identifies broken columns
        ↓
Repair Agent       →  Uses Claude to generate a Python fix (e.g. astype, fillna, rename)
        ↓
Validator Agent    →  Runs the fix on a staging slice, checks row counts and types
        ↓
GitHub Agent       →  Commits the fix and opens a Pull Request with full context
        ↓
Notion Agent       →  Logs the incident (status, root cause, fix, PR link) to a live Notion dashboard
```

## Tech Stack

| Layer | Tool |
|---|---|
| Agent Orchestration | LangGraph |
| LLM | Claude (Anthropic API) |
| GitHub Integration | PyGithub |
| Data Layer | pandas + CSV (simulated Snowflake) |
| Pipeline Simulation | Custom DAG runner |
| Config | YAML |
| Tests | pytest |
| Deployment | Docker + docker-compose |
| Incident Dashboard | Notion API |

## Project Structure

```
self-healing-pipeline/
├── agents/
│   ├── __init__.py
│   ├── monitoring_agent.py       # Detects pipeline failures
│   ├── root_cause_agent.py       # Classifies root cause via LLM
│   ├── schema_agent.py           # Diffs expected vs actual schema
│   ├── repair_agent.py           # Generates code fix via LLM
│   ├── validator_agent.py        # Validates fix on staging data
│   ├── github_agent.py           # Creates PR with fix
│   └── notion_agent.py           # Logs incident to a live Notion dashboard
├── pipeline/
│   ├── __init__.py
│   ├── dag_runner.py             # Simulated Airflow DAG runner
│   └── transforms.py             # ETL transform steps
├── mcp_servers/
│   ├── airflow_mcp.py            # Simulated Airflow MCP server
│   ├── github_mcp.py             # GitHub MCP wrapper
│   └── snowflake_mcp.py          # Simulated Snowflake MCP server
├── data/
│   ├── raw/
│   │   └── sales_v1.csv          # Clean baseline data
│   ├── broken/
│   │   ├── sales_v2_type.csv     # Type mismatch (age: int→string)
│   │   ├── sales_v3_missing.csv  # Missing column
│   │   └── sales_v4_nulls.csv    # Null values in required field
│   └── fixed/                    # Agent-generated fixes land here
├── config/
│   ├── pipeline_config.yaml      # Pipeline metadata
│   └── schema_registry.yaml      # Expected schemas per table
├── tests/
│   ├── test_monitoring.py
│   ├── test_root_cause.py
│   ├── test_schema.py
│   ├── test_repair.py
│   ├── test_validator.py
│   └── test_e2e.py
├── scripts/
│   ├── break_data.py             # Intentionally corrupts data for testing
│   └── run_demo.py               # Runs the full demo end-to-end
├── docs/
│   └── architecture.md
├── main.py                       # Entry point
├── orchestrator.py               # LangGraph graph definition
├── requirements.txt
├── .env.example
├── Dockerfile
└── docker-compose.yml
```

## Quick Start

```bash
# 1. Clone and install
git clone <your-repo>
cd self-healing-pipeline
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# 2. Configure
cp .env.example .env
# Add ANTHROPIC_API_KEY and GITHUB_TOKEN to .env

# 3. Break the data (simulates a real pipeline failure)
python scripts/break_data.py --mode type_mismatch

# 4. Run the agent
python main.py

# 5. Watch it open a PR on your GitHub repo
```

## Demo Scenarios

| Scenario | Command | What breaks | What the agent does |
|---|---|---|---|
| Type mismatch | `--mode type_mismatch` | `age` becomes string | Adds `astype(int)` |
| Missing column | `--mode missing_column` | `customer_id` dropped | Adds column mapping |
| Null injection | `--mode null_values` | Nulls in `revenue` | Adds `fillna(0)` |

## Notion Integration

Every pipeline run is logged to a **Pipeline Incidents** database in Notion — status, root cause, confidence score, affected column, generated fix, PR link, and timestamp — giving you a live dashboard of every failure the agent has handled.

📋 **Live dashboard:** [Pipeline Incidents on Notion](https://app.notion.com/p/37ee3beaf65d81a38a30cc435b186b47?v=37ee3beaf65d81c78286000c4c20e8dd&p=37fe3beaf65d811eb7c3ee8e7def72cb&pm=s)

**Setup:**
1. Go to [notion.so/my-integrations](https://www.notion.so/my-integrations) and create an integration → copy the token
2. Create (or open) a Notion page and share it with your integration
3. Copy the page ID from the page URL
4. Add to `.env`:
   ```
   NOTION_TOKEN=your_integration_token
   NOTION_PAGE_ID=your_page_id
   ```

If these variables aren't set, the Notion Agent is skipped automatically and the rest of the pipeline runs normally.

## Deployment

See [Deploying with Docker](#deploying-with-docker) section below.
