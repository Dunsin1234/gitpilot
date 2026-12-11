from app.services.llm import generate_response


def analysis_agent(state: dict) -> dict:
    print("\n[Analysis Agent] Analyzing issue...", flush=True)

    issue = state["issue"]

    prompt = f"""
    You are a senior software engineer working for DevPilot AI.

    Analyze the following software engineering issue:

    {issue}

    Provide:
    1. A summary of the problem.
    2. Potential root causes.
    3. Components that may be affected.
    4. Potential edge cases.
    5. Recommended investigation steps.

    Do not generate implementation code yet.
    Do not invent files or claim to have inspected a repository.
    Distinguish assumptions from confirmed facts.
    """

    analysis = generate_response(prompt)

    print("[Analysis Agent] Analysis complete.", flush=True)

    return {"analysis": analysis}
