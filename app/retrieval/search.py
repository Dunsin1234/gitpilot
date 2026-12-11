import re

from qdrant_client import QdrantClient, models

from app.retrieval.chunker import chunk_source
from app.retrieval.embeddings import get_embedder, MODEL_NAME
from app.retrieval.cache import EmbeddingCache


COLLECTION = "code_chunks"
RRF_K = 60
MAX_CHUNKS_PER_FILE = 24

STOP_WORDS = {
    "the", "and", "with", "from", "that",
    "this", "when", "how", "does", "not",
    "for", "are", "can", "what", "into"
}


def tokenize(text: str) -> set[str]:
    return {
        word
        for word in re.findall(
            r"[a-z0-9]+", text.lower()
        )
        if len(word) >= 3
        and word not in STOP_WORDS
    }


def retrieve_chunks(
    files: list[dict],
    issue: str,
    limit: int = 8,
    embedder=None
) -> list[dict]:

    if limit <= 0:
        return []

    chunks = []

    for file in files:
        file_chunks = chunk_source(
            file["path"],
            file["content"]
        )

        chunks.extend(
            file_chunks[:MAX_CHUNKS_PER_FILE]
        )

    if not chunks:
        return []

    print(
        f"[Retrieval] Generated {len(chunks)} chunks.",
        flush=True
    )

    documents = [
        f"File: {chunk['path']}\n"
        f"Symbol: {chunk['symbol']}\n"
        f"{chunk['content']}"
        for chunk in chunks
    ]

    if embedder is None:

        embedder = get_embedder()

        cache = EmbeddingCache()

        vectors = cache.get_vectors(
            documents,
            MODEL_NAME,
            embedder
        )

    else:

        vectors = [
            list(map(float, vector))
            for vector in embedder.embed(documents)
        ]
    query_vector = list(map(
        float,
        next(iter(embedder.query_embed(issue)))
    ))

    print(
        "[Retrieval] Embeddings generated.",
        flush=True
    )

    client = QdrantClient(":memory:")

    try:
        client.create_collection(
            collection_name=COLLECTION,
            vectors_config=models.VectorParams(
                size=len(vectors[0]),
                distance=models.Distance.COSINE
            )
        )

        points = [
            models.PointStruct(
                id=index,
                vector=vector,
                payload=chunks[index]
            )
            for index, vector in enumerate(vectors)
        ]

        client.upsert(
            collection_name=COLLECTION,
            points=points
        )

        results = client.query_points(
            collection_name=COLLECTION,
            query=query_vector,
            limit=min(30, len(chunks)),
            with_payload=False
        ).points

        semantic_rank = [
            int(point.id)
            for point in results
        ]

        semantic_scores = {
            int(point.id): float(point.score)
            for point in results
        }

        query_terms = tokenize(issue)

        keyword_scores = {
            index: len(
                query_terms.intersection(
                    tokenize(document)
                )
            )
            for index, document in enumerate(documents)
        }

        keyword_rank = sorted(
            (
                index
                for index in range(len(chunks))
                if keyword_scores[index] > 0
            ),
            key=lambda index: (
                -keyword_scores[index],
                index
            )
        )[:30]

        fused_scores = {}

        for ranking in (semantic_rank, keyword_rank):
            for rank, index in enumerate(ranking, start=1):
                fused_scores[index] = (
                    fused_scores.get(index, 0.0)
                    + 1 / (RRF_K + rank)
                )

        ranked_ids = sorted(
            fused_scores,
            key=lambda index: (
                -fused_scores[index],
                index
            )
        )

        selected = []

        for index in ranked_ids[:limit]:
            selected.append({
                **chunks[index],
                "semantic_score":
                    semantic_scores.get(index),
                "keyword_score":
                    keyword_scores[index],
                "hybrid_score":
                    round(fused_scores[index], 6)
            })

        print(
            f"[Retrieval] Selected {len(selected)} chunks.",
            flush=True
        )

        return selected

    finally:
        client.close()


if __name__ == "__main__":
    files = [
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
        }
    ]

    issue = "Users remain logged in after their session expires"

    results = retrieve_chunks(files, issue)

    for result in results:
        print(
            f"\nFile: {result['path']}"
            f"\nSymbol: {result['symbol']}"
            f"\nSemantic score: {result['semantic_score']}"
            f"\nKeyword score: {result['keyword_score']}"
            f"\nHybrid score: {result['hybrid_score']}"
        )
