"""LangGraph research workflow: build and compile the multi-agent graph."""
from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from app.orchestration.edges import route_after_intake, route_after_review
from app.orchestration.nodes import (
    evidence_scoring_node,
    finalize_output_node,
    planning_node,
    retrieval_node,
    review_node,
    search_query_generation_node,
    synthesis_node,
    task_intake_node,
)
from app.orchestration.state import ResearchState

_compiled_graph = None


def build_research_graph(checkpointer=None):
    """Build and compile the research StateGraph."""
    graph = StateGraph(ResearchState)

    # Register nodes
    graph.add_node("task_intake", task_intake_node)
    graph.add_node("planning", planning_node)
    graph.add_node("search_query_generation", search_query_generation_node)
    graph.add_node("retrieval", retrieval_node)
    graph.add_node("evidence_scoring", evidence_scoring_node)
    graph.add_node("synthesis", synthesis_node)
    graph.add_node("review", review_node)
    graph.add_node("finalize_output", finalize_output_node)

    # Edges
    graph.add_edge(START, "task_intake")
    graph.add_conditional_edges(
        "task_intake",
        route_after_intake,
        {"planning": "planning", END: END},
    )
    graph.add_edge("planning", "search_query_generation")
    graph.add_edge("search_query_generation", "retrieval")
    graph.add_edge("retrieval", "evidence_scoring")
    graph.add_edge("evidence_scoring", "synthesis")
    graph.add_edge("synthesis", "review")

    # The review -> retry loop
    graph.add_conditional_edges(
        "review",
        route_after_review,
        {
            "finalize_output": "finalize_output",
            "search_query_generation": "search_query_generation",
        },
    )
    graph.add_edge("finalize_output", END)

    compile_kwargs = {}
    if checkpointer:
        compile_kwargs["checkpointer"] = checkpointer

    return graph.compile(**compile_kwargs)


def get_research_graph(checkpointer=None):
    """Get a singleton compiled graph (no checkpointer) or build fresh with one."""
    global _compiled_graph
    if checkpointer:
        return build_research_graph(checkpointer=checkpointer)
    if _compiled_graph is None:
        _compiled_graph = build_research_graph()
    return _compiled_graph
