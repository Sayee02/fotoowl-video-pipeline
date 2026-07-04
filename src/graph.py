"""
Assembles the five-agent LangGraph StateGraph.

Graph shape:

    intent_parser -> image_analyser -> storyboard_writer -> script_generator
        -> compiler_fixer --(fail, retries left)--> script_generator
                           --(fail, retries exhausted)--> failure_report
                           --(success)--> renderer -> END

The conditional edge out of compiler_fixer is the "self-correcting retry
loop" required by spec section 3.1: on failure the structured error (plus
a retrieved fix snippet) is already sitting in state["last_error_context"]
for script_generator to consume, and a hard cap (state.MAX_RETRIES) routes
to a graceful structured-failure exit instead of looping forever or
crashing.
"""

from __future__ import annotations

from langgraph.graph import END, StateGraph

from .agents.compiler_fixer import compile_and_check
from .agents.image_analyser import analyse_images
from .agents.renderer import render_video
from .agents.script_generator import generate_script
from .agents.storyboard_writer import write_storyboard
from .intent_parser import parse_intent
from .state import MAX_RETRIES, PipelineState


def _report_failure(state: PipelineState) -> PipelineState:
    compile_result = state.get("compile_result")
    report = {
        "reason": "compile_retry_limit_exceeded",
        "retry_count": state.get("retry_count", 0),
        "max_retries": MAX_RETRIES,
        "last_errors": [e.model_dump() for e in compile_result.errors] if compile_result else [],
        "last_error_context": state.get("last_error_context"),
    }
    return {**state, "pipeline_status": "failed_compile", "failure_report": report}


def _route_after_compile(state: PipelineState) -> str:
    compile_result = state["compile_result"]
    if compile_result.success:
        return "renderer"
    if state.get("retry_count", 0) >= MAX_RETRIES:
        return "report_failure"
    return "script_generator"


def build_graph():
    graph = StateGraph(PipelineState)

    graph.add_node("intent_parser", parse_intent)
    graph.add_node("image_analyser", analyse_images)
    graph.add_node("storyboard_writer", write_storyboard)
    graph.add_node("script_generator", generate_script)
    graph.add_node("compiler_fixer", compile_and_check)
    graph.add_node("renderer", render_video)
    graph.add_node("report_failure", _report_failure)

    graph.set_entry_point("intent_parser")
    graph.add_edge("intent_parser", "image_analyser")
    graph.add_edge("image_analyser", "storyboard_writer")
    graph.add_edge("storyboard_writer", "script_generator")
    graph.add_edge("script_generator", "compiler_fixer")

    graph.add_conditional_edges(
        "compiler_fixer",
        _route_after_compile,
        {
            "renderer": "renderer",
            "script_generator": "script_generator",
            "report_failure": "report_failure",
        },
    )

    graph.add_edge("renderer", END)
    graph.add_edge("report_failure", END)

    return graph.compile()


def render_mermaid(path: str = "graph_diagram.mmd") -> str:
    """Writes the graph's Mermaid diagram source to `path` and returns it."""
    app = build_graph()
    mermaid = app.get_graph().draw_mermaid()
    with open(path, "w") as f:
        f.write(mermaid)
    return mermaid
