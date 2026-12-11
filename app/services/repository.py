import os
import re
import subprocess
import tempfile

from app.retrieval.search import retrieve_chunks
from pathlib import Path


WORKSPACE = Path("workspace").resolve()

SUPPORTED_EXTENSIONS = {
    ".py", ".js", ".ts", ".tsx", ".jsx",
    ".java", ".cpp", ".c", ".h", ".go",
    ".rs", ".sql", ".md", ".swift", ".kt"
}

MAX_FILES = 8
MAX_FILE_BYTES = 48000
MAX_FILE_CHARS = 5000
MAX_INDEX_FILES = 40

IGNORED_WORDS = {
    "the", "and", "when", "with", "from",
    "that", "this", "does", "not", "how",
    "can", "should", "what", "into"
}


def validate_repository_url(url: str) -> str:
    match = re.fullmatch(
        r"https://github\.com/([A-Za-z0-9][A-Za-z0-9-]*)/"
        r"([A-Za-z0-9_.-]+)/?",
        url.strip()
    )

    if not match:
        raise ValueError(
            "Enter a valid HTTPS GitHub repository URL."
        )

    owner, repo = match.groups()
    repo = repo.removesuffix(".git")

    if repo in {"", ".", ".."}:
        raise ValueError("Invalid repository name.")

    return f"https://github.com/{owner}/{repo}.git"


def run_git(args: list[str]) -> bytes:
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("GIT_")
    }

    env.update({
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": "/dev/null"
    })

    result = subprocess.run(
        [
            "git",
            "-c", "protocol.allow=never",
            "-c", "protocol.https.allow=always",
            "-c", "http.followRedirects=false",
            *args
        ],
        capture_output=True,
        check=True,
        timeout=60,
        env=env
    )

    return result.stdout


def is_supported_file(path: str) -> bool:
    file = Path(path)

    if any(
        part.startswith(".")
        or part in {
            "node_modules", "vendor", "dist",
            "build", "__pycache__"
        }
        for part in file.parts
    ):
        return False

    if any(
        word in file.name.lower()
        for word in (
            "secret", "credential", "password",
            "private_key"
        )
    ):
        return False

    return file.suffix.lower() in SUPPORTED_EXTENSIONS


def inspect_repository(url: str, issue: str) -> dict:
    repository_url = validate_repository_url(url)

    WORKSPACE.mkdir(parents=True, exist_ok=True)

    print(
        f"[Repository] Cloning {repository_url}",
        flush=True
    )

    with tempfile.TemporaryDirectory(
        dir=WORKSPACE
    ) as temp_dir:

        repo_path = Path(temp_dir) / "repo"

        run_git([
            "clone",
            "--depth", "1",
            "--single-branch",
            "--no-tags",
            "--no-recurse-submodules",
            "--no-checkout",
            "--template=",
            "--",
            repository_url,
            str(repo_path)
        ])

        commit = run_git([
            "-C", str(repo_path),
            "rev-parse", "HEAD"
        ]).decode().strip()

        tree = run_git([
            "-C", str(repo_path),
            "ls-tree", "-r", "-l", "-z", "HEAD"
        ])

        candidates = []

        for entry in tree.split(b"\0"):
            if not entry:
                continue

            metadata, raw_path = entry.split(b"\t", 1)

            mode, kind, blob_id, size = (
                metadata.decode().split()
            )

            path = raw_path.decode(
                "utf-8", errors="replace"
            )

            if mode not in {"100644", "100755"}:
                continue

            if kind != "blob":
                continue

            if not is_supported_file(path):
                continue

            if int(size) > MAX_FILE_BYTES:
                continue

            candidates.append({
                "path": path,
                "blob_id": blob_id,
                "size": int(size)
            })

        print(
            f"[Repository] Found {len(candidates)} "
            "supported files.",
            flush=True
        )

        keywords = {
            word
            for word in re.findall(
                r"[a-z0-9_]+", issue.lower()
            )
            if len(word) >= 3
            and word not in IGNORED_WORDS
        }

        def relevance(file: dict) -> int:
            return sum(
                keyword in file["path"].lower()
                for keyword in keywords
            )

        ranked = sorted(
            candidates,
            key=lambda file: (
                -relevance(file),
                file["path"]
            )
        )


        index_files = []

        for file in ranked[:MAX_INDEX_FILES]:
            raw_content = run_git([
                "-C", str(repo_path),
                "cat-file", "blob",
                file["blob_id"]
            ])

            content = raw_content.decode(
                "utf-8", errors="replace"
            )

            index_files.append({
                "path": file["path"],
                "content": content
            })

        print(
            f"[Repository] Indexing "
            f"{len(index_files)} source files.",
            flush=True
        )

        chunks = retrieve_chunks(
            index_files,
            issue,
            limit=8
        )

        grouped_files = {}

        for chunk in chunks:
            path = chunk["path"]

            excerpt = (
                f"Lines {chunk['start_line']}-"
                f"{chunk['end_line']} | "
                f"Symbol: {chunk['symbol']}\n"
                f"{chunk['content']}"
            )

            if chunk["truncated"]:
                excerpt += "\n[Long line truncated]"

            if path not in grouped_files:
                grouped_files[path] = {
                    "path": path,
                    "content": excerpt,
                    "truncated": True
                }
            else:
                grouped_files[path]["content"] += (
                    "\n\n" + excerpt
                )

        selected_files = list(
            grouped_files.values()
        )

        return {
            "repository_url": repository_url,
            "commit": commit,
            "total_files": len(candidates),
            "indexed_files": len(index_files),
            "retrieval_method": "hybrid_rrf",
            "file_tree": [
                file["path"]
                for file in candidates[:100]
            ],
            "files": selected_files,
            "retrieved_chunks": [
                {
                    key: value
                    for key, value in chunk.items()
                    if key != "content"
                }
                for chunk in chunks
            ]
        }



if __name__ == "__main__":
    url = input("Enter GitHub repository URL: ")
    issue = input("Describe the issue: ")

    result = inspect_repository(url, issue)

    print("\nRepository:", result["repository_url"])
    print("Commit:", result["commit"])
    print("Supported files:", result["total_files"])

    print("\nSelected source files:")

    for file in result["files"]:
        print(
            f" - {file['path']} "
            f"({len(file['content'])} characters)"
        )
