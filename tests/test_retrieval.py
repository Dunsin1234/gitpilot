from app.retrieval.chunker import chunk_source
from app.retrieval.search import retrieve_chunks


def test_python_function_chunking():
    source = """def calculate_total(price, quantity):
    return price * quantity
"""

    chunks = chunk_source("cart.py", source)

    assert len(chunks) == 1
    assert chunks[0]["symbol"] == "calculate_total"
    assert chunks[0]["kind"] == "function"
    assert chunks[0]["start_line"] == 1
    assert chunks[0]["end_line"] == 2


def test_class_chunking():
    source = """class ShoppingCart:
    def __init__(self):
        self.items = []
"""

    chunks = chunk_source("cart.py", source)

    assert chunks[0]["symbol"] == "ShoppingCart"
    assert chunks[0]["kind"] == "class"


def test_non_python_chunking():
    source = "function login() { return true; }"

    chunks = chunk_source("auth.js", source)

    assert len(chunks) == 1
    assert chunks[0]["kind"] == "block"


def test_empty_source():
    assert chunk_source("empty.py", "") == []


def test_invalid_python_fallback():
    chunks = chunk_source(
        "broken.py",
        "def broken("
    )

    assert chunks[0]["kind"] == "block"


def test_empty_retrieval():
    assert retrieve_chunks([], "Login failure") == []


class FakeEmbedder:

    def embed(self, documents):
        for document in documents:
            if "verify_token" in document:
                yield [1.0, 0.0]
            else:
                yield [0.0, 1.0]

    def query_embed(self, query):
        yield [1.0, 0.0]


def test_semantic_retrieval():
    files = [
        {
            "path": "cart.py",
            "content": "def total():\n    return 100"
        },
        {
            "path": "middleware.py",
            "content":
                "def verify_token():\n    return True"
        }
    ]

    results = retrieve_chunks(
        files,
        "Login failure",
        limit=1,
        embedder=FakeEmbedder()
    )

    assert len(results) == 1
    assert results[0]["path"] == "middleware.py"
    assert results[0]["symbol"] == "verify_token"
