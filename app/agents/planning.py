from app.services.llm import generate_response


def planning_agent(state: dict) -> dict:
    print("\n[Planning Agent] Developing solution...", flush=True)

    issue = state["issue"]
    analysis = state["analysis"]

    prompt = f"""
    You are a senior software architect working for DevPilot AI.

    Original issue:
    {issue}

    Analysis from the Analysis Agent:
    {analysis}

    Create a detailed implementation plan including:

    1. Steps to investigate the issue.
    2. Proposed implementation changes.
    3. Potential dependencies.
    4. Testing strategy.
    5. Edge cases and risks.
    6. Acceptance criteria.

    Ensure the plan is actionable and technically sound.
    Do not invent repository files or confirmed code details.
    Do not implement the solution yet.
    """

    plan = generate_response(prompt)

    print("[Planning Agent] Plan complete.", flush=True)

    return {"plan": plan}
