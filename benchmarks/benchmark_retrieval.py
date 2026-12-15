import json
import os
import platform
from importlib.metadata import version
import time
import tempfile

from pathlib import Path
from statistics import median

from app.retrieval.embeddings import MODEL_NAME, get_embedder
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


def benchmark(destination=Path(".cache/retrieval_benchmark.json")):

    # Load and warm up the embedding model before timing.
    model = get_embedder()

    list(model.embed(["warmup"]))
    list(model.query_embed("warmup"))

    samples = []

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

                paths = [
                    result["path"]
                    for result in warm_results
                ]

                samples.append({
                    "query": query,
                    "expected_file": expected,
                    "cold_ms": cold_time * 1000,
                    "warm_ms": warm_time * 1000,
                    "cold_files": [result["path"] for result in cold_results],
                    "warm_files": paths,
                })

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

    cold = median(row["cold_ms"] for row in samples)
    warm = median(row["warm_ms"] for row in samples)
    reduction = 100 * (cold - warm) / cold if cold else 0
    count = len(samples)
    quality = {
        "top1_accuracy": top1_hits / count,
        "recall_at_3": top3_hits / count,
        "precision_at_3": sum(precision_scores) / count,
    }
    report = {
        "schema_version": 1,
        "methodology": {
            "model": MODEL_NAME,
            "python": platform.python_version(),
            "dependencies": {
                name: version(name) for name in ("fastembed", "qdrant-client", "onnxruntime")
            },
            "corpus": "Fixed Python snippets in benchmarks/benchmark_retrieval.py",
            "retrieval": "In-memory cosine and keyword ranks fused with reciprocal rank fusion",
            "top_k": 3,
            "cache": "Warm model first. Fresh temporary SQLite database per query, then repeat the same search using that database.",
            "timing": "perf_counter around retrieve_chunks, including query encoding, indexing and ranking. Excludes model warmup, cloning and generation.",
            "reduction": "100 * (median cold - median warm) / median cold",
            "quality": "Warm rankings, one relevant file per query. Metrics are fractions averaged over queries.",
        },
        "sample_sizes": {
            "files": len(FILES),
            "queries": count,
            "cold_searches": count,
            "warm_searches": count,
        },
        "median_cold_ms": cold,
        "median_warm_ms": warm,
        "latency_reduction_percent": reduction,
        "quality": quality,
        "samples": samples,
    }

    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(f"\nGitpilot retrieval benchmark · {count} queries")
    print(f"Median cold latency: {cold:.2f} ms")
    print(f"Median warm latency: {warm:.2f} ms")
    print(f"Latency reduction: {reduction:.2f}%")
    for metric, value in quality.items():
        print(f"{metric}: {value:.2%}")
    print(f"Results saved to {destination}")
    return report


if __name__ == "__main__":
    benchmark()
