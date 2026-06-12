"""
mcp_servers/kafka_mcp.py
------------------------
Simulates a Kafka MCP server.
In production this would consume from a real Kafka topic.
Agent can sample messages to understand what the source is currently sending.
"""

import json
import random
from datetime import datetime, timedelta


class KafkaMCP:
    """
    Simulated Kafka MCP server.
    Generates realistic sales event messages as a Kafka consumer would.
    """

    def sample_messages(self, topic: str = "sales_topic", n: int = 5) -> dict:
        """
        Agent asks: 'Sample latest messages from kafka_sales_topic'
        MCP returns: recent Kafka records showing what the source is sending NOW

        This is key — if the source changed age from int to string,
        the agent can see it here BEFORE the pipeline even runs.
        """
        messages = []
        base_time = datetime.utcnow()

        for i in range(n):
            ts = (base_time - timedelta(minutes=i * 3)).isoformat()
            # Simulates the BROKEN payload (age as string) that caused the failure
            msg = {
                "offset": 10000 + i,
                "partition": 0,
                "timestamp": ts,
                "key": str(100 + i),
                "value": {
                    "customer_id": 100 + i,
                    "customer_name": f"Customer_{100 + i}",
                    "age": str(random.randint(18, 65)),  # STRING — this is the bug
                    "product": random.choice(["Laptop", "Mouse", "Monitor"]),
                    "quantity": random.randint(1, 5),
                    "revenue": round(random.uniform(20, 2000), 2),
                    "sale_date": base_time.strftime("%Y-%m-%d"),
                },
            }
            messages.append(msg)

        # Detect schema drift by inferring types from sampled messages
        inferred_schema = self._infer_schema(messages)

        return {
            "topic": topic,
            "messages": messages,
            "message_count": len(messages),
            "inferred_schema": inferred_schema,
            "schema_drift_detected": inferred_schema.get("age") != "int",
        }

    def get_topic_metadata(self, topic: str) -> dict:
        """Agent asks: 'What is the schema of kafka_sales_topic?'"""
        return {
            "topic": topic,
            "partitions": 3,
            "replication_factor": 1,
            "last_message_at": datetime.utcnow().isoformat(),
            "message_format": "JSON",
        }

    def _infer_schema(self, messages: list) -> dict:
        if not messages:
            return {}
        sample = messages[0]["value"]
        schema = {}
        for key, val in sample.items():
            if isinstance(val, int):
                schema[key] = "int"
            elif isinstance(val, float):
                schema[key] = "float"
            elif isinstance(val, str):
                schema[key] = "string"
            else:
                schema[key] = type(val).__name__
        return schema
