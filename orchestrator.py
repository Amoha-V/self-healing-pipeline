"""
Orchestrator
------------
Wires all agents together using LangGraph.
Each agent is a node. Edges carry the shared PipelineState forward.
"""

from typing import TypedDict, Optional
from langgraph.graph import StateGraph, END

from agents.monitoring_agent import MonitoringAgent
from agents.root_cause_agent import RootCauseAgent
from agents.schema_agent import SchemaAgent
from agents.repair_agent import RepairAgent
from agents.validator_agent import ValidatorAgent
from agents.github_agent import GitHubAgent


# ── Shared state passed between nodes ──────────────────────────────────────

class PipelineState(TypedDict):
    data_path: str
    monitoring_result: Optional[dict]
    root_cause: Optional[dict]
    schema_report: Optional[dict]
    repair_result: Optional[dict]
    validation_result: Optional[dict]
    github_result: Optional[dict]
    aborted: bool
    abort_reason: Optional[str]


# ── Node functions ──────────────────────────────────────────────────────────

def monitoring_node(state: PipelineState) -> PipelineState:
    agent = MonitoringAgent()
    result = agent.run(state["data_path"])
    state["monitoring_result"] = result
    return state


def root_cause_node(state: PipelineState) -> PipelineState:
    agent = RootCauseAgent()
    result = agent.run(state["monitoring_result"])
    state["root_cause"] = result
    return state


def schema_node(state: PipelineState) -> PipelineState:
    agent = SchemaAgent()
    result = agent.run(state["data_path"])
    state["schema_report"] = result
    return state


def repair_node(state: PipelineState) -> PipelineState:
    agent = RepairAgent()
    result = agent.run(
        state["schema_report"],
        state["root_cause"],
        state["data_path"],
    )
    state["repair_result"] = result
    return state


def validator_node(state: PipelineState) -> PipelineState:
    agent = ValidatorAgent()
    result = agent.run(state["repair_result"], state["data_path"])
    state["validation_result"] = result
    if not result.get("passed"):
        state["aborted"] = True
        state["abort_reason"] = f"Validation failed: {result.get('reason')}"
    return state


def github_node(state: PipelineState) -> PipelineState:
    agent = GitHubAgent()
    result = agent.run(
        state["repair_result"],
        state["validation_result"],
        state["root_cause"],
        state["schema_report"],
    )
    state["github_result"] = result
    return state


# ── Conditional routing ──────────────────────────────────────────────────────

def should_repair(state: PipelineState) -> str:
    """Only proceed to repair if the pipeline actually failed."""
    if state["monitoring_result"]["status"] == "failed":
        return "root_cause"
    return END


def should_create_pr(state: PipelineState) -> str:
    """Only create a PR if validation passed."""
    if state.get("aborted"):
        return END
    return "github"


# ── Graph definition ─────────────────────────────────────────────────────────

def build_graph() -> StateGraph:
    graph = StateGraph(PipelineState)

    graph.add_node("monitoring", monitoring_node)
    graph.add_node("root_cause", root_cause_node)
    graph.add_node("schema", schema_node)
    graph.add_node("repair", repair_node)
    graph.add_node("validator", validator_node)
    graph.add_node("github", github_node)

    graph.set_entry_point("monitoring")

    graph.add_conditional_edges("monitoring", should_repair)
    graph.add_edge("root_cause", "schema")
    graph.add_edge("schema", "repair")
    graph.add_edge("repair", "validator")
    graph.add_conditional_edges("validator", should_create_pr)
    graph.add_edge("github", END)

    return graph.compile()


def run_pipeline(data_path: str) -> PipelineState:
    graph = build_graph()
    initial_state: PipelineState = {
        "data_path": data_path,
        "monitoring_result": None,
        "root_cause": None,
        "schema_report": None,
        "repair_result": None,
        "validation_result": None,
        "github_result": None,
        "aborted": False,
        "abort_reason": None,
    }
    return graph.invoke(initial_state)
