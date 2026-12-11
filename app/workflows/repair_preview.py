from pathlib import Path
from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from app.agents.analysis import analysis_agent
from app.agents.planning import planning_agent
from app.agents.coding import coding_agent


class RepairState(TypedDict, total=False):
    issue: str
    repository_context: dict
    editable_files: dict[str, str]
    analysis: str
    plan: str
    edits: list[dict]
    patch: str
    modified_files: list[str]
    updated_files: dict[str, str]


builder = StateGraph(RepairState)

builder.add_node("analysis", analysis_agent)
builder.add_node("planning", planning_agent)
builder.add_node("coding", coding_agent)

builder.add_edge(START, "analysis")
builder.add_edge("analysis", "planning")
builder.add_edge("planning", "coding")
builder.add_edge("coding", END)

repair_workflow = builder.compile()


if __name__ == "__main__":

    path = "examples/buggy_cart.py"

    source = Path(path).read_text(
        encoding="utf-8"
    )

    issue = (
        "The shopping cart total includes an "
        "unexpected additional charge of $10. "
        "An empty cart should return zero, and "
        "a nonempty cart should return the sum "
        "of its item prices."
    )

    result = repair_workflow.invoke({
        "issue": issue,

        "editable_files": {
            path: source
        },

        "repository_context": {
            "files": [
                {
                    "path": path,
                    "content": source,
                    "truncated": False
                }
            ]
        }
    })

    print("\n" + "=" * 60)
    print("ANALYSIS")
    print("=" * 60)
    print(result["analysis"])

    print("\n" + "=" * 60)
    print("IMPLEMENTATION PLAN")
    print("=" * 60)
    print(result["plan"])

    print("\n" + "=" * 60)
    print("PROPOSED PATCH")
    print("=" * 60)
    print(result["patch"])

    print("\nModified files:")

    for path in result["modified_files"]:
        print(f" - {path}")

    print("\nPatch generated successfully.")
    print("Original files remain unchanged.")
