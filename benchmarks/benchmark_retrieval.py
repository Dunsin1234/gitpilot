import os
import time
import tempfile

from pathlib import Path
from statistics import median

from app.retrieval.embeddings import get_embedder
from app.retrieval.search import retrieve_chunks


FILES = [
    {
        "path": "middleware.py",
        "content": """
def verify_token(token):
    if token.is_expired():
        raise ValueError("Expired token")
    return token.is_valid()
"""
    },
    {
        "path": "cart.py",
        "content": """
def calculate_total(items):
    return sum(item.price for item in items)
"""
    },
    {
        "path": "database.py",
        "content": """
def connect_database():
    return create_connection()
"""
    },
    {
        "path": "inventory.py",
        "content": """
def decrease_stock(product, quantity):
    if product.stock < quantity:
        raise ValueError("Insufficient stock")
    product.stock -= quantity
"""
    },
    {
        "path": "cache.py",
        "content": """
def invalidate_cache(redis, key):
    redis.delete(key)
"""
    }
]


QUERIES = [
    (
        "How are expired authentication tokens detected?",
        "middleware.py"
    ),
    (
        "Calculate the total price of shopping cart items",
        "cart.py"
    ),
    (
        "Prevent inventory from becoming negative",
        "inventory.py"
    ),
    (
        "Remove outdated entries from Redis cache",
        "cache.py"
    ),
    (
        "Establish a database connection",
        "database.py"
    )
]


def timed_search(query):

    start = time.perf_counter()

    results = retrieve_chunks(
        FILES,
        query,
        limit=3
    )

    elapsed = time.perf_counter() - start

    return results, elapsed


def benchmark():

    # Load and warm up the embedding model before timing.
    model = get_embedder()

    list(model.embed(["warmup"]))
    list(model.query_embed("warmup"))

    cold_times = []
    warm_times = []

    top1_hits = 0
    top3_hits = 0
    precision_scores = []

    original_path = os.environ.get(
        "EMBEDDING_CACHE_PATH"
    )

    try:

        with tempfile.TemporaryDirectory() as directory:

            for index, (query, expected) in enumerate(QUERIES):

                os.environ["EMBEDDING_CACHE_PATH"] = str(
                    Path(directory) / f"cache_{index}.db"
                )

                cold_results, cold_time = timed_search(query)
                warm_results, warm_time = timed_search(query)

                cold_times.append(cold_time)
                warm_times.append(warm_time)

                paths = [
                    result["path"]
                    for result in warm_results
                ]

                if paths and paths[0] == expected:
                    top1_hits += 1

                if expected in paths:
                    top3_hits += 1

                precision_scores.append(
                    sum(path == expected for path in paths) / 3
                )

                print(f"\nQuery: {query}")
                print(f"Expected: {expected}")
                print(f"Retrieved: {paths}")
                print(f"Cold: {cold_time:.4f}s")
                print(f"Warm: {warm_time:.4f}s")

    finally:

        if original_path is None:
            os.environ.pop("EMBEDDING_CACHE_PATH", None)
        else:
            os.environ["EMBEDDING_CACHE_PATH"] = original_path

    cold = median(cold_times)
    warm = median(warm_times)

    improvement = (
        (cold - warm) / cold * 100
        if cold > 0 else 0
    )

    print("\n" + "=" * 50)
    print("DEVPILOT RETRIEVAL BENCHMARK")
    print("=" * 50)

    print(f"Queries evaluated: {len(QUERIES)}")
    print(f"Median cold latency: {cold:.4f}s")
    print(f"Median warm latency: {warm:.4f}s")
    print(f"Latency reduction: {improvement:.2f}%")

    print(
        f"Top-1 accuracy: "
        f"{top1_hits / len(QUERIES):.2%}"
    )

    print(
        f"Recall@3: "
        f"{top3_hits / len(QUERIES):.2%}"
    )

    print(
        f"Precision@3: "
        f"{sum(precision_scores) / len(QUERIES):.2%}"
    )


if __name__ == "__main__":
    benchmark()
