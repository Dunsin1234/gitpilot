from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from app.agents.analysis import analysis_agent
from app.agents.planning import planning_agent
from app.services.repository import inspect_repository


class AgentState(TypedDict, total=False):
    issue: str
    repository_url: str
    repository_context: dict
    analysis: str
    plan: str


def repository_node(state: AgentState) -> dict:
    url = state.get("repository_url")

    if not url:
        return {"repository_context": {}}

    context = inspect_repository(
        url,
        state["issue"]
    )

    return {"repository_context": context}


builder = StateGraph(AgentState)

builder.add_node("repository", repository_node)
builder.add_node("analysis", analysis_agent)
builder.add_node("planning", planning_agent)

builder.add_edge(START, "repository")
builder.add_edge("repository", "analysis")
builder.add_edge("analysis", "planning")
builder.add_edge("planning", END)

workflow = builder.compile()


if __name__ == "__main__":
    repository_url = input(
        "Enter GitHub repository URL: "
    ).strip()

    issue = input(
        "Enter a software engineering issue: "
    )

    result = workflow.invoke({
        "repository_url": repository_url,
        "issue": issue
    })

    context = result.get("repository_context", {})

    print("\n" + "=" * 60)
    print("REPOSITORY CONTEXT")
    print("=" * 60)

    for file in context.get("files", []):
        print(file["path"])

    print("\n" + "=" * 60)
    print("ANALYSIS AGENT")
    print("=" * 60)
    print(result["analysis"])

    print("\n" + "=" * 60)
    print("PLANNING AGENT")
    print("=" * 60)
    print(result["plan"])
