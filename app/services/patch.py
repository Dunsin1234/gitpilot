import json
import difflib


MAX_EDITS = 5
MAX_REPLACEMENT_CHARS = 20000


def parse_edits(response: str) -> list[dict]:

    response = response.strip()

    # Handle JSON returned inside Markdown fences.
    lines = response.splitlines()

    if (
        len(lines) >= 3
        and lines[0] in {"```json", "```"}
        and lines[-1] == "```"
    ):
        response = "\n".join(lines[1:-1])

    try:
        payload = json.loads(response)

    except json.JSONDecodeError as e:
        raise ValueError(
            "Coding Agent returned invalid JSON"
        ) from e

    if not isinstance(payload, dict):
        raise ValueError("Expected a JSON object")

    edits = payload.get("edits")

    if not isinstance(edits, list):
        raise ValueError("Missing edits list")

    return edits


def preview_edits(
    files: dict[str, str],
    edits: list[dict]
) -> dict:

    if not 1 <= len(edits) <= MAX_EDITS:
        raise ValueError("Invalid number of edits")

    updated_files = files.copy()
    modified_paths = set()

    for edit in edits:

        if not isinstance(edit, dict):
            raise ValueError("Invalid edit format")

        path = edit.get("path")
        old_text = edit.get("old_text")
        new_text = edit.get("new_text")

        if not all(
            isinstance(value, str)
            for value in (path, old_text, new_text)
        ):
            raise ValueError("Invalid edit fields")

        if path not in files:
            raise ValueError(
                f"File is not approved: {path}"
            )

        if path in modified_paths:
            raise ValueError(
                f"Duplicate edit for file: {path}"
            )

        if not old_text:
            raise ValueError("Empty original code")

        if old_text == new_text:
            raise ValueError("Edit contains no changes")

        if len(new_text) > MAX_REPLACEMENT_CHARS:
            raise ValueError("Replacement is too large")

        source = updated_files[path]

        position = source.find(old_text)

        if position == -1:
            raise ValueError(
                f"Original code not found in {path}"
            )

        if source.find(old_text, position + 1) != -1:
            raise ValueError(
                f"Ambiguous code match in {path}"
            )

        updated_files[path] = (
            source[:position]
            + new_text
            + source[position + len(old_text):]
        )

        modified_paths.add(path)

    differences = []

    for path in sorted(modified_paths):

        diff = difflib.unified_diff(
            files[path].splitlines(keepends=True),
            updated_files[path].splitlines(
                keepends=True
            ),
            fromfile=f"a/{path}",
            tofile=f"b/{path}"
        )

        differences.append("".join(diff))

    return {
        "updated_files": updated_files,
        "modified_files": sorted(modified_paths),
        "diff": "\n".join(differences)
    }
