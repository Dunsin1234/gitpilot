import ast

MAX_LINES = 24
MAX_CHARS = 1600
OVERLAP = 4


def chunk_source(path: str, source: str) -> list[dict]:
    lines = source.splitlines()
    chunks = []

    def add_region(start, end, symbol, kind):
        cursor = start

        while cursor <= end:
            selected = []
            size = 0
            current = cursor
            truncated = False

            while current <= end:
                line = lines[current - 1]

                if len(selected) >= MAX_LINES:
                    break

                if size + len(line) + 1 > MAX_CHARS:
                    if not selected:
                        selected.append(line[:MAX_CHARS])
                        current += 1
                        truncated = True
                    break

                selected.append(line)
                size += len(line) + 1
                current += 1

            content = "\n".join(selected)

            if content.strip():
                chunks.append({
                    "path": path,
                    "symbol": symbol,
                    "kind": kind,
                    "start_line": cursor,
                    "end_line": current - 1,
                    "content": content,
                    "truncated": truncated
                })

            if current > end:
                break

            if current - cursor > OVERLAP:
                cursor = current - OVERLAP
            else:
                cursor = current

    if not lines:
        return chunks

    if path.endswith(".py"):
        try:
            tree = ast.parse(source)
        except (SyntaxError, ValueError, RecursionError):
            tree = None

        if tree is not None:
            cursor = 1

            for node in tree.body:
                if not isinstance(node, (
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                    ast.ClassDef
                )):
                    continue

                start = min(
                    [node.lineno] + [
                        decorator.lineno
                        for decorator in node.decorator_list
                    ]
                )

                if cursor < start:
                    add_region(
                        cursor,
                        start - 1,
                        "<module>",
                        "module"
                    )

                kind = (
                    "class"
                    if isinstance(node, ast.ClassDef)
                    else "function"
                )

                add_region(
                    start,
                    node.end_lineno,
                    node.name,
                    kind
                )

                cursor = node.end_lineno + 1

            if cursor <= len(lines):
                add_region(
                    cursor,
                    len(lines),
                    "<module>",
                    "module"
                )

            return chunks

    # Fallback for non-Python or invalid Python files.
    add_region(
        1,
        len(lines),
        "<block>",
        "block"
    )

    return chunks


if __name__ == "__main__":
    source = """import math

def calculate_total(price, quantity):
    return price * quantity

def authenticate_user(username, password):
    return username == "admin"

class ShoppingCart:
    def __init__(self):
        self.items = []
"""

    for chunk in chunk_source("example.py", source):
        print(
            f"{chunk['kind']}: {chunk['symbol']} | "
            f"Lines {chunk['start_line']}-"
            f"{chunk['end_line']}"
        )
        print(chunk["content"])
        print("-" * 40)
