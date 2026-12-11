import re
import httpx

from app.services.repository import validate_repository_url


GITHUB_API = "https://api.github.com"

MAX_COMMENTS = 5
MAX_BODY_CHARS = 8000
MAX_COMMENT_CHARS = 1500


def parse_issue_url(url: str) -> tuple[str, str, int]:
    match = re.fullmatch(
        r"https://github\.com/"
        r"([A-Za-z0-9][A-Za-z0-9-]*)/"
        r"([A-Za-z0-9_.-]+)/"
        r"issues/([1-9][0-9]{0,9})/?",
        url.strip()
    )

    if not match:
        raise ValueError("Invalid GitHub issue URL")

    owner, repo, number = match.groups()

    validate_repository_url(
        f"https://github.com/{owner}/{repo}"
    )

    if repo.endswith(".git"):
        raise ValueError("Invalid repository name")

    return owner, repo, int(number)


def fetch_issue(url: str) -> dict:
    owner, repo, number = parse_issue_url(url)

    endpoint = (
        f"{GITHUB_API}/repos/{owner}/{repo}/issues/{number}"
    )

    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "DevPilot-AI"
    }

    print(
        f"[GitHub] Fetching issue #{number} "
        f"from {owner}/{repo}",
        flush=True
    )

    with httpx.Client(
        headers=headers,
        timeout=20.0,
        follow_redirects=False
    ) as client:

        response = client.get(endpoint)
        response.raise_for_status()

        issue = response.json()

        if "pull_request" in issue:
            raise ValueError(
                "Pull requests are not supported yet"
            )

        comments = []

        if issue.get("comments", 0) > 0:
            response = client.get(
                f"{endpoint}/comments",
                params={"per_page": MAX_COMMENTS}
            )

            response.raise_for_status()

            comments = [
                {
                    "author": comment["user"]["login"]
                    if comment.get("user") else "unknown",
                    "body": (comment.get("body") or "")
                    [:MAX_COMMENT_CHARS]
                }
                for comment in response.json()[:MAX_COMMENTS]
            ]

    return {
        "repository_url":
            f"https://github.com/{owner}/{repo}",
        "issue_url": url.strip(),
        "number": number,
        "title": issue["title"],
        "description": (issue.get("body") or "")
        [:MAX_BODY_CHARS],
        "state": issue["state"],
        "labels": [
            label["name"]
            for label in issue.get("labels", [])
        ],
        "comments": comments
    }


def format_issue(issue: dict) -> str:
    comments = "\n".join(
        f"{comment['author']}: {comment['body']}"
        for comment in issue["comments"]
    )

    return (
        f"GitHub Issue #{issue['number']}\n"
        f"Title: {issue['title']}\n"
        f"State: {issue['state']}\n"
        f"Labels: {', '.join(issue['labels'])}\n\n"
        f"Description:\n{issue['description']}\n\n"
        f"Comments:\n{comments}"
    )


if __name__ == "__main__":
    url = input("Enter GitHub issue URL: ")

    issue = fetch_issue(url)

    print("\nRepository:", issue["repository_url"])
    print(format_issue(issue))
