from typing import TypedDict
from langgraph.graph import StateGraph, START, END

from app.agents.analysis import analysis_agent
from app.agents.planning import planning_agent


class AgentState(TypedDict, total=False):
    issue: str
    analysis: str
    plan: str


builder = StateGraph(AgentState)

builder.add_node("analysis", analysis_agent)
builder.add_node("planning", planning_agent)

builder.add_edge(START, "analysis")
builder.add_edge("analysis", "planning")
builder.add_edge("planning", END)

workflow = builder.compile()


if __name__ == "__main__":
    issue = input("Enter a software engineering issue: ")

    result = workflow.invoke({"issue": issue})

    print("\n" + "=" * 60)
    print("ANALYSIS AGENT")
    print("=" * 60)
    print(result["analysis"])

    print("\n" + "=" * 60)
    print("PLANNING AGENT")
    print("=" * 60)
    print(result["plan"])
