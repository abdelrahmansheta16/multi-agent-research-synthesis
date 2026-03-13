"""Tests for the LangGraph research graph topology."""
import pytest


def test_graph_compiles():
    """The graph should compile without errors."""
    from app.orchestration.graph import build_research_graph
    graph = build_research_graph()
    assert graph is not None


def test_graph_has_expected_nodes():
    """The graph should contain all 8 nodes."""
    from app.orchestration.graph import build_research_graph
    graph = build_research_graph()
    node_names = set(graph.get_graph().nodes.keys())
    expected = {
        "task_intake", "planning", "search_query_generation",
        "retrieval", "evidence_scoring", "synthesis",
        "review", "finalize_output",
        "__start__", "__end__",
    }
    assert expected.issubset(node_names), f"Missing nodes: {expected - node_names}"


def test_graph_mermaid_output():
    """The graph should produce a valid Mermaid diagram."""
    from app.orchestration.graph import build_research_graph
    graph = build_research_graph()
    mermaid = graph.get_graph().draw_mermaid()
    assert "task_intake" in mermaid
    assert "review" in mermaid
    assert "finalize_output" in mermaid
