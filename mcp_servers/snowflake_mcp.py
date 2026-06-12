"""
mcp_servers/snowflake_mcp.py
----------------------------
Simulates a Snowflake MCP server.
In production this would connect to Snowflake's information_schema.
"""

import pandas as pd


class SnowflakeMCP:
    """
    Simulated MCP server for Snowflake.
    Returns table schemas and sample data as if querying Snowflake.
    """

    # Simulated Snowflake table catalog
    _catalog = {
        "sales": {
            "customer_id": "NUMBER(38,0)",
            "customer_name": "VARCHAR(256)",
            "age": "NUMBER(38,0)",
            "product": "VARCHAR(256)",
            "quantity": "NUMBER(38,0)",
            "revenue": "FLOAT",
            "sale_date": "DATE",
        }
    }

    def get_table_schema(self, table_name: str) -> dict:
        """
        Agent asks: 'Get table schema for sales'
        MCP returns: column definitions from Snowflake information_schema
        """
        schema = self._catalog.get(table_name)
        if not schema:
            return {"error": f"Table '{table_name}' not found"}
        return {
            "table": table_name,
            "database": "ANALYTICS_DB",
            "schema": "PUBLIC",
            "columns": schema,
        }

    def sample_table(self, table_name: str, n: int = 5) -> dict:
        """
        Agent asks: 'Sample 5 rows from sales table'
        MCP returns: sample rows
        """
        try:
            df = pd.read_csv("data/raw/sales_v1.csv", nrows=n)
            return {
                "table": table_name,
                "rows": df.to_dict(orient="records"),
                "row_count": len(df),
            }
        except Exception as e:
            return {"error": str(e)}

    def run_query(self, sql: str) -> dict:
        """Run a simulated SQL query (returns mock result)."""
        return {
            "sql": sql,
            "rows": [],
            "note": "Simulated Snowflake MCP — results are mock data",
        }
